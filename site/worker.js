import init, {parseHeader, parseEvents} from './vendor/demoparser2.js';
import {Decompress} from './vendor/fzstd.js';

const limit = 512 * 1024 * 1024;
const bombs = ['bomb_planted', 'bomb_defused', 'bomb_exploded'];
const grenades = ['hegrenade_detonate', 'flashbang_detonate', 'smokegrenade_detonate', 'decoy_started', 'inferno_startburn'];
const names = ['begin_new_match', 'round_start', 'round_end', 'player_death', ...bombs, ...grenades];
const object = value => value instanceof Map ? Object.fromEntries(value) : value;

async function unpack(file) {
  if (file.size > limit) throw new RangeError();
  if (/\.dem$/i.test(file.name)) return new Uint8Array(await file.arrayBuffer());
  let size = 0;
  const chunks = [];
  function append(bytes) {
    size += bytes.length;
    if (size > limit) throw new RangeError();
    chunks.push(bytes);
  }
  if (/\.dem\.zst$/i.test(file.name)) {
    const zstd = new Decompress(append);
    const reader = file.stream().getReader();
    while (true) {
      const {done, value} = await reader.read();
      zstd.push(value || new Uint8Array(), done);
      if (done) break;
    }
  } else {
    const reader = file.stream().pipeThrough(new DecompressionStream('gzip')).getReader();
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      append(value);
    }
  }
  const data = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    data.set(chunk, offset);
    offset += chunk.length;
  }
  return data;
}

function readMatch(data) {
  const {map_name} = object(parseHeader(data.subarray(0, 4096)));
  const events = parseEvents(data, names, [], ['is_warmup_period', 'total_rounds_played'])
    .map(object).filter(e => e.tick != null && !e.is_warmup_period).sort((a,b) => a.tick-b.tick);
  const ofType = name => events.filter(e => e.event_name === name);
  const reset = ofType('begin_new_match').at(-1)?.tick ?? 0;
  const starts = ofType('round_start').filter(e => e.total_rounds_played != null);
  const first = starts.filter(e => e.total_rounds_played === 0 && e.tick <= reset).at(-1)?.tick ?? reset;
  const byNumber = new Map(starts.filter(e => e.tick >= first).map(e => [e.total_rounds_played + 1, e.tick]));
  const completed = new Map();
  for (const e of ofType('round_end')) {
    const round = e.total_rounds_played, start_tick = byNumber.get(round);
    if (['T','CT'].includes(e.winner) && e.tick >= reset && start_tick < e.tick)
      completed.set(start_tick, {round, start_tick, end_tick:e.tick, winner:e.winner, reason:e.reason});
  }
  if (!completed.size) throw new Error('rounds');
  const match = {map_name, players:[], rounds:[...completed.values()], kills:[], bombs:[], grenades:[]};
  const roster = new Map();
  const ticks = [...byNumber.values()].sort((a,b) => a-b);
  let index = -1;
  for (const e of events) {
    while (index + 1 < ticks.length && ticks[index + 1] <= e.tick) ++index;
    const current = completed.get(ticks[index]);
    if (!current) continue;
    const event = e.event_name;
    const row = {round:current.round, tick:e.tick, event};
    for (const role of ['user','attacker','assister']) {
      const steamid = e[role+'_steamid'], name = e[role+'_name'];
      if (steamid && steamid !== '0' && name) roster.set(steamid, {steamid, name});
    }
    const copy = keys => keys.forEach(key => row[key] = e[key] ?? null);
    copy(['user_name','user_steamid']);
    if (event === 'player_death') {
      copy(['attacker_steamid','attacker_name','assister_steamid','assister_name','headshot','assistedflash','weapon']);
      match.kills.push(row);
    } else if (bombs.includes(event)) {
      copy(['site']);
      match.bombs.push(row);
    } else if (grenades.includes(event)) {
      copy(['x','y','z']);
      match.grenades.push(row);
    }
  }
  match.players = [...roster.values()];
  return match;
}

self.onmessage = async ({data:file}) => {
  try {
    await init();
    const data = await unpack(file);
    if (new TextDecoder().decode(data.subarray(0,7)) !== 'PBDEMS2') throw new Error('file');
    self.postMessage({match:readMatch(data)});
  } catch (err) {
    const error = err instanceof RangeError ? 'File or memory limit reached.' :
      err.message === 'rounds' ? 'No completed rounds found.' : 'Could not read this CS2 demo.';
    self.postMessage({error});
  }
};

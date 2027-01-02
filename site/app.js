// Tracking protection must never prevent local parsing or downloads.
let count = () => {};
import('./metrics.js?v=2').then(module => { count = module.count; }).catch(() => {});
const $ = selector => document.querySelector(selector);
const tabs = {
  scoreboard:['Scoreboard','name','kills','assists','deaths','kd','hs_percent'],
  rounds:['Rounds','round','winner','reason','start_tick','end_tick'],
  kills:['Kills','round','tick','attacker_name','user_name','weapon','headshot'],
  bombs:['Bomb','round','tick','event','user_name','site'],
  grenades:['Grenades','round','tick','event','user_name','x','y','z']
};
const labels = {name:'Player', kd:'K/D', hs_percent:'HS%', attacker_name:'Attacker', user_name:'Player'};
let match, rows, active, worker, timeout, sample;

function scoreboard(game) {
  const roster = new Map();
  function player(id, name) {
    if (!id || id === '0') return;
    if (!roster.has(id)) roster.set(id, {steamid:id, name, kills:0, assists:0, deaths:0, hs:0});
    return roster.get(id);
  }
  for (const p of game.players) player(p.steamid, p.name);
  for (const e of game.kills) {
    const victim = player(e.user_steamid, e.user_name);
    const killer = player(e.attacker_steamid, e.attacker_name);
    const assist = player(e.assister_steamid, e.assister_name);
    if (victim) ++victim.deaths;
    if (!killer || !victim || killer === victim || e.weapon === 'world') continue;
    ++killer.kills;
    if (e.headshot) ++killer.hs;
    if (assist && assist !== killer && assist !== victim) ++assist.assists;
  }
  return [...roster.values()].map(({hs,...p}) => ({
    ...p, kd:p.deaths ? (p.kills/p.deaths).toFixed(2) : null,
    hs_percent:p.kills ? (100*hs/p.kills).toFixed(1) : null
  })).sort((a,b) => b.kills-a.kills || a.deaths-b.deaths || (a.name || '').localeCompare(b.name || ''));
}

function cell(parent, tag, text) {
  const el = document.createElement(tag);
  el.textContent = text ?? '–';
  parent.append(el);
  return el;
}

function showTable(key) {
  active = key;
  const [label,...columns] = tabs[key];
  rows = key === 'scoreboard' ? scoreboard(match) : match[key];
  for (const button of $('.tabs').children) button.setAttribute('aria-pressed', button.textContent === label);
  $('thead').replaceChildren();
  $('tbody').replaceChildren();
  const head = $('thead').insertRow();
  for (const col of columns) {
    const name = key === 'kills' && col === 'user_name' ? 'Victim' : labels[col] || col.replaceAll('_',' ');
    cell(head, 'th', name).scope = 'col';
  }
  for (const row of rows.slice(0, 200)) {
    const tr = $('tbody').insertRow();
    for (const col of columns) cell(tr, 'td', row[col]);
  }
  if (!rows.length) cell($('tbody').insertRow(),'td','No events recorded').colSpan = columns.length;
  $('.scroll').scrollTop = $('.scroll').scrollLeft = 0;
  $('#csv').disabled = !rows.length;
  $('#hint').textContent = (rows.length > 200 ? 'Showing the first 200 rows. ' : '') +
    'CSV exports this table. JSON includes the full match.' +
    (key === 'scoreboard' ? ' Stats use recorded events. A dash means the ratio is undefined.' : '');
}
for (const [key,[label]] of Object.entries(tabs)) cell($('.tabs'),'button',label).onclick = () => showTable(key);

function show(game, example) {
  match = game;
  $('#map').textContent = example ? 'Example round' : game.map_name;
  $('#badge').hidden = !example;
  $('#details').textContent = example ? 'Fictional 2v2 · 1 round · 3 kills · 1 defuse' :
    [scoreboard(game).length+' players in events', game.rounds.length+' rounds', game.kills.length+' deaths'].join(' · ');
  $('#results').hidden = false;
  const requested = location.hash.slice(1);
  showTable(Object.hasOwn(tabs, requested) ? requested : 'scoreboard');
}
function download(file, data, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([data], {type}));
  a.download = file;
  a.click();
  if (match !== sample) count(file === 'match.json' ? 'export_json' : 'export_csv');
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function quote(value) {
  let s = String(value ?? '');
  if (typeof value === 'string' && /^\s*[=+@-]/.test(s)) s = "'" + s;
  return '"' + s.replaceAll('"','""') + '"';
}
$('#csv').onclick = () => {
  const keys = Object.keys(rows[0]);
  const csv = [keys.join(','), ...rows.map(row => keys.map(key => quote(row[key])).join(','))].join('\r\n');
  download(active+'.csv', '\ufeff'+csv, 'text/csv;charset=utf-8');
};
$('#json').onclick = () => download('match.json', JSON.stringify(match,null,2), 'application/json');

function stop(message = '') {
  worker?.terminate();
  worker = null;
  clearTimeout(timeout);
  $('#status').textContent = message;
  $('#cancel').hidden = true;
  $('#open').disabled = false;
}
function openFile(file) {
  stop();
  if (!file) return;
  if (!/\.dem(\.zst|\.gz)?$/i.test(file.name)) return stop('Choose .dem, .dem.zst or .dem.gz. For ZIP, use the Python CLI below.');
  if (file.size > 512 * 1024 * 1024) return stop('Files over 512 MiB need the Python CLI below.');
  count('parse_start');
  $('#status').textContent = 'Reading your demo locally…';
  $('#cancel').hidden = false;
  $('#open').disabled = true;
  const fail = (message = 'Browser could not finish.') => {
    stop(message + ' Try the Python CLI below.');
    count('parse_error');
  };
  try {
    worker = new Worker('worker.js', {type:'module'});
    worker.onmessage = ({data}) => {
      if (data.error) return fail(data.error);
      stop();
      show(data.match, false);
      count('parse_success');
      $('#results').scrollIntoView({block:'start'});
    };
    worker.onerror = () => fail();
    timeout = setTimeout(fail, 120000);
    worker.postMessage(file);
  } catch { fail(); }
}
$('#cancel').onclick = () => stop('Cancelled.');
$('#open').onclick = () => $('#file').click();
$('#file').onchange = e => {openFile(e.target.files[0]); e.target.value = '';};
for (const event of ['dragover','dragleave','drop']) {
  document.addEventListener(event, e => {
    e.preventDefault();
    $('#drop').classList.toggle('over', event === 'dragover');
    if (event === 'drop') openFile(e.dataTransfer.files[0]);
  });
}
$('#copy').onclick = async e => {
  const button = e.currentTarget;
  try {
    await navigator.clipboard.writeText($('#commands').textContent);
    button.textContent = 'Copied';
    count('copy_cli');
  } catch {
    window.getSelection().selectAllChildren($('#commands'));
    button.textContent = 'Selected';
  }
  setTimeout(() => button.textContent = 'Copy', 2000);
};
$('#sample').disabled = true;
try {
  sample = await (await fetch('sample.json')).json();
  if (!match) {
    show(sample, true);
    if (Object.hasOwn(tabs, location.hash.slice(1)) && !worker) $('#results').scrollIntoView({block:'start'});
  }
  $('#sample').disabled = false;
  $('#sample').onclick = () => {
    stop();
    show(sample, true);
    count('try_sample');
    $('#results').scrollIntoView({block:'start'});
  };
} catch {
  $('#sample').hidden = true;
  if (!match && !worker && !$('#status').textContent) $('#status').textContent = 'Sample unavailable. You can still open your own demo.';
}

const host = 'https://dor1zz.github.io';
const option = document.querySelector('#metrics');
const key = 'nextround-parser-metrics';
let frame;
let ready = false;
const pending = [];

export function count(event) {
  if (!frame) return;
  if (ready) frame.contentWindow?.postMessage(event, host);
  else if (pending.length < 30) pending.push(event);
}

window.addEventListener('message', e => {
  if (!frame || e.origin !== host || e.source !== frame.contentWindow || e.data !== 'ready') return;
  ready = true;
  pending.splice(0).forEach(count);
});

function setEnabled() {
  if (!option.checked) {
    frame?.remove();
    frame = null;
    ready = false;
    pending.length = 0;
    return;
  }
  if (frame) return;
  frame = document.createElement('iframe');
  frame.hidden = true;
  frame.title = 'Optional usage statistics';
  frame.referrerPolicy = 'no-referrer';
  frame.sandbox = 'allow-scripts allow-same-origin';
  frame.src = host + '/parser-metrics/';
  document.body.append(frame);
  count('visit');
}

if (location.origin === 'https://nextrounddev.github.io' && navigator.doNotTrack !== '1' && !navigator.globalPrivacyControl) {
  option.parentElement.hidden = false;
  try { option.checked = localStorage.getItem(key) === 'yes'; } catch {}
  option.onchange = () => {
    try { localStorage.setItem(key, option.checked ? 'yes' : 'no'); } catch {}
    setEnabled();
  };
  setEnabled();
}

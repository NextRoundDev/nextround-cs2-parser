const host = 'https://dor1zz.github.io';
const option = document.querySelector('#metrics');
const key = 'nextround-parser-metrics';
const page = location.pathname.replace(/\/index\.html$/, '/');
let frame;

// Never forward arbitrary URLs, search terms, query parameters or fragments.
function referral() {
  if (!document.referrer) return 'direct';
  const ref = new URL(document.referrer);
  if (ref.origin === location.origin) {
    const path = ref.pathname.replace(/\/index\.html$/, '/');
    return path === '/' || /^\/nextround-cs2-parser\/([a-z0-9-]+\.html)?$/.test(path) ? path : 'other';
  }
  const domain = ref.hostname.replace(/^www\./, '');
  if (/^google\.(?:[a-z]{2,3}|com?\.[a-z]{2})$/.test(domain)) return 'google';
  if (/^(?:ya\.ru|yandex\.(?:ru|com|by|kz|uz|com\.tr))$/.test(domain)) return 'yandex';
  if (domain === 'bing.com') return 'bing';
  if (domain === 'duckduckgo.com') return 'duckduckgo';
  if (domain === 'github.com') return 'github';
  return 'other';
}

function followLink(e) {
  if (!frame || e.defaultPrevented || e.button !== (e.type === 'click' ? 0 : 1)) return;
  const a = e.target.closest('a[href]');
  if (a?.origin === 'https://github.com' && /^\/NextRoundDev\/nextround-cs2-parser(\/|$)/i.test(a.pathname)) {
    count('github_click');
  }
}

let ready = false;
const pending = [];

export function count(event) {
  if (!frame) return;
  if (ready) frame.contentWindow?.postMessage({event, page, from:event === 'visit' ? referral() : null}, host);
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
  frame.src = host + '/parser-metrics/?v=2';
  document.body.append(frame);
  count('visit');
}

if (location.origin === 'https://nextrounddev.github.io' && navigator.doNotTrack !== '1' && !navigator.globalPrivacyControl) {
  option.parentElement.hidden = false;
  document.addEventListener('click', followLink);
  document.addEventListener('auxclick', followLink);
  function syncConsent() {
    try { option.checked = localStorage.getItem(key) === 'yes'; } catch { option.checked = false; }
    setEnabled();
  }
  window.addEventListener('storage', e => {
    if (e.key === key || e.key === null) syncConsent();
  });
  window.addEventListener('pageshow', e => { if (e.persisted) syncConsent(); });
  option.onchange = () => {
    try { localStorage.setItem(key, option.checked ? 'yes' : 'no'); } catch {}
    setEnabled();
  };
  syncConsent();
}

/* Platform by country: reads data-bc on .broadcast, builds a flag switcher, swaps the platform name. */
(function () {
  var box = document.querySelector('.broadcast[data-bc]');
  if (!box) return;
  var data; try { data = JSON.parse(box.getAttribute('data-bc')); } catch (e) { return; }
  var uk = (document.documentElement.lang || '').indexOf('uk') === 0;
  var T = uk ? {
    UA: 'Україна', GB: 'Велика Британія', US: 'США', NL: 'Нідерланди', AE: 'ОАЕ', XX: 'Інша країна', cap: 'Країна',
    nc: 'Для цієї країни платформу не підтверджено. Показано платформу для інших країн: перевірте доступність у вашому регіоні.',
    xx: 'Платформа може відрізнятися залежно від країни. Перевірте доступність у вашому регіоні.',
    none: 'Для цієї країни платформу не підтверджено',
    noneXX: 'Для інших країн офіційного мовника не підтверджено'
  } : {
    UA: 'Ukraine', GB: 'UK & Ireland', US: 'USA', NL: 'Netherlands', AE: 'UAE', XX: 'Other', cap: 'Country',
    nc: 'Not confirmed for this country. Showing the platform for other countries: check availability in your region.',
    xx: 'The platform may differ by country. Check availability in your region.',
    none: 'Platform not confirmed for this country',
    noneXX: 'No official broadcaster confirmed for other countries'
  };
  var ORDER = ['UA', 'GB', 'US', 'NL', 'AE', 'XX'].filter(function (c) { return (c !== 'NL' && c !== 'AE') || data[c]; });
  var FLAG = { UA: 'ua', GB: 'gb', US: 'us', NL: 'nl', AE: 'ae' };
  var TZ = {
    UA: ['Europe/Kyiv', 'Europe/Kiev', 'Europe/Uzhgorod', 'Europe/Zaporozhye'],
    GB: ['Europe/London', 'Europe/Dublin', 'Europe/Belfast', 'Europe/Jersey', 'Europe/Guernsey', 'Europe/Isle_of_Man'],
    NL: ['Europe/Amsterdam'],
    AE: ['Asia/Dubai']
  };
  function detect() {
    var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    for (var c in TZ) if (TZ[c].indexOf(tz) > -1 && ORDER.indexOf(c) > -1) return c;
    if (/^America\/(New_York|Chicago|Denver|Los_Angeles|Phoenix|Anchorage|Detroit|Boise|Juneau|Sitka|Nome|Adak|Menominee|Yakutat|Metlakatla)|^America\/(Indiana|Kentucky|North_Dakota)\/|^Pacific\/Honolulu$/.test(tz)) return 'US';
    return 'XX';
  }
  var css = '.bc-sw{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}'
    + '.bc-b{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:13px;line-height:1;padding:8px 12px;border:.5px solid var(--border,#e5e3de);border-radius:999px;background:var(--card,#fff);color:#444;cursor:pointer}'
    + '.bc-b img{width:20px;height:14px;object-fit:cover;border-radius:2px;border:.5px solid rgba(0,0,0,.15)}'
    + '.bc-b.on{background:#111;border-color:#111;color:#fff}'
    + '.bc-b:focus-visible{outline:2px solid var(--red,#c0392b);outline-offset:2px}'
    + '.bc-note{margin-top:10px;font-size:12.5px;line-height:1.4;color:#8a6d00;background:#fff8e1;border:.5px solid #f0e0a0;border-radius:8px;padding:8px 10px}'
    + '@media (prefers-color-scheme:dark){.bc-note{color:#e6c866;background:#2a2410;border-color:#4a3f14}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  var sw = document.createElement('div'); sw.className = 'bc-sw'; sw.setAttribute('role', 'group'); sw.setAttribute('aria-label', T.cap);
  ORDER.forEach(function (c) {
    var b = document.createElement('button'); b.type = 'button'; b.className = 'bc-b'; b.setAttribute('data-c', c);
    if (FLAG[c]) { var im = document.createElement('img'); im.src = '/images/flags/' + FLAG[c] + '.png'; im.alt = ''; im.width = 20; im.height = 14; b.appendChild(im); }
    else b.appendChild(document.createTextNode('🌍 '));
    b.appendChild(document.createTextNode(T[c]));
    b.addEventListener('click', function () { choose(c, true); });
    sw.appendChild(b);
  });
  var h2 = box.querySelector('h2');
  if (h2 && h2.nextSibling) box.insertBefore(sw, h2.nextSibling); else box.insertBefore(sw, box.firstChild);
  var note = document.createElement('div'); note.className = 'bc-note'; note.hidden = true; box.appendChild(note);
  function setText(el, txt) {
    var n = el.firstChild;
    if (n && n.nodeType === 3) n.nodeValue = txt; else el.insertBefore(document.createTextNode(txt), el.firstChild);
  }
  function choose(c, save) {
    var p = data[c], fb = false;
    if (!p) { p = data.XX; fb = true; }
    var msg = '';
    if (!p) { p = (c === 'XX') ? T.noneXX : T.none; }
    else if (fb && !data.xg) msg = T.nc;
    else if (c === 'XX' && !data.xg) msg = T.xx;
    [].forEach.call(box.querySelectorAll('.broadcast-platform'), function (el) { setText(el, p); });
    [].forEach.call(sw.children, function (b) { var on = b.getAttribute('data-c') === c; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    note.textContent = msg; note.hidden = !msg;
    if (save) {
      try { localStorage.setItem('bc_country', c); } catch (e) {}
      if (window.gtag) try { gtag('event', 'broadcast_country', { country: c }); } catch (e) {}
    }
  }
  var s = null; try { s = localStorage.getItem('bc_country'); } catch (e) {}
  choose(ORDER.indexOf(s) > -1 ? s : detect(), false);
})();

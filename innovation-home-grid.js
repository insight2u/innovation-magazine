(() => {
  'use strict';
  const desks = [
    ['today', '오늘의 혁신', ['오늘의 기사', '오늘의 혁신']],
    ['policy', '정책을 읽다', ['정책을 읽다']],
    ['assembly', '국회와 제도', ['국회와 제도']],
    ['verify', '쟁점과 검증', ['쟁점과 검증']],
    ['people', '사람과 기록', ['사람과 기록']],
    ['history', '지역과 역사', ['지역과 역사']],
    ['songpa', '송파구', ['송파구']],
  ];
  const deskByLabel = new Map(desks.flatMap(([id, , labels]) => labels.map(label => [label, id])));
  const dayFormat = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit',
  });
  const koreanDay = value => Object.fromEntries(dayFormat.formatToParts(value).map(p => [p.type, p.value]));
  function dayKey(value) {
    const {year, month, day} = koreanDay(value);
    return `${year}-${month}-${day}`;
  }
  const root = new URL('./', location.href);
  function articleKey(value) {
    try {
      const url = new URL(value, root);
      if (url.origin !== root.origin || !url.pathname.startsWith(root.pathname) || url.search || url.hash) return null;
      const name = url.pathname.slice(root.pathname.length);
      return /^innovation-(?!cartoon-)[a-z0-9-]+\.html$/.test(name) ? name : null;
    } catch (_) { return null; }
  }
  function score(card) {
    const value = card.getAttribute('data-today-importance') || '';
    return /^[1-9]\d?$|^100$/.test(value) ? Number(value) : null;
  }
  function snapshot(now) {
    const date = dayKey(now), cards = new Map(), dayLabel = date.replaceAll('-', '.');
    for (const [id] of desks) {
      for (const card of document.querySelectorAll(`#section-${id} > article.innovation-current-card`)) {
        const key = articleKey(card.querySelector('h3 a')?.getAttribute('href'));
        if (key && card.querySelector('.timeline-note')?.textContent.trim().startsWith(`${dayLabel} ·`)) {
          const prior = cards.get(key);
          // Keep both possible locations; the public ledger resolves which section owns the URL.
          if (prior) prior.set(id, card); else cards.set(key, new Map([[id, card]]));
        }
      }
    }
    return {date, cards};
  }
  function publicTime(item) {
    // A byte-matched public read proves availability by this time, not first publication.
    const value = typeof item.published_at === 'string' ? item.published_at
      : item.publication_time_basis === 'observed_publicly_by_not_first_release' && item.evidence_url === item.url
        ? item.publicly_observed_by : null;
    return typeof value === 'string' && /T.*(?:Z|[+-]\d\d:\d\d)$/.test(value) ? Date.parse(value) : NaN;
  }
  function pick(items, now) {
    const {date, cards} = snapshot(now), selected = new Map(), seen = new Set();
    for (const item of items) {
      if (!item || item.status !== 'published' || item.channel !== 'web' || item.language !== 'ko' || item.date !== date) continue;
      const when = publicTime(item);
      if (!Number.isFinite(when) || when > now || (typeof item.published_at === 'string' && dayKey(when) !== date)) continue;
      const id = deskByLabel.get(item.section), key = articleKey(item.url);
      const card = key && id && cards.get(key)?.get(id);
      if (!card || seen.has(key)) continue;
      seen.add(key);
      const p = {key, card, when, importance: score(card)};
      const choices = selected.get(id) || [];
      choices.push(p);
      selected.set(id, choices);
    }
    const winners = new Map();
    for (const [id, choices] of selected) {
      // The first verified article stays first if the editor has not compared every contender.
      const compared = choices.every(p => p.importance !== null);
      choices.sort((a, b) => (compared ? b.importance - a.importance : 0) || a.when - b.when || a.key.localeCompare(b.key));
      winners.set(id, choices[0]);
    }
    return winners;
  }

  // The editor named the December 19 lead for the seven articles already in that issue.
  // Any subsequently published article is selected by its observed public time instead.
  const leadAtHandoff = "innovation-today-the-more-platform-ulsan-townhall-20261219.html";
  const issueAtHandoff = new Set(["innovation-today-the-more-platform-ulsan-townhall-20261219.html", "innovation-policy-tomato-compensation-evidence-20261219.html", "innovation-assembly-delivery-access-three-bills-20261219.html", "innovation-verify-jeonju-market-recovery-vs-modernization-20261219.html", "innovation-people-shin-jangsik-honam-promises-20261219.html", "innovation-history-iksan-won-buddhism-register-20261219.html", "innovation-songpa-gardenfive-ice-sled-guide-20261219.html"]);
  function chooseLead(items, now) {
    const rows = [];
    for (const item of items) {
      if (!item || item.channel !== 'web' || item.language !== 'ko' || !deskByLabel.has(item.section)) continue;
      // Verified extras compete for latest lead, but never for regular desk picks.
      if (item.status !== 'published' && !(item.status === 'published_verified' && item.edition === 'extra' && item.published_at === item.verified_at && item.evidence_url === item.url)) continue;
      const key = articleKey(item.url);
      if (!key) continue;
      const when = publicTime(item);
      if (!Number.isFinite(when) || when > now || !/^\d{4}-\d{2}-\d{2}$/.test(item.date) || item.date > dayKey(now)) continue;
      rows.push({key, when, date:item.date, section:item.section});
    }
    rows.sort((a,b) => b.when-a.when || b.date.localeCompare(a.date) || a.key.localeCompare(b.key));
    const newest = rows[0];
    if (!newest || !issueAtHandoff.has(newest.key)) return newest;
    return rows.find(row => row.key === leadAtHandoff) || newest;
  }
  async function updateEditorialLead(items, now, attempt) {
    const slot = document.getElementById('innovation-lead'), pick = chooseLead(items, now);
    if (!slot || !pick || slot.dataset.leadKey === pick.key) return;
    const matching = [...document.querySelectorAll('article.innovation-current-card')].find(card => articleKey(card.querySelector('h3 a')?.getAttribute('href')) === pick.key);
    let title = matching?.querySelector('h3 a')?.textContent.trim();
    let summary = matching?.querySelector('p:not(.timeline-note)')?.textContent.trim();
    if (!title) {
      try {
        const url = new URL(pick.key, root), response = await fetch(url, {cache:'no-store', redirect:'error'});
        if (!response.ok) return;
        const article = new DOMParser().parseFromString(await response.text(), 'text/html');
        if (article.querySelector('link[rel="canonical"]')?.getAttribute('href') !== url.href) return;
        title = article.querySelector('main h1')?.textContent.trim();
        summary = article.querySelector('meta[name="description"]')?.content.trim();
      } catch (_) { return; }
    }
    if (!title || attempt !== request) return;
    const headline = slot.querySelector('h2 a'), more = slot.querySelector('.lead-more'), teaser = slot.querySelector('#innovation-lead-summary');
    headline.textContent = title;
    headline.href = more.href = pick.key;
    teaser.textContent = summary || '';
    teaser.hidden = !summary;
    slot.querySelector('#innovation-lead-date').textContent = `${pick.date.replaceAll('-', '.')} · ${pick.section}`;
    const headerSection = document.getElementById('innovation-lead-section');
    if (headerSection) headerSection.textContent = pick.section;
    slot.dataset.leadKey = pick.key;
  }
  let latest, request = 0;
  async function render() {
    const grid = document.getElementById('today-picks');
    const label = document.getElementById('today-picks-status');
    if (!grid || !label) return;
    const now = Date.now(), date = dayKey(now), attempt = ++request;
    if (latest && latest.date !== date) grid.replaceChildren();
    let items;
    try {
      const response = await fetch(new URL('assets/data/publication-manifest.json', root), {cache: 'no-store'});
      if (!response.ok) throw new Error('Publication ledger unavailable');
      ({items} = await response.json());
      if (!Array.isArray(items)) throw new Error('Invalid publication ledger');
    } catch (_) {
      if (attempt !== request) return;
      label.textContent = latest?.date === date
        ? `${date.replaceAll('-', '.')} · 마지막으로 공개 확인된 섹션별 대표 기사`
        : `${date.replaceAll('-', '.')} · 오늘의 대표 기사를 확인하지 못했습니다. 각 섹션에서 전체 기사를 볼 수 있습니다.`;
      return;
    }
    if (attempt !== request) return;
    // A response that straddled midnight must not restore the previous date.
    if (dayKey(Date.now()) !== date) return render();
    void updateEditorialLead(items, now, attempt);
    const winners = pick(items, now), fragment = document.createDocumentFragment();
    for (const [id, sectionLabel] of desks) {
      const winner = winners.get(id);
      if (!winner) continue;
      const card = winner.card.cloneNode(true);
      card.removeAttribute('id');
      card.removeAttribute('data-today-importance');
      card.removeAttribute('hidden');
      const dateNote = card.querySelector('.timeline-note');
      dateNote.textContent = id === 'songpa' ? `${sectionLabel} · 별도 지역 섹션` : sectionLabel;
      const headline = card.querySelector('h3 a');
      const summary = [...card.querySelectorAll(':scope > p')].find(p => p !== dateNote);
      if (summary && headline && !card.querySelector('.read-more')) {
        const row = document.createElement('div');
        row.className = 'today-card-summary';
        const more = document.createElement('a');
        more.className = 'read-more';
        more.href = headline.href;
        more.textContent = '전문 읽기';
        more.setAttribute('aria-label', `${headline.textContent.trim()} 전문 읽기`);
        summary.replaceWith(row);
        row.append(summary, more);
      }
      card.dataset.todayDesk = id;
      fragment.append(card);
    }
    grid.replaceChildren(fragment);
    const count = winners.size;
    label.textContent = `${date.replaceAll('-', '.')} · ${count ? `공개된 섹션별 대표 기사 ${count}편` : '아직 공개가 확인된 오늘의 대표 기사가 없습니다.'}`;
    latest = {date};
  }
  function start() {
    render();
    // Refresh on return to a tab and at the next KST midnight, not by frequent polling.
    document.addEventListener('visibilitychange', () => { if (!document.hidden) render(); });
    const plan = () => {
      const midnight = new Date(`${dayKey(Date.now())}T00:00:00+09:00`).getTime() + 86400000;
      setTimeout(() => { render(); plan(); }, Math.max(250, midnight - Date.now() + 100));
    };
    plan();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();

(()=>{const st=document.createElement('style');st.textContent='#innovation-mail-form{align-items:center;flex-wrap:nowrap!important;gap:6px!important}#innovation-mail-form input[type=email]{flex:1 1 90px!important;min-width:90px!important}#innovation-mail-form button{flex:0 0 auto}#innovation-mail-form details{display:inline-block;flex:0 1 auto;margin:0;font-size:12px}#innovation-mail-form details>summary{cursor:pointer;white-space:nowrap;padding:5px 7px;font-size:11px;border:1px solid #b9c8c2;border-radius:999px;background:#fffdf8;list-style:none}#innovation-mail-form details[open]{position:static}#innovation-mail-form details[open]>summary{display:inline-block}.sidebar-sections{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.sidebar-sections>h2{flex:0 0 100%;margin:0 0 4px}.sidebar-sections>a{display:inline-flex;max-width:100%;box-sizing:border-box;padding:7px 12px;border:1px solid #d2dcd6;border-radius:999px;background:#fffdf8;text-decoration:none;font-size:13px;font-weight:650;line-height:1.4;overflow-wrap:anywhere}';document.head.append(st);
function mv(){const f=document.getElementById('innovation-mail-form'),d=document.querySelector('#innovation-mailing>details');if(!f||!d||f.contains(d))return;const sm=d.querySelector('summary');if(sm)sm.textContent='구독철회·개인정보 안내';f.append(d)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mv);else mv();})();

(()=>{const st=document.createElement('style');st.textContent='@media(max-width:700px){#innovation-nav{display:flex!important;flex-wrap:wrap!important;overflow:visible!important;grid-template-rows:none!important;gap:7px!important}#innovation-nav a{flex:1 1 calc(50% - 7px)!important;min-width:0!important;box-sizing:border-box!important;overflow-wrap:anywhere}}';document.head.append(st)})();

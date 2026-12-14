/* Nexus Timeline – shared page script */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const dateOf = d => { const p = d.split("-").map(Number); return new Date(p[0], p[1] - 1, p[2] || 1); };
  const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];


/* Milestone 24 — Open Archive. Story content is reading material, not a disclosure.
   Keep FAQs, evidence, planner settings and game controls interactive. */
function nexusOpenArchive(root=document) {
  const clean = s => s
    .replace(/\bA spoiler-controlled guide\b/g,'A complete guide')
    .replace(/\bSpoiler-controlled guide\b/g,'Story guide')
    .replace(/, spoiler controls\b/g,'')
    .replace(/\bwith spoiler controls and\b/g,'with')
    .replace(/\bspoiler-controlled recaps\b/gi,'story recaps')
    .replace(/\s*— spoiler-controlled\b/gi,'')
    .replace(/\bwithout major story spoilers\b/gi,'using character clues')
    .replace(/\. Contains MCU spoilers\./g,'.')
    .replace(/Story facts may contain spoilers\. /g,'')
    .replace(/Ending spoilers for earlier titles\. /g,'')
    .replace(/Scene counts and placements are visible first\. Reveal a film only when you are ready for spoilers\./g,'Scene counts, placements, recaps and connections are listed together.')
    .replace(/Scene explanations are collapsed by default\. Choose a team or search for a title or character, then reveal the clue when you are ready\./g,'Choose a team or search for a title or character to explore the story clues.')
    .replace(/Spoiler notice: individual story recaps and relationship details include earlier films and series\. /g,'')
    .replace(/<strong>Recap spoilers:<\/strong>\s*/g,'');
  root.querySelectorAll('.n11-spoiler-warning,#n19-hide,#n20-hide').forEach(n=>n.remove());
  root.querySelectorAll('.n5-preferences').forEach(n=>{if(n.querySelector('#n5-reveal'))n.remove()});
  root.querySelectorAll('p').forEach(n=>{
    if(n.textContent.trim()==='Contains plot details through the Infinity Saga. Later viewing routes are collapsed.' ||
       n.textContent.trim()==='Spoiler notice: detailed clues below discuss earlier films and the Encore re-release.')n.remove();
  });
  root.querySelectorAll('.n15-warning > strong').forEach(n=>{if(/^Recap spoilers:/i.test(n.textContent))n.remove()});
  root.querySelectorAll('details').forEach(d=>{
    const summary=Array.from(d.children).find(n=>n.tagName==='SUMMARY');
    if(!summary)return;
    const label=summary.textContent.trim();
    const isStory=d.matches('.n11-spoiler,.n3-spoiler,[data-recap]') ||
      /(?:\bspoilers?\b|^Reveal (?:connection explanations|story recap|the scene|recap &|current status|life timeline)|^Announced story information$)/i.test(label);
    if(!isStory)return;
    const section=document.createElement('div');
    section.className='open-archive-section';
    for(const a of Array.from(d.attributes))if(a.name!=='class'&&a.name!=='open'&&a.name!=='data-recap-state')section.setAttribute(a.name,a.value);
    const title=label.replace(/^Read character biography/i,'Biography').replace(/^Reveal current status/i,'Current status').replace(/^Reveal life timeline/i,'Life timeline').replace(/^Reveal connection explanations/i,'Connection explanations').replace(/^Reveal story recap/i,'Story recap').replace(/^Reveal the scene/i,'Scene').replace(/^Reveal recap/i,'Recap').replace(/\s*\(spoilers?\)/gi,'').replace(/\s*·\s*(?:major\s+)?spoilers?\s*$/i,'');
    if(!/^Current status$/i.test(title)){
      const h=document.createElement('h3');h.className='open-archive-heading';h.textContent=title;section.append(h);
    }else section.classList.add('open-archive-status');
    while(d.firstChild){const n=d.firstChild;if(n===summary)n.remove();else section.append(n)}
    d.replaceWith(section);
  });
  const walker=document.createTreeWalker(root===document?document.body:root,NodeFilter.SHOW_TEXT);
  let t;while((t=walker.nextNode())){if(t.parentElement?.closest('script,style,textarea,code,pre,svg'))continue;const next=clean(t.nodeValue);if(next!==t.nodeValue)t.nodeValue=next}
  if(root===document)document.querySelectorAll('meta[name=description],meta[property="og:description"]').forEach(m=>{m.content=clean(m.content)});
}


/* Milestone 25 — one navigation state for every archive route. */
function nexusNavigationSection(path) {
 const p=path.replace(/index\.html$/i,'').replace(/\/+$/,'')||'/';
 const key=p.split('/').filter(Boolean)[0]||'';
 const explained=new Set(['explained','infinity-stones','marvel-events','sacred-timeline-explained','road-to-doomsday','doctor-doom-explained','doomsday-character-guide','doomsday-post-credit-scenes','marvel-post-credit-scenes','multiverse-saga-post-credit-scenes','avengers-doomsday-guide','multiverse-earth-numbers']);
 if(!key)return '/';
 if(key==='fan-theories')return '/fan-theories/';
 if(explained.has(key))return '/explained/';
 if(key==='my-nexus'||key==='marvel-wrapped')return '/my-nexus/';
 if(key==='watch-planner')return '/watch-planner/';
 if(key==='mcu-watch-order')return '/mcu-watch-order/';
 if(key==='updates'||key==='weekly-nexus')return '/updates/';
 if(key==='release-calendar')return '/release-calendar/';
 if(['about','privacy-policy','editorial-standards','404.html'].includes(key))return '';
 return '/explore/';
}
function nexusNavigation(){
 const section=nexusNavigationSection(location.pathname);
 const nav=document.querySelector('#main-tabs');
 if(nav&&!nav.querySelector('a[href="/fan-theories/"]')){const a=document.createElement('a');a.href='/fan-theories/';a.textContent='Fan theories';nav.querySelector('a[href="/explained/"]')?.after(a);}
 if(nav)for(const a of nav.querySelectorAll('a[href]')){
   if(a.getAttribute('href')===section)a.setAttribute('aria-current','page');
   else a.removeAttribute('aria-current');
 }
 const dock=document.querySelector('.mobile-dock');
 if(dock){
   if(!dock.querySelector('a[href="/explained/"]')){
     const a=document.createElement('a');a.href='/explained/';
     a.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 6c-3-3-6-3-9-2v15c3-1 6-1 9 2 3-3 6-3 9-2V4c-3-1-6-1-9 2zm0 0v15"/></svg><span>Explained</span>';
     dock.querySelector('a[href="/release-calendar/"]')?.before(a);
   }
   const mobile=section==='/watch-planner/'?'/mcu-watch-order/':section==='/updates/'?'/explore/':section==='/fan-theories/'?'/explained/':section;
   for(const a of dock.querySelectorAll('a[href]')){
     if(a.getAttribute('href')===mobile)a.setAttribute('aria-current',section===mobile?'page':'location');
     else a.removeAttribute('aria-current');
   }
 }
}

  nexusNavigation();
  nexusOpenArchive();

  /* ---------- release status that changes over time ---------- */
  const now = new Date();
  $$("[data-rel]").forEach(el => { if (dateOf(el.dataset.rel) <= now) el.textContent = "Released"; });
  $$("[data-rel-soon]").forEach(el => { if (dateOf(el.dataset.relSoon) <= now) el.remove(); });
  $$("[data-countdown-days]").forEach(el => {
    const days = Math.ceil((dateOf(el.dataset.countdownDays) - now) / 864e5), n = $("[data-days]", el);
    if (days <= 0) { const b = n.parentElement; b.textContent = "Out now"; b.style.fontSize = "40px"; } else n.textContent = days;
  });

  /* ---------- countdown clocks ---------- */
  const clocks = $$("[data-countdown]");
  function tick() {
    const t = Date.now();
    clocks.forEach(el => {
      const ms = dateOf(el.dataset.countdown) - t;
      if (ms <= 0) { $(".cd-clock", el).hidden = true; $(".cd-done", el).hidden = false; el.classList.add("done"); return; }
      const s = Math.floor(ms / 1000), v = { d: Math.floor(s / 86400), h: Math.floor(s / 3600) % 24, m: Math.floor(s / 60) % 60, s: s % 60 };
      $$("[data-u]", el).forEach(b => { b.textContent = String(v[b.dataset.u]).padStart(b.dataset.u === "d" ? 1 : 2, "0"); });
    });
    const lab = $(".countdowns > .eyebrow");
    if (lab) lab.textContent = clocks.every(c => c.classList.contains("done")) ? "Out now" : clocks.some(c => c.classList.contains("done")) ? "Out now & coming soon" : "Coming soon";
  }
  if (clocks.length) { tick(); setInterval(tick, 1000); }

  /* ---------- quick-view pop-ups (links still work as normal pages) ---------- */
  const modal = $("#modal"), mBody = $("#mBody"), mBox = modal && $(".modal-box", modal);
  let lastFocus = null;
  function openModal(node, url) {
    if (modal.hidden) lastFocus = document.activeElement;
    nexusOpenArchive(node);
    mBody.replaceChildren(node);
    const full = document.createElement("div"); full.className = "mfull";
    full.innerHTML = `<a class="btn" href="${url}">Open full page →</a>`;
    mBody.appendChild(full);
    modal.hidden = false; document.body.classList.add("locked"); mBox.scrollTop = 0; $(".mclose", modal).focus();
  }
  function closeModal() {
    if (!modal || modal.hidden) return;
    modal.hidden = true; document.body.classList.remove("locked");
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus();
  }
  const cache = new Map();
  async function quick(a) {
    const url = a.href;
    try {
      let doc = cache.get(url);
      if (!doc) {
        const res = await fetch(url); if (!res.ok) throw new Error(res.status);
        doc = new DOMParser().parseFromString(await res.text(), "text/html"); cache.set(url, doc);
      }
      const art = doc.querySelector("[data-detail]"); if (!art) throw new Error("no detail");
      const node = art.cloneNode(true);
      node.querySelectorAll("[href]").forEach(x => x.setAttribute("href", new URL(x.getAttribute("href"), url).href));
      node.querySelectorAll("h1.dtitle").forEach(h => { const h2 = document.createElement("h2"); h2.className = h.className; h2.innerHTML = h.innerHTML; h.replaceWith(h2); });
      node.querySelectorAll("[data-rel]").forEach(el => { if (dateOf(el.dataset.rel) <= new Date()) el.textContent = "Released"; });
      openModal(node, url);
    } catch (err) { location.href = url; }
  }
  document.addEventListener("click", ev => {
    const close = ev.target.closest("[data-close]");
    if (close) { closeModal(); return; }
    const copy = ev.target.closest("[data-copy]");
    if (copy) {
      const text = copy.dataset.copy;
      const done = () => { copy.textContent = "Copied"; setTimeout(() => copy.textContent = "Copy address", 1600); };
      if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, () => selectMail());
      else selectMail();
      return;
    }
    const a = ev.target.closest("a[data-quick]");
    if (!a || !modal || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    ev.preventDefault(); quick(a);
  });
  function selectMail() { const m = $("#mail"); if (!m) return; const r = document.createRange(); r.selectNodeContents(m); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
  document.addEventListener("keydown", ev => {
    if (!modal || modal.hidden) return;
    if (ev.key === "Escape") { closeModal(); return; }
    if (ev.key === "Tab") {
      const f = $$("button,a[href]", mBox); if (!f.length) return;
      const a = f[0], z = f[f.length - 1];
      if (ev.shiftKey && document.activeElement === a) { ev.preventDefault(); z.focus(); }
      else if (!ev.shiftKey && document.activeElement === z) { ev.preventDefault(); a.focus(); }
    }
  });

  /* ---------- filter chips helper ---------- */
  function chipGroup(attr, onChange) {
    const chips = $$(`button[${attr}]`); if (!chips.length) return;
    chips.forEach(b => b.addEventListener("click", () => { chips.forEach(x => x.setAttribute("aria-pressed", x === b)); onChange(b.getAttribute(attr)); }));
  }

  /* timeline */
  if ($("#timelineOut")) {
    let tf = "all"; const q = $("#tlq");
    const apply = () => {
      const s = q.value.trim().toLowerCase(); let any = false;
      $$(".era").forEach(era => {
        let shown = 0;
        $$(".tl-row", era).forEach(r => { const ok = (tf === "all" || r.dataset.type === tf) && (!s || r.dataset.q.includes(s)); r.hidden = !ok; if (ok) shown++; });
        era.hidden = !shown; if (shown) any = true;
      });
      $("#tlEmpty").hidden = any;
    };
    chipGroup("data-tf", v => { tf = v; apply(); }); q.addEventListener("input", apply);
  }
  /* watch order */
  chipGroup("data-rf", v => {
    $$(".poster").forEach(p => p.hidden = !(v === "all" || p.dataset.type === v));
    $$(".phase-sec").forEach(s => s.hidden = !$$(".poster", s).some(p => !p.hidden));
  });
  /* characters */
  if ($("#roster")) {
    let cg = "all"; const q = $("#cq");
    const apply = () => {
      const s = q.value.trim().toLowerCase(); let any = false;
      $$(".rgrp").forEach(g => {
        let shown = 0;
        $$(".who", g).forEach(w => { const ok = !s || w.dataset.q.includes(s); w.hidden = !ok; if (ok) shown++; });
        g.hidden = !(shown && (cg === "all" || g.dataset.grp === cg)); if (!g.hidden) any = true;
      });
      $("#cEmpty").hidden = any;
    };
    chipGroup("data-cg", v => { cg = v; apply(); }); q.addEventListener("input", apply);
    const h = location.hash.replace("#grp-", "");
    if (location.hash.startsWith("#grp-")) { const b = $(`button[data-cg="${h}"]`); if (b) b.click(); }
  }
  /* earths */
  chipGroup("data-eg", v => {
    $$(".earth").forEach(x => x.hidden = !(v === "all" || x.dataset.eg === v));
    const num = $$(".earth").filter(x => !x.hidden && x.dataset.eg !== "other").length, oth = $$(".earth").filter(x => !x.hidden && x.dataset.eg === "other").length;
    const hs = $$(".egrp"); if (hs[0]) hs[0].hidden = !num; if (hs[1]) hs[1].hidden = !oth;
  });

  /* ---------- watch checklist (saved on this device) ---------- */
  const wl = $$("[data-wl]");
  if (wl.length) {
    const KEY = "nexus-doomsday-watched";
    let saved = []; try { saved = JSON.parse(localStorage.getItem(KEY) || "[]"); } catch (e) {}
    const update = () => {
      const done = wl.filter(x => x.checked); wl.forEach(x => x.closest(".wl-item").classList.toggle("done", x.checked));
      const c = $("[data-wl-count]"), bar = $(".wl-bar i"); if (c) c.textContent = done.length; if (bar) bar.style.width = (done.length / wl.length * 100) + "%";
      try { localStorage.setItem(KEY, JSON.stringify(done.map(x => x.dataset.wl))); } catch (e) {}
    };
    wl.forEach(x => { x.checked = saved.includes(x.dataset.wl); x.addEventListener("change", update); });
    update();
  }

  /* ---------- multiverse tree ---------- */
  const svg = $("#treeSvg");
  if (svg) {
    const sel = i => {
      $$(".br", svg).forEach(g => g.classList.toggle("on", +g.dataset.br === i));
      $$(".bpanel").forEach(p => p.hidden = +p.dataset.panel !== i);
    };
    svg.addEventListener("mouseover", e => { const g = e.target.closest(".br"); if (g) sel(+g.dataset.br); });
    svg.addEventListener("focusin", e => { const g = e.target.closest(".br"); if (g) sel(+g.dataset.br); });
    svg.addEventListener("click", e => { const g = e.target.closest(".br"); if (!g) return; sel(+g.dataset.br);
      if (matchMedia("(max-width: 900px)").matches) $("#treePanel").scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "nearest" }); });
    svg.addEventListener("keydown", e => { const g = e.target.closest(".br"); if (g && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); sel(+g.dataset.br); const p = $(`.bpanel[data-panel="${g.dataset.br}"] a`); if (p) p.focus(); } });
  }

  /* ---------- starfield ---------- */
  const cv = $("#stars");
  if (cv) {
    const ctx = cv.getContext("2d"), cols = ["#3A86FF", "#FFC83D", "#EF3A47", "#A066FF", "#2FC27A", "#FF8A2B"];
    let pts = [], w, h, running = false;
    const size = () => { const r = cv.getBoundingClientRect(), d = devicePixelRatio || 1; w = r.width; h = r.height; cv.width = w * d; cv.height = h * d; ctx.setTransform(d, 0, 0, d, 0, 0);
      pts = Array.from({ length: Math.round(w * h / 2600) }, () => ({ x: Math.random() * w, y: Math.random() * h, r: Math.random() * 1.4 + .3, c: Math.random() < .12 ? cols[Math.random() * 6 | 0] : "#ffffff", p: Math.random() * 6.28, v: Math.random() * .15 + .03 })); };
    const draw = t => {
      ctx.clearRect(0, 0, w, h);
      [[w * .82, h * .25, "#A066FF"], [w * .95, h * .85, "#3A86FF"], [w * .6, h * .05, "#FF8A2B"]].forEach(([x, y, c]) => { const g = ctx.createRadialGradient(x, y, 0, x, y, w * .35); g.addColorStop(0, c + "44"); g.addColorStop(1, c + "00"); ctx.fillStyle = g; ctx.fillRect(0, 0, w, h); });
      pts.forEach(s => { if (!reduce) { s.x -= s.v; if (s.x < 0) s.x = w; } ctx.globalAlpha = .45 + .45 * Math.sin(s.p + (reduce ? 0 : t / 900)); ctx.fillStyle = s.c; ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, 6.29); ctx.fill(); });
      ctx.globalAlpha = 1; if (!reduce && running) requestAnimationFrame(draw);
    };
    size(); addEventListener("resize", () => { size(); draw(0); });
    new IntersectionObserver(([en]) => { const was = running; running = en.isIntersecting; if (running && !was) requestAnimationFrame(draw); }).observe(cv);
    draw(0);
  }
})();

/* NEXUS archive navigation, local instant search, pointer glow and progress. */
(function(){
  'use strict';
  const nav=document.querySelector('.nav'), toggle=document.querySelector('.nav-toggle');
  if(nav&&toggle){toggle.addEventListener('click',()=>{const open=nav.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open));});document.addEventListener('keydown',e=>{if(e.key==='Escape'){nav.classList.remove('open');toggle.setAttribute('aria-expanded','false');}});document.addEventListener('click',e=>{if(!nav.contains(e.target)){nav.classList.remove('open');toggle.setAttribute('aria-expanded','false');}});}
  const index=window.NEXUS_SEARCH||[], trigger=document.querySelector('[data-search-open]');
  if(trigger&&index.length&&typeof HTMLDialogElement!=='undefined'){
    const dialog=document.createElement('dialog');dialog.className='archive-search';dialog.setAttribute('aria-label','Search the Nexus archive');
    dialog.innerHTML='<div class="search-head"><input type="search" aria-label="Search films, characters, places and guides" placeholder="Search the archive…" autocomplete="off"><button type="button" aria-label="Close search">ESC</button></div><div class="search-status" role="status" aria-live="polite"></div><div class="search-results"></div>';
    document.body.append(dialog);const input=dialog.querySelector('input'),results=dialog.querySelector('.search-results'),status=dialog.querySelector('.search-status');
    const script=[...document.scripts].find(s=>s.getAttribute('src') && s.src.includes('/assets/search-index.js'));const base=script?new URL('../',script.src):new URL('./',document.baseURI);const preview=script&&!script.getAttribute('src').startsWith('/');
    const norm=s=>String(s||'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'');
    function render(){const q=norm(input.value.trim()),terms=q.split(/\s+/).filter(Boolean);let matches=index.map((r,i)=>{const title=norm(r[0]),meta=norm(r.slice(2).join(' '));const ok=terms.every(t=>(title+' '+meta).includes(t));const score=title===q?100:title.startsWith(q)?50:title.includes(q)?30:10;return {r,i,ok,score};}).filter(x=>x.ok);if(q)matches.sort((a,b)=>b.score-a.score||a.i-b.i);else matches=matches.filter(x=>x.r[2]==='Guide');status.textContent=q?`${matches.length} match${matches.length===1?'':'es'}${matches.length>30?' · first 30 shown':''}`:`Explore ${index.length} archive entries`;results.replaceChildren();for(const {r} of matches.slice(0,30)){const a=document.createElement('a');a.className='search-result';a.href=new URL(r[1]+(preview?'index.html':''),base).href;const text=document.createElement('span'),b=document.createElement('b'),small=document.createElement('small'),kind=document.createElement('span');b.textContent=r[0];small.textContent=r[3];kind.className='result-kind';kind.textContent=r[2]+' ↗';text.append(b,small);a.append(text,kind);results.append(a);}}
    function open(){if(dialog.open)return;dialog.showModal();input.value='';render();input.focus();}
    trigger.addEventListener('click',open);dialog.querySelector('button').addEventListener('click',()=>dialog.close());dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});dialog.addEventListener('close',()=>trigger.focus());input.addEventListener('input',render);dialog.addEventListener('keydown',e=>{if(e.key==='ArrowDown'&&document.activeElement===input){const a=results.querySelector('a');if(a){e.preventDefault();a.focus();}}else if(e.key==='ArrowDown'||e.key==='ArrowUp'){const a=document.activeElement;if(a.classList.contains('search-result')){e.preventDefault();(e.key==='ArrowDown'?a.nextElementSibling:a.previousElementSibling||input)?.focus();}}});
    document.addEventListener('keydown',e=>{if((e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)&&!document.activeElement.isContentEditable)||((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k')){if(document.querySelector('#modal:not([hidden])'))return;e.preventDefault();open();}});
  }
  if(matchMedia('(pointer:fine)').matches&&!matchMedia('(prefers-reduced-motion:reduce)').matches){document.querySelectorAll('.xcard').forEach(c=>c.addEventListener('pointermove',e=>{const r=c.getBoundingClientRect();c.style.setProperty('--mx',`${e.clientX-r.left}px`);c.style.setProperty('--my',`${e.clientY-r.top}px`);}));}
  const progress=document.createElement('div');progress.className='reading-progress';progress.setAttribute('aria-hidden','true');document.body.append(progress);let scheduled=false;function update(){const h=document.documentElement.scrollHeight-innerHeight;progress.style.width=(h>0?Math.min(100,scrollY/h*100):0)+'%';scheduled=false;}addEventListener('scroll',()=>{if(!scheduled){scheduled=true;requestAnimationFrame(update);}},{passive:true});addEventListener('resize',update);update();
})();

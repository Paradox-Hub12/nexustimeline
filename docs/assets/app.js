/* Nexus Timeline – shared page script */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const dateOf = d => { const p = d.split("-").map(Number); return new Date(p[0], p[1] - 1, p[2] || 1); };
  const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];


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
  let lastFocus = null, quickRequest = 0;
  const inerted = [];
  function lockBackground() {
    for (const el of document.body.children) {
      if (el === modal || el.contains(modal) || el.inert || /^(SCRIPT|STYLE|LINK)$/.test(el.tagName)) continue;
      el.inert = true; inerted.push(el);
    }
  }
  function unlockBackground() { for (const el of inerted.splice(0)) el.inert = false; }
  function modalFocusables() {
    return $$('a[href],button,input,select,textarea,summary,[tabindex],[contenteditable="true"]',mBox).filter(el => !el.matches(':disabled') && el.tabIndex >= 0 && !el.closest('[hidden],[inert],[aria-hidden="true"]') && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
  }
  function openModal(node, url) {
    if (modal.hidden) lastFocus = document.activeElement;
    mBody.replaceChildren(node);
    const full = document.createElement("div"); full.className = "mfull";
    const fullLink = document.createElement("a"); fullLink.className = "btn"; fullLink.href = url; fullLink.textContent = "Open full page →"; full.append(fullLink);
    mBody.appendChild(full);
    modal.hidden = false; lockBackground(); document.body.classList.add("locked"); mBox.scrollTop = 0; $(".mclose", modal).focus();
  }
  function closeModal() {
    ++quickRequest;
    if (!modal || modal.hidden) return;
    modal.hidden = true; unlockBackground(); document.body.classList.remove("locked");
    mBody.replaceChildren();
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus({preventScroll:true});
    lastFocus = null;
  }
  const cache = new Map();
  async function quick(a) {
    const url = a.href, request = ++quickRequest;
    try {
      let doc = cache.get(url);
      if (!doc) {
        const res = await fetch(url); if (!res.ok) throw new Error(res.status);
        doc = new DOMParser().parseFromString(await res.text(), "text/html");
        if (cache.size >= 12) cache.delete(cache.keys().next().value);
        cache.set(url, doc);
      }
      if (request !== quickRequest) return;
      const art = doc.querySelector("[data-detail]"); if (!art) throw new Error("no detail");
      const node = art.cloneNode(true);
      node.querySelectorAll("[href]").forEach(x => x.setAttribute("href", new URL(x.getAttribute("href"), url).href));
      node.querySelectorAll("h1.dtitle").forEach(h => { const h2 = document.createElement("h2"); h2.className = h.className; h2.innerHTML = h.innerHTML; h.replaceWith(h2); });
      node.querySelectorAll("[data-rel]").forEach(el => { if (dateOf(el.dataset.rel) <= new Date()) el.textContent = "Released"; });
      // Prefix IDs only when they collide with the underlying document; keep local label and fragment references aligned.
      const idMap = new Map();
      for (const el of [node,...node.querySelectorAll("[id]")]) {
        if (!el.id || !document.getElementById(el.id) || mBody.contains(document.getElementById(el.id))) continue;
        const old = el.id; let next = "quick-" + old; while(document.getElementById(next)||node.querySelector("[id='"+CSS.escape(next)+"']")) next = "quick-" + next;
        idMap.set(old,next); el.id = next;
      }
      for (const el of [node,...node.querySelectorAll("[for],[aria-labelledby],[aria-describedby],[aria-controls],[href]")]) {
        for (const key of ["for","aria-labelledby","aria-describedby","aria-controls"]) if(el.hasAttribute(key)) el.setAttribute(key,el.getAttribute(key).split(/\s+/).map(id=>idMap.get(id)||id).join(" "));
        if(el.hasAttribute("href")){const u=new URL(el.getAttribute("href"),url),original=new URL(url);const id=u.hash.slice(1);if(u.origin===original.origin&&u.pathname===original.pathname&&idMap.has(id))el.setAttribute("href","#"+idMap.get(id));}
      }
      openModal(node, url);
    } catch (err) { if(request === quickRequest) location.href = url; }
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
    if (!a || !modal || a.origin !== location.origin || (a.target && a.target !== "_self") || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    ev.preventDefault(); quick(a);
  });
  function selectMail() { const m = $("#mail"); if (!m) return; const r = document.createRange(); r.selectNodeContents(m); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
  document.addEventListener("keydown", ev => {
    if (!modal || modal.hidden) { if(ev.key === "Escape") ++quickRequest; return; }
    if (ev.key === "Escape") { ev.preventDefault(); closeModal(); return; }
    if (ev.key === "Tab") {
      const f = modalFocusables(); if (!f.length) { ev.preventDefault(); $(".mclose", modal).focus(); return; }
      const a = f[0], z = f[f.length - 1], active = document.activeElement;
      if (ev.shiftKey && (active === a || !f.includes(active))) { ev.preventDefault(); z.focus(); }
      else if (!ev.shiftKey && (active === z || !f.includes(active))) { ev.preventDefault(); a.focus(); }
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
  if(nav&&toggle){toggle.addEventListener('click',()=>{const open=nav.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open));});document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){const focused=nav.contains(document.activeElement);nav.classList.remove('open');toggle.setAttribute('aria-expanded','false');if(focused&&!document.querySelector('dialog[open],#modal:not([hidden])'))toggle.focus({preventScroll:true});}});document.addEventListener('click',e=>{if(!nav.contains(e.target)){nav.classList.remove('open');toggle.setAttribute('aria-expanded','false');}});}
  const index=window.NEXUS_SEARCH||[], trigger=document.querySelector('[data-search-open]');
  /* NEXUS_SEARCH_ENGINE_BEGIN */
function createNexusSearch(index,aliases){
 const norm=s=>String(s||"").toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g,"").replace(/[’']/g,"").replace(/&/g," and ").replace(/[^a-z0-9]+/g," ").trim().replace(/\s+/g," ");
 const compact=s=>norm(s).replace(/ /g,"");
 const group=r=>r[1].startsWith("characters/")?"Characters":r[1].startsWith("movies/")||r[1].startsWith("shows/")?"Screen titles":r[1].startsWith("places/")?"Places":r[1].startsWith("encyclopedia/")?"Encyclopedia":r[2]==="Game"?"Games":"Guides & tools";
 const items=index.map((r,i)=>{const title=norm(r[0]),slug=norm(r[1].split("/").filter(Boolean).pop()),alias=(aliases[r[1]]||[]).map(norm),meta=norm(r.slice(2).join(" ")),hay=[title,slug,...alias,meta].join(" ");return{r,i,title,slug,alias,meta,hay,words:[...new Set([title,slug,...alias].join(" ").split(" "))],group:group(r)}});
 function distance(a,b,max){if(Math.abs(a.length-b.length)>max)return max+1;let prev=Array.from({length:b.length+1},(_,i)=>i),older=null;for(let i=1;i<=a.length;i++){let cur=[i];for(let j=1;j<=b.length;j++){let v=Math.min(cur[j-1]+1,prev[j]+1,prev[j-1]+(a[i-1]===b[j-1]?0:1));if(older&&i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])v=Math.min(v,older[j-2]+1);cur[j]=v;}older=prev;prev=cur;}return prev[b.length];}
 function search(query,facet="All"){const q=norm(query),tokens=q.split(" ").filter(Boolean),cq=compact(q);const pool=items.filter(x=>facet==="All"||x.group===facet);if(!q)return pool.filter(x=>facet!=="All"||x.r[2]==="Guide").map(x=>({...x,score:0,approx:false}));let matched=[];
 for(const x of pool){const names=[x.title,x.slug,...x.alias];let score=0;if(x.title===q)score=130;else if(x.alias.includes(q))score=125;else if(x.slug===q)score=120;else if(names.some(n=>compact(n)===cq))score=115;else if(x.title.startsWith(q))score=90;else if(x.alias.some(n=>n.startsWith(q)))score=85;else if(names.some(n=>n.includes(q)))score=75;else if(tokens.every(t=>x.hay.includes(t)))score=40+tokens.filter(t=>x.title.includes(t)).length*4;if(score)matched.push({...x,score,approx:false});}
 if(!matched.length&&tokens.length<=6&&q.length>=4){for(const x of pool){let penalty=0,changed=0,ok=true;for(const t of tokens){if(x.hay.includes(t))continue;if(t.length<4){ok=false;break;}let max=t.length>=8?2:1,d=Math.min(...x.words.filter(w=>w.length>=4).map(w=>distance(t,w,max)),max+1);if(d>max){ok=false;break;}penalty+=d;changed++;}if(ok&&changed<=2&&changed>0)matched.push({...x,score:25-penalty*4,approx:true});}}
 return matched.sort((a,b)=>b.score-a.score||a.i-b.i);}
 return{search,norm};
}
/* NEXUS_SEARCH_ENGINE_END */
  let engineInstance;const getEngine=()=>engineInstance||(engineInstance=createNexusSearch(index,{"characters/iron-man/":["iron man","tony stark","rdj","robert downey jr"],"characters/captain-america-steve-rogers/":["captain america","cap","steve rogers","chris evans"],"characters/captain-america-sam-wilson/":["captain america","falcon","sam wilson","anthony mackie"],"characters/hulk/":["hulk","bruce banner","mark ruffalo"],"characters/black-widow/":["black widow","natasha romanoff","scarlett johansson"],"characters/hawkeye/":["hawkeye","ronin","clint barton"],"characters/spider-man/":["spiderman","spider man","peter parker","tom holland","mcu spider man"],"characters/spider-man-tobey-maguire/":["spiderman","spider man","tobey maguire","raimi peter parker"],"characters/spider-man-andrew-garfield/":["spiderman","spider man","andrew garfield","webb peter parker"],"characters/doctor-strange/":["dr strange","doctor strange","stephen strange","benedict cumberbatch"],"characters/scarlet-witch/":["scarlet witch","wanda","wanda maximoff","elizabeth olsen"],"characters/black-panther-tchalla/":["black panther","tchalla","chadwick boseman"],"characters/shuri/":["black panther","shuri","letitia wright"],"characters/captain-marvel/":["captain marvel","carol danvers","brie larson"],"characters/star-lord/":["starlord","star lord","peter quill"],"characters/winter-soldier/":["winter soldier","bucky barnes","white wolf"],"characters/deadpool/":["deadpool","wade wilson","ryan reynolds"],"characters/wolverine/":["wolverine","logan","hugh jackman"],"characters/mister-fantastic/":["mr fantastic","mister fantastic","reed richards","pedro pascal"],"characters/invisible-woman/":["invisible woman","sue storm","susan storm"],"characters/human-torch/":["human torch","johnny storm"],"characters/the-thing/":["the thing","ben grimm"],"characters/war-machine/":["war machine","rhodey","james rhodes"],"characters/the-wasp/":["wasp","hope van dyne"],"characters/ant-man/":["antman","ant man","scott lang"],"characters/ms-marvel/":["ms marvel","kamala khan"],"characters/she-hulk/":["shehulk","she hulk","jennifer walters"],"characters/red-hulk/":["red hulk","thunderbolt ross","thaddeus ross"],"characters/sentry/":["sentry","bob reynolds","robert reynolds"],"characters/doctor-doom/":["dr doom","doctor doom","victor von doom"],"characters/professor-x/":["professor x","charles xavier","patrick stewart","james mcavoy"],"characters/magneto/":["magneto","erik lehnsherr","ian mckellen","michael fassbender"],"characters/beast/":["beast","hank mccoy","kelsey grammer","nicholas hoult"],"characters/green-goblin/":["green goblin","norman osborn"],"characters/doctor-octopus/":["doc ock","doctor octopus","otto octavius"],"characters/mysterio/":["mysterio","quentin beck"],"characters/venom/":["venom","eddie brock"],"characters/the-watcher/":["watcher","uatu"],"encyclopedia/mjolnir/":["mjolnir","thor hammer","thors hammer"],"encyclopedia/tesseract/":["tesseract","cosmic cube","space stone container"],"encyclopedia/space-stone/":["space stone","blue infinity stone"],"encyclopedia/mind-stone/":["mind stone","yellow infinity stone"],"encyclopedia/power-stone/":["power stone","purple infinity stone"],"encyclopedia/time-stone/":["time stone","green infinity stone"],"encyclopedia/reality-stone/":["reality stone","aether","red infinity stone"],"encyclopedia/soul-stone/":["soul stone","orange infinity stone"],"encyclopedia/time-variance-authority/":["tva","time variance authority"],"places/tva/":["tva headquarters","time variance authority headquarters"],"encyclopedia/shield/":["shield","s h i e l d"],"encyclopedia/xaviers-school/":["x mansion","xavier school","xaviers school"],"encyclopedia/baxter-building/":["baxter building","fantastic four headquarters"],"encyclopedia/future-foundation/":["future foundation"],"encyclopedia/jarvis-ai/":["jarvis","j a r v i s"],"encyclopedia/friday-ai/":["friday","f r i d a y"],"encyclopedia/edith/":["edith","e d i t h"],"encyclopedia/barf/":["barf","b a r f"],"encyclopedia/the-snap/":["snap","thanos snap","decimation"],"encyclopedia/blip/":["blip","restoration","five years"],"encyclopedia/avengers-civil-war/":["avengers split","civil war event"],"encyclopedia/knull/":["knull","symbiote creator"],"avengers-doomsday-guide/":["doomsday central","avengers doomsday guide","doomsday preparation"],"road-to-doomsday/":["road to doomsday","doomsday recap","avengers xmen fantastic four"],"watch-planner/":["watch planner","watch schedule","watchlist planner"],"multiverse-earth-numbers/":["earth numbers","earth 616","earth 828","earth 838","earth 10005","earth 199999"],"multiverse-map/":["universe map","multiverse map","earth map"],"universe-comparison/":["compare universes","compare variants","universe comparison"],"relationship-explorer/":["connections","relationship graph","relationship explorer"],"character-journeys/":["character timeline","character journey"],"artifact-histories/":["artifact ownership","artifact timeline","object history"],"places/":["atlas","marvel atlas","locations"],"marvel-events/":["event timeline","historical events","marvel events"],"artifacts/":["artifacts","relics","marvel objects"],"movies/avengers-infinity-war/":["infinity war","avengers 3"],"movies/avengers-endgame/":["endgame","avengers 4"],"movies/the-avengers/":["avengers assemble","avengers 2012"],"movies/avengers-doomsday/":["avengers 5","avengers doomsday"],"movies/the-fantastic-four-first-steps/":["fantastic 4 first steps","f4 first steps","fantastic four 2025"],"movies/thunderbolts/":["thunderbolts","new avengers"],"movies/spider-man-no-way-home/":["nwh","no way home","spiderman no way home"],"movies/doctor-strange-in-the-multiverse-of-madness/":["mom","multiverse of madness","doctor strange 2"],"movies/deadpool-and-wolverine/":["deadpool 3","deadpool wolverine"],"shows/loki-season-1/":["loki s1","loki season one"],"shows/loki-season-2/":["loki s2","loki season two"],"shows/the-falcon-and-the-winter-soldier/":["fatws","falcon winter soldier"]}));
  const script=[...document.scripts].find(s=>s.getAttribute('src')&&s.src.includes('/assets/search-index.js'));const base=script?new URL('../',script.src):new URL('./',document.baseURI);const preview=script&&!script.getAttribute('src').startsWith('/');
  const route=p=>new URL(p+(preview?'index.html':''),base).href;
  const facets=['All','Characters','Screen titles','Encyclopedia','Places','Guides & tools','Games'];
  const makeFacets=()=>{const s=document.createElement('select');s.setAttribute('aria-label','Filter archive by category');for(const f of facets){const o=document.createElement('option');o.value=o.textContent=f;s.append(o);}return s;};
  function renderSearch(input,facet,results,status,limit,more){const q=input.value.trim(),matches=getEngine().search(q,facet.value);const approx=matches[0]?.approx;status.textContent=(q||facet.value!=='All')?matches.length+' matching entries'+(approx?' · approximate spelling matches':'')+(matches.length>limit?' · first '+limit+' shown':''):'Explore '+index.length+' archive entries';results.replaceChildren();for(const {r,group} of matches.slice(0,limit)){const a=document.createElement('a');a.className='search-result';a.href=route(r[1]);const text=document.createElement('span'),b=document.createElement('b'),small=document.createElement('small'),kind=document.createElement('span');b.textContent=r[0];small.textContent=r[3];kind.className='result-kind';kind.textContent=group+' ↗';text.append(b,small);a.append(text,kind);results.append(a);}if(!matches.length){const p=document.createElement('p');p.textContent='No matching entries. Try a shorter name, an alias, or a different category.';results.append(p);}if(more){const u=new URL(route('search/'));u.searchParams.set('q',q);u.searchParams.set('type',facet.value);more.href=u.href;more.hidden=false;}return matches.length;}
  if(trigger&&index.length&&typeof HTMLDialogElement!=='undefined'){
    const dialog=document.createElement('dialog');dialog.className='archive-search';dialog.setAttribute('aria-label','Search the Nexus archive');
    dialog.innerHTML='<div class="search-head"><input type="search" aria-label="Search films, characters, places and guides" placeholder="Search names, aliases, titles…" autocomplete="off"><button type="button" aria-label="Close search">ESC</button></div><div class="n39-facet"></div><div class="search-status" role="status" aria-live="polite"></div><div class="search-results"></div><div class="n39-more"><a href="/search/">Open full search →</a></div>';
    document.body.append(dialog);const input=dialog.querySelector('input'),results=dialog.querySelector('.search-results'),status=dialog.querySelector('.search-status'),facet=makeFacets(),more=dialog.querySelector('.n39-more a');dialog.querySelector('.n39-facet').append(facet);
    function render(){renderSearch(input,facet,results,status,30,more);}
    function open(){if(dialog.open)return;dialog.showModal();input.value='';facet.value='All';render();input.focus();}
    trigger.addEventListener('click',open);dialog.querySelector('button').addEventListener('click',()=>dialog.close());dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});dialog.addEventListener('close',()=>trigger.focus());input.addEventListener('input',render);facet.addEventListener('change',render);dialog.addEventListener('keydown',e=>{const active=document.activeElement;if(e.key==='Escape'&&active?.tagName!=='SELECT'){e.preventDefault();e.stopPropagation();dialog.close();return;}if(e.key==='Enter'&&active===input&&input.value.trim()){const first=results.querySelector('a');if(first){e.preventDefault();first.click();}}if(e.key==='ArrowDown'&&active===input){const a=results.querySelector('a');if(a){e.preventDefault();a.focus();}}else if((e.key==='ArrowDown'||e.key==='ArrowUp')&&active.classList.contains('search-result')){e.preventDefault();const links=[...results.querySelectorAll('a.search-result')],i=links.indexOf(active);if(e.key==='ArrowDown')links[Math.min(i+1,links.length-1)]?.focus();else (links[i-1]||input).focus();}});
    document.addEventListener('keydown',e=>{const a=document.activeElement;if((e.key==='/'&&!e.ctrlKey&&!e.metaKey&&a&&!['INPUT','TEXTAREA','SELECT'].includes(a.tagName)&&!a.isContentEditable)||((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k')){if(document.querySelector('#modal:not([hidden]),dialog[open]'))return;e.preventDefault();open();}});
  }
  const full=document.querySelector('[data-n39-search]');if(full&&index.length){const input=full.querySelector('input'),facet=makeFacets(),results=full.querySelector('.search-results'),status=full.querySelector('.search-status'),more=full.querySelector('[data-n39-more]');full.querySelector('.n39-facet').append(facet);const u=new URL(location.href);input.value=u.searchParams.get('q')||'';const f=u.searchParams.get('type');if(facets.includes(f))facet.value=f;let limit=60;function render(){const n=renderSearch(input,facet,results,status,limit);more.hidden=n<=limit;const next=new URL(location.href);if(input.value.trim())next.searchParams.set('q',input.value.trim());else next.searchParams.delete('q');if(facet.value!=='All')next.searchParams.set('type',facet.value);else next.searchParams.delete('type');history.replaceState(null,'',next.pathname+next.search+next.hash);}input.addEventListener('input',()=>{limit=60;render();});facet.addEventListener('change',()=>{limit=60;render();});more.addEventListener('click',()=>{const previous=limit;limit+=60;render();results.querySelectorAll('a.search-result')[previous]?.focus();});render();}
  if(matchMedia('(pointer:fine)').matches&&!matchMedia('(prefers-reduced-motion:reduce)').matches){document.querySelectorAll('.xcard').forEach(c=>c.addEventListener('pointermove',e=>{const r=c.getBoundingClientRect();c.style.setProperty('--mx',`${e.clientX-r.left}px`);c.style.setProperty('--my',`${e.clientY-r.top}px`);}));}
  const progress=document.createElement('div');progress.className='reading-progress';progress.setAttribute('aria-hidden','true');document.body.append(progress);let scheduled=false;function update(){const h=document.documentElement.scrollHeight-innerHeight;progress.style.width=(h>0?Math.min(100,scrollY/h*100):0)+'%';scheduled=false;}addEventListener('scroll',()=>{if(!scheduled){scheduled=true;requestAnimationFrame(update);}},{passive:true});addEventListener('resize',update);update();
})();

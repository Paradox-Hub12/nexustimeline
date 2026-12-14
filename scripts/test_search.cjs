const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const app=fs.readFileSync('docs/assets/app.js','utf8');
const engine=app.split('/* NEXUS_SEARCH_ENGINE_BEGIN */')[1].split('/* NEXUS_SEARCH_ENGINE_END */')[0];
const aliasMatch=app.match(/createNexusSearch\(index,(\{[^\n]+\})\)\);/);
assert(aliasMatch,'Alias registry missing');const aliases=JSON.parse(aliasMatch[1]);
const ix=fs.readFileSync('docs/assets/search-index.js','utf8'),rows=JSON.parse(ix.slice(ix.indexOf('=')+1).trim().replace(/;$/,''));
const ctx=vm.createContext({});vm.runInContext(engine,ctx);const search=ctx.createNexusSearch(rows,aliases);
const cases=[['wanda','Characters','characters/scarlet-witch/'],['tva','Encyclopedia','encyclopedia/time-variance-authority/'],['cerebo','Encyclopedia','encyclopedia/cerebro/'],['mjolnir','Encyclopedia','encyclopedia/mjolnir/'],['dr doom','Characters','characters/doctor-doom/'],['spiderman','Characters','characters/spider-man/'],['avengers 4','Screen titles','movies/avengers-endgame/'],['watch planner','Guides & tools','watch-planner/']];
for(const [q,f,p] of cases){const hits=search.search(q,f);assert.equal(hits[0]?.r[1],p,q+' top result');}
assert.equal(search.search('cerebo','Encyclopedia')[0].approx,true,'Approximate label');assert.equal(search.search('zzzzzzzzzzzzzzzz','All').length,0,'No results');assert.equal(new Set(rows.map(r=>r[1])).size,rows.length,'Unique routes');
for(const p of Object.keys(aliases))assert(rows.some(r=>r[1]===p),'Alias target '+p);
console.log('M39 SEARCH TESTS: '+(cases.length+3)+' checks passed; '+rows.length+' indexed routes, '+Object.keys(aliases).length+' alias groups');
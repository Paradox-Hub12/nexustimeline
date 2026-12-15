/* Read-only view of existing local challenge records. */
(()=>{
'use strict';
const hosts=[...document.querySelectorAll('[data-nux-daily-checkpoint]')];
if(!hosts.length)return;
const keys={trivia:'nexus-v4-trivia-v1',timeline:'nexus-timeline-challenge-v1',character:'nexus-character-challenge-v1'};
function read(key){
    try{const raw=localStorage.getItem(key);if(raw===null)return {value:null,ok:true};const value=JSON.parse(raw);return {value,ok:!!value&&typeof value==='object'&&!Array.isArray(value)};}
    catch(_){return {value:null,ok:false};}
}
function evaluate(){
    const day=new Date().toISOString().slice(0,10),t=read(keys.trivia),l=read(keys.timeline),c=read(keys.character);
    const q=t.value?.[day],a=l.value?.daily?.[day],b=c.value?.daily?.[day],questions=window.NEXUS_DAILY?.questions||[];
    const validQ=q&&Number.isInteger(q.question)&&Array.isArray(questions[q.question]?.[1])&&Number.isInteger(q.choice)&&q.choice>=0&&q.choice<questions[q.question][1].length;
    const validA=a&&Number.isInteger(a.score)&&a.score>=0&&a.score<=5&&Array.isArray(a.order)&&a.order.length===5&&new Set(a.order).size===5&&a.order.every(x=>typeof x==='string'&&/^movies\/[a-z0-9-]+\/$/.test(x));
    const validB=b&&typeof b.id==='string'&&b.id.length>0&&b.id.length<=100&&Number.isInteger(b.score)&&b.score>=0&&b.score<=3;
    const records=[
      ['trivia',!!validQ,validQ?(questions[q.question][2]===q.choice?'Completed · correct':'Completed · review the answer'):'Not yet completed',t.ok],
      ['timeline',!!validA,validA?'Completed · '+a.score+'/5 positions':'Not yet completed',l.ok],
      ['character',!!validB,validB?'Completed · '+b.score+'/3 points':'Not yet completed',c.ok]
    ];
    const count=records.filter(r=>r[1]).length,unavailable=records.some(r=>!r[3]);
    for(const host of hosts){
        const status=host.querySelector('[data-nux-daily-status]');
        status.textContent=unavailable?day+' UTC · '+count+' of 3 saved results found. Some local records are unavailable.':day+' UTC · '+count+' of 3 daily activities completed on this browser.';
        for(const [id,complete,label,ok] of records){
            const node=host.querySelector('[data-nux-daily="'+id+'"]');
            node.textContent=ok?label:'Local result unavailable';
            node.dataset.completed=String(complete);
        }
    }
}
evaluate();
document.addEventListener('nexus:daily-change',evaluate);
window.addEventListener('storage',e=>{if(e.key===null||Object.values(keys).includes(e.key))evaluate();});
window.addEventListener('pageshow',evaluate);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)evaluate();});
})();

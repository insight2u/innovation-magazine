(()=>{'use strict';
const css=document.createElement('style');
css.textContent='#today-grid{margin-top:6px;grid-column:1/-1;flex:0 0 100%;width:100%;max-width:100%;box-sizing:border-box}#section-today{max-width:100%}#today-lead{padding:14px 0 18px;border-top:3px solid #086b70;border-bottom:1px solid #a8bab3}#today-lead h3{font-size:clamp(22px,5vw,30px);line-height:1.45;margin:6px 0}#today-lead .lead-tag{display:inline-block;font-size:12px;font-weight:700;color:#fff;background:#086b70;padding:2px 8px;border-radius:4px}#today-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px}#today-cols .innovation-current-card{padding:16px 0;min-width:0}#today-cols .innovation-current-card h3{font-size:19px;line-height:1.5}#today-cols .innovation-current-card p:not(.timeline-note){font-size:14px;line-height:1.65;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}@media(max-width:700px){#today-cols{grid-template-columns:1fr}}#today-lead p:not(.timeline-note){font-size:15px;line-height:1.7}';
document.head.append(css);
function build(){const sec=document.getElementById('section-today');if(!sec||document.getElementById('today-grid'))return;
const all=[...document.querySelectorAll('.innovation-section .innovation-current-card')];
const seen=new Set(),cards=[];
for(const c of all){const a=c.querySelector('h3 a');if(!a)continue;const h=a.getAttribute('href');if(seen.has(h))continue;seen.add(h);const m=(c.querySelector('.timeline-note')||{}).textContent||'';const d=(m.match(/(\d{4})\.(\d{2})\.(\d{2})/)||[]).slice(1).join('');cards.push({c:c.cloneNode(true),d});}
if(!cards.length)return;
cards.sort((x,y)=>y.d.localeCompare(x.d));
const grid=document.createElement('div');grid.id='today-grid';
const lead=document.createElement('div');lead.id='today-lead';const tag=document.createElement('span');tag.className='lead-tag';tag.textContent='대표 기사';const lc=cards[0].c;lc.style.cssText='padding:0;border:0';lead.append(tag,lc);
const cols=document.createElement('div');cols.id='today-cols';for(const x of cards.slice(1,25))cols.append(x.c);
grid.append(lead,cols);
sec.querySelectorAll(':scope>.innovation-current-card').forEach(e=>e.remove());
const arch=sec.querySelector(':scope>.section-archive-link');arch?sec.insertBefore(grid,arch):sec.append(grid);}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',build);else build();
})();

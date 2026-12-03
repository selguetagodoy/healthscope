(function(){'use strict';
if(document.body.dataset.view!=='global-results')return;
const q=(new URLSearchParams(location.search).get('q')||'').trim(), input=document.getElementById('globalQuery'),target=document.getElementById('global-search-results'),summary=document.getElementById('global-search-summary');
if(input)input.value=q;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=v=>String(v??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
if(!q){summary.textContent='Busca un medicamento, enfermedad, organización, código o tema.';return}
summary.textContent='Buscando «'+q+'»…';
const words=norm(q).split(/\s+/).filter(Boolean);
const sources=[['events','Decisiones y noticias','radar'],['coverage','GES y Ley Ricarte Soto','cobertura'],['epof','Enfermedades raras','enfermedades-raras'],['isp','Registro sanitario ISP','medicamentos'],['actors','Actores sanitarios','stakeholders'],['social','Prensa y redes','prensa'],['budget','Presupuesto','presupuesto'],['clinical','Estudios clínicos','ensayos-clinicos'],['patents','Patentes','patentes'],['tenders','Licitaciones y adjudicaciones','compras'],['procurement','Órdenes de compra','compras-farmaceuticas']];
const results=sources.map(()=>null);let count=0;
function draw(){target.innerHTML=results.filter(Boolean).join('');summary.textContent=count.toLocaleString('es-CL')+' coincidencias por registro para «'+q+'».'}
async function readSource(id){
 const path=id==='events'?'./events.json':id==='tenders'?'./data/tenders.json':'./data/search/'+id+'.json';
 if(['clinical','patents','procurement'].includes(id)&&typeof DecompressionStream==='function'){
  try{const r=await fetch(path+'.gz',{cache:'no-cache'});if(r.ok&&r.body){const d=await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json();if(Array.isArray(d))return d}}catch(e){/* fallback */}
 }
 const r=await fetch(path,{cache:'no-cache'});if(!r.ok)throw Error(id);return r.json()
}
Promise.allSettled(sources.map(async([id,label,route],i)=>{const d=await readSource(id);let historic=[];if(id==='tenders'){try{const h=await fetch('./data/tenders-history.json');if(h.ok)historic=(await h.json()).rows||[];}catch{}}const rows=id==='tenders'?[...new Map([...d.rows.map(r=>({...r,status:'Abierta'})),...historic].map(r=>[r.code,r])).values()].map(r=>[r.name,r.code,r.category,r.buyer,r.status]):id==='events'?d.filter(r=>r.status==='Verificado').map(r=>[r.title,r.authority,r.summary,r.implications,r.medication,(r.topics||[]).join(' '),r.date]):d,hits=rows.filter(r=>window.HealthScopePharma?!!window.HealthScopePharma.match(r.join(' '),q):words.every(w=>norm(r.join(' ')).includes(w)));if(!hits.length)return;count+=hits.length;results[i]='<article class="coverage-card search-result"><span class="coverage-tag">'+esc(label)+'</span><h3>'+hits.length.toLocaleString('es-CL')+' coincidencias</h3>'+hits.slice(0,5).map(r=>'<p>'+esc(r[0])+(r[1]?' · '+esc(r[1]):'')+'</p>').join('')+'<a class="text-link" href="./'+route+'/?q='+encodeURIComponent(q)+(id==='tenders'?'#licitaciones-vigentes':'')+'">Explorar '+esc(label.toLowerCase())+' →</a></article>';draw()})).then(out=>{draw();if(!count)summary.textContent='Sin coincidencias para «'+q+'» en los catálogos consultados.';if(out.some(r=>r.status==='rejected'))summary.textContent+=' Resultados de los catálogos disponibles.'});
})();
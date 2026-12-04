// Versão celular: lê os arquivos do repositório direto do GitHub (repositório público: sem token).
const REPO='sertanejachic-dev/relatorios-sertanejachic';
const tk=()=>{try{return localStorage.getItem('tk')||''}catch{return ''}};
async function gh(p){const h={Accept:'application/vnd.github+json'};if(tk())h.Authorization='Bearer '+tk();
 const r=await fetch('https://api.github.com/repos/'+REPO+p,{headers:h});if(!r.ok)throw new Error('GitHub '+r.status);return r.json()}
async function arquivo(p){const j=await gh('/contents/'+p);const b=atob(j.content.replace(/\n/g,''));return JSON.parse(new TextDecoder().decode(Uint8Array.from(b,c=>c.charCodeAt(0))))}
const tentar=async p=>{try{return await arquivo(p)}catch{return null}};
window.api={
 setToken:async t=>{localStorage.setItem('tk',t.trim());return true},hasToken:async()=>!!tk(),
 dados:async()=>{const l=await gh('/contents/relatorios');const nomes=l.map(x=>x.name).filter(n=>n.endsWith('.json')).sort().slice(-30);
  const relatorios=await Promise.all(nomes.map(n=>arquivo('relatorios/'+n)));
  const [vendas,audiencia,t1,i1,y1,t2,i2,y2]=await Promise.all(['data/vendas.json','data/audiencia.json','data/tiktok_respondidos.json','data/instagram_respondidos.json','data/youtube_respondidos.json','data/tiktok_comentarios_vistos.json','data/instagram_comentarios_vistos.json','data/youtube_comentarios_vistos.json'].map(tentar));
  return{relatorios,vendas,audiencia,
   respondidos:(t1||[]).map(x=>({...x,rede:'TikTok'})).concat((i1||[]).map(x=>({...x,rede:'Instagram'})),(y1||[]).map(x=>({...x,rede:'YouTube'}))),
   vistos:(t2||[]).concat(i2||[],y2||[]),atualizado:new Date().toISOString()}}};
if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});

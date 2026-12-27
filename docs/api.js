// Versão celular: lê os arquivos do repositório direto do GitHub (repositório público: sem token).
const REPO='sertanejachic-dev/relatorios-sertanejachic';
const tk=()=>{try{return localStorage.getItem('tk')||''}catch{return ''}};
async function arquivo(p){const url='https://raw.githubusercontent.com/'+REPO+'/main/'+p+'?t='+Date.now();
 let r=await fetch(url,{cache:'no-store'});if(!r.ok&&tk())r=await fetch(url,{headers:{Authorization:'Bearer '+tk()},cache:'no-store'});
 if(!r.ok)throw new Error('GitHub '+r.status+' em '+p);return JSON.parse(await r.text())}
const tentar=async p=>{try{return await arquivo(p)}catch{return null}};
// imagem do relatório executivo (a mesma do Telegram), no branch "imagens"
async function imagemExecutivo(){try{const url='https://raw.githubusercontent.com/'+REPO+'/imagens/executivo.png?t='+Date.now();
 let r=await fetch(url,{cache:'no-store'});if(!r.ok&&tk())r=await fetch(url,{headers:{Authorization:'Bearer '+tk()},cache:'no-store'});
 if(!r.ok)return null;const b=await r.blob();return await new Promise(ok=>{const f=new FileReader();f.onload=()=>ok(f.result);f.onerror=()=>ok(null);f.readAsDataURL(b)})}catch{return null}}
const hoje=()=>new Date(Date.now()-3*3600e3).toISOString().slice(0,10);
const API='https://api.github.com/repos/'+REPO;
const cab=t=>({Authorization:'Bearer '+t,Accept:'application/vnd.github+json'});
// Botão Atualizar: o Worker do Cloudflare aciona o GitHub (ele guarda o token); o celular não precisa de token.
const WORKER='https://sertaneja-tiktok.sertanejachic.workers.dev/atualizar';
async function disparar(){let motivo='worker';
 try{const r=await fetch(WORKER,{method:'POST'});const j=await r.json().catch(()=>({}));
  if(r.ok&&j.ok)return{ok:true,desde:j.desde,via:'worker'};motivo=j.motivo||'worker-'+r.status}catch{motivo='sem-internet'}
 const t=tk();if(t){try{const desde=Date.now();
  const r=await fetch(API+'/actions/workflows/atualizar.yml/dispatches',{method:'POST',headers:{...cab(t),'Content-Type':'application/json'},body:JSON.stringify({ref:'main'})});
  if(r.status===204)return{ok:true,desde,via:'token'}}catch{}}
 return{ok:false,motivo}}
async function statusRun(desde,via){try{
 if(via!=='token'){const r=await fetch(WORKER+'?desde='+desde,{cache:'no-store'});if(!r.ok)return{estado:'erro',motivo:'worker-'+r.status};return await r.json()}
 const r=await fetch(API+'/actions/workflows/atualizar.yml/runs?event=workflow_dispatch&per_page=5',{headers:cab(tk()),cache:'no-store'});
 if(!r.ok)return{estado:'erro',motivo:'http-'+r.status};
 const run=((await r.json()).workflow_runs||[]).find(x=>Date.parse(x.created_at)>=desde-20000);
 if(!run)return{estado:'aguardando'};
 return run.status==='completed'?{estado:'concluido',ok:run.conclusion==='success',conclusao:run.conclusion}:{estado:'andando'}}
 catch{return{estado:'erro',motivo:'sem-internet'}}}
window.api={disparar,statusRun,
 setToken:async t=>{localStorage.setItem('tk',t.trim());return true},hasToken:async()=>!!tk(),
 dados:async()=>{const dias=[];for(let i=0;i<30;i++)dias.push(new Date(Date.now()-3*3600e3-i*864e5).toISOString().slice(0,10));
  const relatorios=(await Promise.all(dias.map(d=>tentar('relatorios/'+d+'.json')))).filter(Boolean).reverse();
  if(!relatorios.length)throw new Error('Nenhum relatório encontrado');
  const [vendas,audiencia,cliques,abandono,threads,h1,h2,thAgenda,thPostados,agendaVideos,t1,i1,y1,t2,i2,y2,aoVivo,marca,executivo,videosHist,facebook,ctr,executivoImg]=await Promise.all(['data/vendas.json','data/audiencia.json','data/cliques.json','data/abandono.json','data/threads.json','data/threads_respondidos.json','data/threads_comentarios_vistos.json','data/threads_agenda.json','data/threads_postados.json','data/agenda_videos.json','data/tiktok_respondidos.json','data/instagram_respondidos.json','data/youtube_respondidos.json','data/tiktok_comentarios_vistos.json','data/instagram_comentarios_vistos.json','data/youtube_comentarios_vistos.json','data/ao_vivo.json','data/atualizado.json','data/executivo.json','data/videos_hist.json','data/facebook.json','data/ctr.json'].map(tentar).concat([imagemExecutivo()]));
  return{relatorios,executivo,executivoImg,videosHist,facebook,ctr,aoVivo,atualizadoEm:marca&&marca.gerado_em,vendas,audiencia,cliques,abandono,threads,thAgenda,thPostados,agendaVideos,
   respondidos:(t1||[]).map(x=>({...x,rede:'TikTok'})).concat((i1||[]).map(x=>({...x,rede:'Instagram'})),(y1||[]).map(x=>({...x,rede:'YouTube'})),(h1||[]).map(x=>({...x,rede:'Threads'}))),
   vistos:(t2||[]).concat(i2||[],y2||[],h2||[]),atualizado:new Date().toISOString()}}};
if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});

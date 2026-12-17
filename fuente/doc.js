/* ---------- pestañas y páginas de datos ---------- */
const TABS=[['3d','Modelo 3D'],['etapas','Etapas'],['computo','Cómputo'],['compras','Compras'],['flujo','Flujo de fondos'],['estructura','Estructura'],['electrica','Eléctrica'],['aberturas','Aberturas'],['planos','Planos'],['normativa','Normativa'],['pendientes','Pendientes']];
const nav=document.getElementById('tabs'),doc=document.getElementById('doc');
TABS.forEach(([k,n])=>{const a=document.createElement('a');a.href='#'+k;a.textContent=n;a.dataset.k=k;nav.appendChild(a);});
let DATOS=null,pDatos=null;
function datos(){if(!pDatos)pDatos=fetch('datos.json').then(r=>{if(!r.ok)throw new Error('datos '+r.status);return r.json();}).then(d=>DATOS=d);return pDatos;}
const fmt$=v=>v==null||v===''?'':'$ '+Math.round(v).toLocaleString('es-AR');
const fmtN=v=>v==null||v===''?'':(typeof v==='number'?v.toLocaleString('es-AR',{maximumFractionDigits:2}):v);
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function tagCls(s){s=String(s||'').toUpperCase();
 if(/FALTANTE|NO CUMPLE|^FALTA/.test(s))return 't-bad';
 if(/SIN VERIFICAR|SUPUESTO|ESTIMADO|A VERIFICAR|A CONFIRMAR|ABIERTO/.test(s))return 't-warn';
 if(/VERIFICADO|DATO DE VICTOR|CON PRECIO|^SÍ|DECIDIDO/.test(s))return 't-ok';
 return 't-mut';}
function celda(td,v,c){const k=c.k;
 if(k==='$'){td.className='n';td.textContent=fmt$(v);}
 else if(k==='n'){td.className='n';td.textContent=fmtN(v);}
 else if(k==='tag'){if(v){const s=el('span','tag '+tagCls(v),v);td.appendChild(s);}}
 else td.textContent=v==null?'':v;
 td.dataset.l=c.n;}
function tabla(b){const wrap=el('div');const cols=b.cols;const ocultar=new Set(b.ocultar||[]);
 const vis=cols.map((c,i)=>i).filter(i=>!ocultar.has(i)&&i!==b.grupo);
 let filtro=b.filtro?(b.filtro.def||null):null,q='';
 if(b.filtro||b.buscar){const f=el('div','filtros');
  if(b.filtro){const vals=[...new Set(b.filas.map(r=>r[b.filtro.col]))];const bs=[];
   const mk=(v,t)=>{const x=el('button',null,t);x.onclick=()=>{filtro=v;bs.forEach(y=>y.classList.toggle('on',y===x));pintar();};bs.push(x);f.appendChild(x);if(v===filtro)x.classList.add('on');};
   if(!b.filtro.sinTodas)mk(null,'Todas');vals.forEach(v=>mk(v,v));}
  if(b.buscar){const s=el('input');s.type='search';s.placeholder='Buscar…';s.setAttribute('aria-label','Buscar en la tabla');s.oninput=()=>{q=s.value.trim().toLowerCase();pintar();};f.appendChild(s);}
  wrap.appendChild(f);}
 const tw=el('div','tw');const t=el('table',b.stack?'stack':'');const th=el('thead'),tb=el('tbody');
 const trh=el('tr');vis.forEach(i=>{const h=el('th',cols[i].k==='$'||cols[i].k==='n'?'n':'',cols[i].n);trh.appendChild(h);});th.appendChild(trh);t.appendChild(th);t.appendChild(tb);tw.appendChild(t);wrap.appendChild(tw);
 const cuenta=el('p','mut chico');wrap.appendChild(cuenta);
 const sumc=cols.map((c,i)=>c.s?i:-1).filter(i=>i>=0);
 function filaSuma(cls,titulo,suma){const tr=el('tr',cls);
  if(!sumc.length){const td=el('td',null,titulo);td.colSpan=vis.length;tr.appendChild(td);return tr;}
  vis.forEach((i,j)=>{const td=el('td');if(j===0)td.textContent=titulo;else if(sumc.includes(i)){td.className='n';td.textContent=cols[i].k==='$'?fmt$(suma[i]):fmtN(Math.round(suma[i]*10)/10);td.dataset.l=cols[i].n;}tr.appendChild(td);});return tr;}
 function pintar(){tb.textContent='';
  const fs=b.filas.filter(r=>(filtro==null||r[b.filtro.col]===filtro)&&(!q||r.some(v=>v!=null&&String(v).toLowerCase().includes(q))));
  const tot={};sumc.forEach(i=>tot[i]=0);const frag=document.createDocumentFragment();
  if(b.grupo!=null){const g=new Map();fs.forEach(r=>{const k=r[b.grupo];if(!g.has(k))g.set(k,[]);g.get(k).push(r);});
   g.forEach((rs,k)=>{const s={};sumc.forEach(i=>s[i]=rs.reduce((a,r)=>a+(+r[i]||0),0));frag.appendChild(filaSuma('grp',k+' ('+rs.length+')',s));
    rs.forEach(r=>{const tr=el('tr');vis.forEach(i=>{const td=el('td');celda(td,r[i],cols[i]);tr.appendChild(td);});frag.appendChild(tr);});
    sumc.forEach(i=>tot[i]+=s[i]);});}
  else fs.forEach(r=>{const tr=el('tr');vis.forEach(i=>{const td=el('td');celda(td,r[i],cols[i]);tr.appendChild(td);});frag.appendChild(tr);sumc.forEach(i=>tot[i]+=(+r[i]||0));});
  if(b.total&&sumc.length&&fs.length)frag.appendChild(filaSuma('tot','Total'+(filtro?' '+filtro:'')+(q?' (filtrado)':''),tot));
  if(b.total&&!sumc.length&&b.filas.length&&b.filas[0].length===cols.length&&cols.some(c=>c.k==='$')){/* tabla con fila de total ya calculada: se suma columna por columna */
   const tr=el('tr','tot');vis.forEach((i,j)=>{const td=el('td');if(j===0)td.textContent='Total';else if(cols[i].k==='$'){td.className='n';td.textContent=fmt$(fs.reduce((a,r)=>a+(+r[i]||0),0));td.dataset.l=cols[i].n;}tr.appendChild(td);});frag.appendChild(tr);}
  tb.appendChild(frag);cuenta.textContent=fs.length===b.filas.length?b.filas.length+' filas':fs.length+' de '+b.filas.length+' filas';}
 pintar();return wrap;}
let GAL=[],gi=0;
const visor=document.getElementById('visor'),vimg=document.getElementById('v-img'),vtit=document.getElementById('v-tit');
function abrirVisor(lista,i){GAL=lista;gi=i;mostrarV();visor.classList.add('si');}
function mostrarV(){const it=GAL[gi];vimg.src=it.src;vimg.alt=it.tit;vtit.textContent=it.tit+' ('+(gi+1)+' de '+GAL.length+')';}
document.getElementById('v-cerrar').onclick=()=>{visor.classList.remove('si','zoom');};
document.getElementById('v-ant').onclick=()=>{gi=(gi-1+GAL.length)%GAL.length;mostrarV();};
document.getElementById('v-sig').onclick=()=>{gi=(gi+1)%GAL.length;mostrarV();};
document.getElementById('v-zoom').onclick=e=>{visor.classList.toggle('zoom');e.target.textContent=visor.classList.contains('zoom')?'Alejar':'Acercar';};
addEventListener('keydown',e=>{if(!visor.classList.contains('si'))return;if(e.key==='Escape')document.getElementById('v-cerrar').click();if(e.key==='ArrowLeft')document.getElementById('v-ant').click();if(e.key==='ArrowRight')document.getElementById('v-sig').click();});
function bloque(b){
 switch(b.t){
  case 'h1':case 'h2':case 'h3':return el(b.t,null,b.x);
  case 'p':return el('p',b.c||null,b.x);
  case 'aviso':return el('div','aviso',b.x);
  case 'kpis':{const d=el('div','kpis');b.items.forEach(k=>{const c=el('div','kpi');c.appendChild(el('div','v',k.v));c.appendChild(el('div','n',k.n));if(k.x)c.appendChild(el('div','x',k.x));d.appendChild(c);});return d;}
  case 'cards':{const d=el('div','cards');b.items.forEach(k=>{const c=el('div','card');c.appendChild(el('h3',null,k.h));if(k.x)c.appendChild(el('p','chico',k.x));if(k.li){const u=el('ul','chico');k.li.forEach(x=>u.appendChild(el('li',null,x)));c.appendChild(u);}d.appendChild(c);});return d;}
  case 'lista':{const u=el('ul','lista');b.items.forEach(x=>u.appendChild(el('li',null,x)));return u;}
  case 'tabla':return tabla(b);
  case 'galeria':{const d=el('div','galeria');b.items.forEach((it,i)=>{const a=el('a');a.href='#';a.onclick=e=>{e.preventDefault();abrirVisor(b.items,i);};const im=el('img');im.loading='lazy';im.src=it.thumb;im.alt=it.tit;a.appendChild(im);a.appendChild(el('span',null,it.tit));d.appendChild(a);});return d;}
  case 'iframe':{const f=el('iframe','memoria');f.src=b.src;f.title=b.tit||'';f.loading='lazy';return f;}
 }return el('div');}
const hecho={};
/* pestañas con precios: vienen cifradas (AES-GCM, clave PBKDF2-SHA256) y se abren con la contraseña */
const b64=x=>Uint8Array.from(atob(x),c=>c.charCodeAt(0));
async function abrir(clave,silencio){const c=DATOS.cifrado;try{
  const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(clave),'PBKDF2',false,['deriveKey']);
  const key=await crypto.subtle.deriveKey({name:'PBKDF2',salt:b64(c.sal),iterations:c.iter,hash:'SHA-256'},base,{name:'AES-GCM',length:256},false,['decrypt']);
  const pl=await crypto.subtle.decrypt({name:'AES-GCM',iv:b64(c.iv)},key,b64(c.datos));
  Object.assign(DATOS.pestanas,JSON.parse(new TextDecoder().decode(pl)));sessionStorage.setItem('c99c',clave);return true;
 }catch(e){if(silencio)sessionStorage.removeItem('c99c');return false;}}
function pedirClave(k){doc.textContent='';const f=el('form','clave');
 f.appendChild(el('h2',null,'Sección con contraseña'));
 f.appendChild(el('p','mut','Los cómputos, compras, etapas, flujo de fondos y eléctrica tienen precios y se ven con contraseña. El modelo 3D y el resto de las pestañas están abiertos.'));
 const i=el('input');i.type='password';i.autocomplete='current-password';i.placeholder='Contraseña';i.setAttribute('aria-label','Contraseña');
 const b=el('button',null,'Ver');b.type='submit';const m=el('p','t-bad');m.setAttribute('role','alert');
 const fila=el('div','fila');fila.appendChild(i);fila.appendChild(b);f.appendChild(fila);f.appendChild(m);
 f.onsubmit=async e=>{e.preventDefault();b.disabled=true;m.textContent='Abriendo…';
  if(await abrir(i.value)){pagina(k);}else{m.textContent='Contraseña incorrecta.';b.disabled=false;i.select();}};
 doc.appendChild(f);setTimeout(()=>i.focus(),50);}
async function pagina(k){doc.textContent='';doc.appendChild(el('p','mut','Cargando…'));
 try{await datos();}catch(e){doc.textContent='';doc.appendChild(el('p',null,location.protocol==='file:'?'El navegador no deja leer los datos abriendo el archivo directo. Abrí la carpeta con un servidor (ver LEEME.md).':'No se pudieron cargar los datos: '+e.message));return;}
 if(DATOS.privadas&&DATOS.privadas.includes(k)&&!DATOS.pestanas[k]){
  const g=sessionStorage.getItem('c99c');if(g&&await abrir(g,true)){}else{pedirClave(k);return;}}
 if(!hecho[k]){const s=el('div');(DATOS.pestanas[k]||[]).forEach(b=>s.appendChild(bloque(b)));
  const pie=el('p','mut chico','Datos tomados el '+DATOS.actualizado+' de: '+DATOS.fuentes.join(' · '));s.appendChild(pie);hecho[k]=s;}
 doc.textContent='';doc.appendChild(hecho[k]);}
/* si el 3D no arrancó (navegador sin WebGL), las pestañas de datos tienen que andar igual */
let HAY3D=true;try{activo;}catch(e){HAY3D=false;}
function ruta(){let k=(location.hash||'#3d').slice(1);if(!TABS.some(t=>t[0]===k))k='3d';
 nav.querySelectorAll('a').forEach(a=>{const on=a.dataset.k===k;a.classList.toggle('on',on);if(on)a.scrollIntoView({block:'nearest',inline:'nearest'});});
 const en3d=k==='3d'&&HAY3D;document.body.classList.toggle('en3d',en3d);if(HAY3D)activo=en3d;
 if(en3d){requestAnimationFrame(()=>{rs();});cargar3d();}
 else if(k==='3d'){doc.textContent='';doc.appendChild(el('p',null,'Este navegador no puede mostrar el modelo 3D (necesita WebGL, que está apagado o no está disponible). Las otras pestañas funcionan igual.'));}
 else{scrollTo(0,0);pagina(k);}}
addEventListener('hashchange',ruta);ruta();

/* La Banca · S22 — usabilidad y localización (es-PE / en-US) */
const D={
'es-PE':{skip:'Saltar al contenido',community:'Comunidad UNAS · S22',menu:'☰ Menú',navLabel:'Navegación principal',navNow:'Ahora',navCreate:'Publicar',navMine:'Mis publicaciones',navChats:'Mis chats',theme:'Cambiar tema',langLabel:'Idioma de la interfaz',
eyebrow:'ENTORNO ESTUDIANTIL EFÍMERO · 24 H',feedSub:'Publicaciones activas de estudiantes · vigencia fija de 24 horas desde su creación.',publishCta:'＋ Publicar un aviso',statVisible:'Avisos visibles',statQuota:'Tu cupo activo',statTerms:'Plazos vigentes',statTermsVal:'24 h aviso · 24 h chat',feedNotice:'Mostrando publicaciones activas de la comunidad (simulación local sin servidor).',activePosts:'Publicaciones activas',filterBy:'Filtrar por tipo',showAll:'Ver todos',all:'Todos',
res:{one:'resultado',other:'resultados'},noPosts:'No hay publicaciones para este filtro.',yours:'Tu publicación',backNow:'← Volver a Ahora',backNowPlain:'Volver a Ahora',
newPost:'NUEVA PUBLICACIÓN',publishTitle:'Publicar un aviso',publishSub:'Comparte algo que necesitas, ofreces o una actividad para la comunidad UNAS.',reqNote:'Los campos con * son obligatorios.',kindLabel:'Tipo de publicación',titleLabel:'Título',titleHint:'De 1 a 80 caracteres.',descLabel:'Descripción',descHint:'De 1 a 500 caracteres. Evita incluir datos personales sensibles.',mediaLabel:'Imagen o video (opcional)',chooseFile:'Elegir archivo',noFile:'Ningún archivo seleccionado',mediaHint:'Adjunto simulado para esta demostración; no se envía a un servidor.',submit:'Publicar aviso',cancel:'Cancelar',
beforeTitle:'Antes de publicar',before1:'Tu aviso estará activo durante 24 horas.',before2:'Puedes mantener hasta 3 publicaciones activas.',before3:'Usa un título claro y una descripción concreta.',
yourActivity:'TU ACTIVIDAD',createPost:'Crear publicación',noMine:'Todavía no tienes publicaciones activas.',conversations:'CONVERSACIONES',chatsCopy:'Los chats se representan como destino del flujo de respuesta. La mensajería real no está conectada en este prototipo.',
registered:'PUBLICACIÓN REGISTRADA',successTitle:'Tu aviso ya está en Ahora',viewPost:'Ver publicación',footerL:'LA BANCA · Prototipo de alta fidelidad · Sesión 22 · FIIS–UNAS',footerR:'Datos de demostración · Sin servidor',
crumb:{feed:'Ahora',detail:'Detalle de publicación',create:'Publicar',mine:'Mis publicaciones',chats:'Mis chats',success:'Confirmación'},home:'Inicio',
types:{Necesito:'Necesito',Ofrezco:'Ofrezco',Actividad:'Actividad'},
newBadge:'1 nuevo',of:(n,m)=>`${n} de ${m}`,
eKind:'Selecciona el tipo de publicación.',eTitle:'El campo «Título» debe tener entre 1 y 80 caracteres.',eDesc:'El campo «Descripción» debe tener entre 1 y 500 caracteres.',reviewFields:'Revisa los campos marcados con error.',quotaFull:'Alcanzaste el cupo de 3 publicaciones activas.',
ok:t=>`Se registró «${t}». Ya aparece en Ahora y en Mis publicaciones.`,
detail:'Detalle',author:'Autor',left:'Tiempo restante',validity:'Vigencia',validityVal:'24 h desde su creación',expires:'Vence',code:'Código',own:'Esta es tu publicación. No puedes responder ni reportar tu propio aviso.',
replyTo:a=>`Responder a ${a}`,replyPh:'Escribe un primer mensaje para iniciar el chat 1 a 1',replySend:'Enviar y abrir chat',report:'Reportar aviso',reportShort:'Reportar',reply:'Responder',closeOwn:'Cerrar publicación',
needMsg:'Escribe un mensaje antes de continuar.',chatStarted:'Chat de demostración iniciado.',reportDemo:'Reporte simulado: no se envía al servidor.',confirmClose:'¿Cerrar esta publicación?',closed:'Publicación cerrada en la demo.',
by:(a,ago,left)=>`Publicado por ${a} · ${ago} · Vence en ${left}`,mediaLabelA:'Área ilustrativa de contenido multimedia',
seed:{'LB-018':['Repaso de derivadas','Nos juntamos en el pabellón B, aula 204, de 4 a 6 pm. Traigan ejercicios 📚.'],'LB-017':['Calculadora científica para examen parcial','Busco préstamo de calculadora para el examen de cálculo. Puedo devolverla al terminar.'],'LB-016':['Apuntes limpios de Cálculo I','Comparto apuntes organizados de límites y derivadas. Tengo versión PDF.'],'LB-015':['Grupo corto de Física II','Buscamos dos personas para resolver ejercicios de electricidad.']}},
'en-US':{skip:'Skip to content',community:'UNAS Community · S22',menu:'☰ Menu',navLabel:'Main navigation',navNow:'Now',navCreate:'Post',navMine:'My posts',navChats:'My chats',theme:'Change theme',langLabel:'Interface language',
eyebrow:'EPHEMERAL STUDENT SPACE · 24 H',feedSub:'Active student posts · fixed 24-hour validity from creation.',publishCta:'＋ Post a notice',statVisible:'Visible notices',statQuota:'Your active quota',statTerms:'Active terms',statTermsVal:'24 h notice · 24 h chat',feedNotice:'Showing active community posts (local simulation, no server).',activePosts:'Active posts',filterBy:'Filter by type',showAll:'Show all',all:'All',
res:{one:'result',other:'results'},noPosts:'There are no posts for this filter.',yours:'Your post',backNow:'← Back to Now',backNowPlain:'Back to Now',
newPost:'NEW POST',publishTitle:'Post a notice',publishSub:'Share something you need, offer, or an activity for the UNAS community.',reqNote:'Fields marked * are required.',kindLabel:'Post type',titleLabel:'Title',titleHint:'1 to 80 characters.',descLabel:'Description',descHint:'1 to 500 characters. Avoid sensitive personal data.',mediaLabel:'Image or video (optional)',chooseFile:'Choose file',noFile:'No file chosen',mediaHint:'Simulated attachment for this demo; nothing is sent to a server.',submit:'Post notice',cancel:'Cancel',
beforeTitle:'Before you post',before1:'Your notice stays active for 24 hours.',before2:'You can keep up to 3 active posts.',before3:'Use a clear title and a specific description.',
yourActivity:'YOUR ACTIVITY',createPost:'Create post',noMine:'You have no active posts yet.',conversations:'CONVERSATIONS',chatsCopy:'Chats are shown as the destination of the reply flow. Real messaging is not connected in this prototype.',
registered:'POST REGISTERED',successTitle:'Your notice is now in Now',viewPost:'View post',footerL:'LA BANCA · High-fidelity prototype · Session 22 · FIIS–UNAS',footerR:'Demo data · No server',
crumb:{feed:'Now',detail:'Post details',create:'Post',mine:'My posts',chats:'My chats',success:'Confirmation'},home:'Home',
types:{Necesito:'I need',Ofrezco:'I offer',Actividad:'Activity'},
newBadge:'1 new',of:(n,m)=>`${n} of ${m}`,
eKind:'Choose the post type.',eTitle:'The “Title” field must be 1 to 80 characters long.',eDesc:'The “Description” field must be 1 to 500 characters long.',reviewFields:'Review the fields marked with an error.',quotaFull:'You reached the limit of 3 active posts.',
ok:t=>`“${t}” was registered. It now appears in Now and in My posts.`,
detail:'Details',author:'Author',left:'Time left',validity:'Validity',validityVal:'24 h from creation',expires:'Expires',code:'Code',own:'This is your post. You cannot reply to or report your own notice.',
replyTo:a=>`Reply to ${a}`,replyPh:'Write a first message to start the 1-to-1 chat',replySend:'Send and open chat',report:'Report notice',reportShort:'Report',reply:'Reply',closeOwn:'Close post',
needMsg:'Write a message before continuing.',chatStarted:'Demo chat started.',reportDemo:'Simulated report: not sent to a server.',confirmClose:'Close this post?',closed:'Post closed in the demo.',
by:(a,ago,left)=>`Posted by ${a} · ${ago} · Expires in ${left}`,mediaLabelA:'Illustrative area for multimedia content',
seed:{'LB-018':['Derivatives review','We meet in building B, room 204, from 4 to 6 pm. Bring exercises 📚.'],'LB-017':['Scientific calculator for midterm','Looking to borrow a calculator for the calculus exam. I can return it right after.'],'LB-016':['Clean Calculus I notes','Sharing organized notes on limits and derivatives. PDF version available.'],'LB-015':['Short Physics II study group','Looking for two people to solve electricity exercises.']}}
};
/* Datos canónicos: no cambian con el idioma */
const NOW=new Date('2026-11-30T15:00:00Z'),TZ='America/Lima',MAX=3;
const seed=[
{id:'LB-018',type:'Actividad',author:'@caro_demo',left:1439,own:false},
{id:'LB-017',type:'Necesito',author:'@beto_demo',left:1100,own:false},
{id:'LB-016',type:'Ofrezco',author:'@ana_demo',left:725,own:true},
{id:'LB-015',type:'Actividad',author:'@dani_demo',left:40,own:false}];
let posts=[...seed],selected='LB-018',filter='all',loc='es-PE',unread=1,seq=0,lastNew='';
const $=id=>document.getElementById(id),d=()=>D[loc];
const title=p=>p.title||d().seed[p.id][0],desc=p=>p.desc||d().seed[p.id][1];
/* Formatos con Intl */
function dur(min){const u=(n,unit)=>new Intl.NumberFormat(loc,{style:'unit',unit,unitDisplay:'short'}).format(n);const h=Math.floor(min/60),m=min%60;return h?(m?u(h,'hour')+' '+u(m,'minute'):u(h,'hour')):u(m,'minute')}
function ago(p){const e=1440-p.left,r=new Intl.RelativeTimeFormat(loc,{numeric:'auto'});return e<60?r.format(-e,'minute'):r.format(-Math.round(e/60),'hour')}
function expiry(p){return new Intl.DateTimeFormat(loc,{dateStyle:'medium',timeStyle:'short',timeZone:TZ}).format(new Date(NOW.getTime()+p.left*60000))}
function plural(n){return new Intl.PluralRules(loc).select(n)==='one'?d().res.one:d().res.other}
let toastKey='',toastTimer=0;
function toast(m,k=''){const t=$('toast');toastKey=k;t.textContent=k?d()[k]:m;t.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>{t.classList.remove('show');toastKey=''},2600)}
const ownCount=()=>posts.filter(p=>p.own).length;
let screen='feed';
function go(s){screen=s;document.querySelectorAll('.screen').forEach(x=>x.hidden=true);$('screen-'+s).hidden=false;if(s==='chats')unread=0;$('mainNav').classList.remove('open');$('menuBtn').setAttribute('aria-expanded','false');window.scrollTo(0,0);render()}
function badge(t){return `<span class="chip ${t}">${d().types[t]}</span>`}
function render(){const L=d();document.documentElement.lang=loc;document.title='La Banca · '+L.crumb[screen];
 document.querySelectorAll('[data-i18n]').forEach(e=>{const v=L[e.dataset.i18n];if(typeof v==='string')e.textContent=v});
 document.querySelectorAll('[data-i18n-aria]').forEach(e=>e.setAttribute('aria-label',L[e.dataset.i18nAria]));
 document.querySelectorAll('[data-type-label]').forEach(e=>e.textContent={Necesito:'🟡 ',Ofrezco:'🟢 ',Actividad:'🔵 '}[e.dataset.typeLabel]+L.types[e.dataset.typeLabel]);
 $('crumb').textContent=L.home+' / '+L.crumb[screen];
 document.querySelectorAll('[data-nav]').forEach(a=>{const on=a.dataset.nav===screen;a.classList.toggle('active',on);on?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current')});
 $('mediaName').textContent=$('media').files[0]?.name||L.noFile;
 $('chatBadge').textContent=unread?L.newBadge:'';$('chatBadge').hidden=!unread;
 const f=$('filter');f.innerHTML='<option value="all">'+L.all+'</option>'+['Actividad','Necesito','Ofrezco'].map(t=>`<option value="${t}">${L.types[t]}</option>`).join('');f.value=filter;
 const q=L.of(ownCount(),MAX);$('quotaStat').textContent=q;$('quotaSide').textContent=q;$('visibleCount').textContent=posts.length;
 const vis=posts.filter(p=>filter==='all'||p.type===filter);$('resultCount').textContent=vis.length+' '+plural(vis.length);
 $('postList').innerHTML=vis.map(p=>`<button class="post ${p.type.toLowerCase()} ${p.id===selected?'selected':''}" data-id="${p.id}" aria-pressed="${p.id===selected}">${badge(p.type)} ${p.own?`<span class="chip">${L.yours}</span>`:''}<h3></h3><small>${p.author} · ${dur(p.left)}</small></button>`).join('')||`<p>${L.noPosts}</p>`;
 [...$('postList').querySelectorAll('.post')].forEach((b,i)=>{b.querySelector('h3').textContent=title(vis[i]);b.onclick=()=>{selected=b.dataset.id;render();}});
 renderAside();
 if(screen==='detail')renderDetail();
 const mine=posts.filter(p=>p.own);$('mineList').innerHTML=mine.length?mine.map(p=>`<button class="post ${p.type.toLowerCase()}" data-mine="${p.id}">${badge(p.type)}<h3></h3><small>${L.expires}: ${expiry(p)}</small></button>`).join(''):`<p>${L.noMine}</p>`;
 [...$('mineList').querySelectorAll('.post')].forEach((b,i)=>{b.querySelector('h3').textContent=title(mine[i]);b.onclick=()=>{selected=b.dataset.mine;go('detail')}});
 if(screen==='success')$('successCopy').textContent=L.ok(lastNew);
 ['kind','title','desc'].forEach(k=>{const e=$(k+'Error');if(e.dataset.k)e.textContent=L[e.dataset.k]});
 if(toastKey&&$('toast').classList.contains('show'))$('toast').textContent=L[toastKey];
}
function meta(p){const L=d();return `<div class="meta"><div><span>${L.author}</span><b>${p.author}</b></div><div><span>${L.left}</span><b>${dur(p.left)}</b></div><div><span>${L.expires}</span><b>${expiry(p)}</b></div><div><span>${L.validity}</span><b>${L.validityVal}</b></div></div>`}
function renderAside(){const L=d(),p=posts.find(x=>x.id===selected)||posts[0];if(!p){$('detailContent').textContent='';return}
 $('detailContent').innerHTML=`${badge(p.type)}<h2></h2>${meta(p)}<p class="pd"></p>${p.own?`<p class="notice">${L.own}</p>`:`<div class="replybox"><label for="quickReply">${L.replyTo(p.author)}</label><textarea id="quickReply" maxlength="500" placeholder="${L.replyPh}"></textarea><div class="actions"><button class="primary" id="replyBtn">${L.replySend}</button><button class="danger" id="reportBtn">${L.report}</button></div></div>`}`;
 $('detailContent').querySelector('h2').textContent=L.detail+' · '+title(p);$('detailContent').querySelector('.pd').textContent=desc(p);
 if($('replyBtn'))$('replyBtn').onclick=()=>{if(!$('quickReply').value.trim()){toast(L.needMsg);$('quickReply').focus();return}go('chats');toast(L.chatStarted)};
 if($('reportBtn'))$('reportBtn').onclick=()=>toast(L.reportDemo)}
function renderDetail(){const L=d(),p=posts.find(x=>x.id===selected)||posts[0];if(!p){go('feed');return}
 $('fullDetail').innerHTML=`<button class="back" data-go="feed">${L.backNow}</button><div>${badge(p.type)}</div><h1></h1><p class="sub">${L.by(p.author,ago(p),dur(p.left))}</p><div class="hero-media" role="img" aria-label="${L.mediaLabelA}">✦</div><p class="description"></p><div class="meta"><div><span>${L.code}</span><b>${p.id}</b></div><div><span>${L.author}</span><b>${p.author}</b></div><div><span>${L.expires}</span><b>${expiry(p)}</b></div><div><span>${L.validity}</span><b>${L.validityVal}</b></div></div><div class="actions">${p.own?`<button class="danger" id="closeOwn">${L.closeOwn}</button>`:`<button class="primary" id="detailReply">${L.reply}</button><button class="danger" id="detailReport">${L.reportShort}</button>`}</div>`;
 $('fullDetail').querySelector('h1').textContent=title(p);$('fullDetail').querySelector('.description').textContent=desc(p);
 $('fullDetail').querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>go(b.dataset.go));
 if($('detailReply'))$('detailReply').onclick=()=>go('chats');if($('detailReport'))$('detailReport').onclick=()=>toast(L.reportDemo);
 if($('closeOwn'))$('closeOwn').onclick=()=>{if(confirm(L.confirmClose)){posts=posts.filter(x=>x.id!==p.id);selected=posts[0]?.id||'';go('feed');toast(L.closed)}}}
function setErr(id,field,key,bad){const e=$(id);e.dataset.k=bad?key:'';e.textContent=bad?d()[key]:'';if(field){bad?field.setAttribute('aria-invalid','true'):field.removeAttribute('aria-invalid')}}
$('publishForm').addEventListener('submit',e=>{e.preventDefault();const L=d();const radios=[...document.querySelectorAll('input[name=kind]')];const kind=document.querySelector('input[name=kind]:checked')?.value||'',t=$('title').value.trim(),ds=$('description').value.trim();
 const bad={kind:!kind,title:t.length<1||t.length>80,desc:ds.length<1||ds.length>500};
 setErr('kindError',null,'eKind',bad.kind);radios.forEach(r=>bad.kind?r.setAttribute('aria-invalid','true'):r.removeAttribute('aria-invalid'));
 setErr('titleError',$('title'),'eTitle',bad.title);setErr('descError',$('description'),'eDesc',bad.desc);
 if(bad.kind||bad.title||bad.desc){toast(L.reviewFields,'reviewFields');(bad.kind?radios[0]:bad.title?$('title'):$('description')).focus();return}
 if(ownCount()>=MAX){toast(L.quotaFull,'quotaFull');return}
 const id='LB-'+(19+(seq++)).toString().padStart(3,'0');posts.unshift({id,type:kind,author:'@ana_demo',left:1440,own:true,title:t,desc:ds});selected=id;lastNew=t;
 e.target.reset();$('titleCount').textContent='0/80';$('descCount').textContent='0/500';go('success')});
$('viewNew').onclick=()=>go('detail');
$('filter').addEventListener('change',e=>{filter=e.target.value;render()});$('reset').onclick=()=>{filter='all';render()};
$('lang').addEventListener('change',e=>{loc=e.target.value;render()});
$('media').addEventListener('change',render);
$('title').addEventListener('input',e=>$('titleCount').textContent=e.target.value.length+'/80');$('description').addEventListener('input',e=>$('descCount').textContent=e.target.value.length+'/500');
$('menuBtn').onclick=()=>{const o=$('mainNav').classList.toggle('open');$('menuBtn').setAttribute('aria-expanded',String(o))};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('mainNav').classList.contains('open')){$('mainNav').classList.remove('open');$('menuBtn').setAttribute('aria-expanded','false');$('menuBtn').focus()}});
$('themeBtn').onclick=()=>{const on=document.body.classList.toggle('dark');$('themeBtn').setAttribute('aria-pressed',String(on))};
document.querySelectorAll('[data-nav]').forEach(a=>a.onclick=e=>{e.preventDefault();go(a.dataset.nav)});
document.querySelector('[data-nav-brand]').onclick=e=>{e.preventDefault();go('feed')};
document.querySelectorAll('[data-go]').forEach(b=>b.addEventListener('click',()=>go(b.dataset.go)));
go('feed');

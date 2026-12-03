const DIV={"2021": 13379900, "2022": 17474843, "2023": 23166065, "2024": 32363868, "2025": 47260070}, VIZ=[["Educação", 2001, 1735], ["Saúde", 1766, 1870], ["Dívida", 662, 270], ["Urbanismo", 661, 761], ["Previdência Social", 586, 534], ["Administração", 430, 674], ["Saneamento", 302, 307], ["Assistência Social", 244, 189], ["Segurança Pública", 123, 55], ["Desporto e Lazer", 120, 139], ["Legislativa", 88, 96], ["Cultura", 56, 54], ["Judiciária", 48, 0], ["Agricultura", 41, 53], ["Comércio e Serviços", 31, 25]], MES=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'], ANOS=['2024','2025','2026'];
let ANO=ANOS.includes(String(new Date().getFullYear()))?String(new Date().getFullYear()):ANOS[ANOS.length-1], I=null; const IX={}, cache={}; const app=document.getElementById('app');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Link vindo de dados só vira href se começar com https:// (bloqueia javascript:, data: etc.).
const urlOk=u=>typeof u==='string'&&/^https:\/\//i.test(u.trim());
const miC=v=>`<span class="rs">R$ </span>${(v/1e6).toLocaleString('pt-BR',{minimumFractionDigits:1,maximumFractionDigits:1})}<span class="rs"> mi</span>`;
const mi=v=>'R$ '+(v/1e6).toLocaleString('pt-BR',{minimumFractionDigits:1,maximumFractionDigits:1})+' mi';
const fm=v=>v>=1e6?mi(v):v>=1e3?'R$ '+Math.round(v/1e3).toLocaleString('pt-BR')+' mil':'R$ '+v.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const rs=v=>'R$ '+v.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const sem=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const byName=(arr,re)=>arr.find(x=>re.test(x[1]));
/* fonte, data da coleta e "dados até" (lidos dos JSON publicados; nunca uma data estimada) */
const URL_EMP='https://indaial.atende.net/transparencia/item/empenho-emitido', URL_PORTAL='https://indaial.atende.net/transparencia/', URL_SIC='https://siconfi.tesouro.gov.br/', URL_PNCP='https://pncp.gov.br/app/editais';
const SEMDATA='data de coleta não registrada (anterior a 02/12/2026)';
const lk=(u,t)=>urlOk(u)?`<a href="${esc(u.trim())}" target="_blank" rel="noopener">${t}</a>`:t;
const dtI=s=>/^\d{4}-\d{2}-\d{2}/.test(s||'')?s.slice(0,10).split('-').reverse().join('/'):s;
// Empenhos e PNCP são regerados todo dia: sem o campo, não dá para afirmar que a coleta foi antes de 02/12/2026.
const SEMDATA_ARQ='data de coleta ainda não registrada neste arquivo';
const src=(u,rot,c,sem=SEMDATA)=>`<span class="src">${lk(u,rot)} · ${c?'coletado em '+esc(dtI(c)):sem}</span>`;
const ate=t=>`<span class="ate">dados até ${esc(t)}</span>`;
// Um só botão "fonte" por bloco: abre a fonte e a data da coleta (docs/rastro.js). Linha discreta: "dados até" + "fonte".
const fx=(...ls)=>{const u=[...new Set(ls.filter(Boolean))]; return u.length?`<span class="fx"><button type="button" class="fx-b" aria-expanded="false">fonte</button><span class="fx-p" role="group" aria-label="Fonte e data da coleta" hidden>${u.join('')}</span></span>`:''};
const meta=(t,...ls)=>{const a=t?ate(t):'', f=fx(...ls); return a||f?`<span class="meta">${a}${f}</span>`:''};
const SRC={emp:()=>src(URL_EMP,'Portal da Transparência (Empenho Emitido)',I.coletado_em,SEMDATA_ARQ), sl:()=>src(URL_PNCP,'PNCP',I.sl&&I.sl.coletado_em,SEMDATA_ARQ)};
const ATE={emp:()=>I.ate?`${I.ate}/${ANO} (empenhos de ${ANO})`:`${ANO} (empenhos)`, sl:()=>I.sl&&I.sl.ate?`${MES[+I.sl.ate.slice(5,7)-1]}/${I.sl.ate.slice(0,4)} (PNCP)`:`${ANO} (PNCP; mês final não registrado)`};
const AUTO_EVT='O site junta num evento os empenhos cujo texto cita o nome dele (ex.: FIMI, Natal em Indaial). Pode faltar ou sobrar algum pagamento.';
const AUTO_CAT='O site agrupa as categorias de despesa do portal em tipos de gasto (Saúde, Dívida etc.) por palavras-chave. Pode haver erro de agrupamento.';
const seloAuto=t=>`<button type="button" class="selo auto" data-tip="${esc('Classificação automática: '+t)}" aria-label="${esc('Classificação automática: '+t)}">A</button>`;
const parcial=()=>ANO=='2026'?` (até ${esc(I.ate)})`:'';
async function idx(a){if(!IX[a]){const[i,s]=await Promise.all([fetch('dd/'+a+'/index.json').then(r=>r.json()),fetch('dd/'+a+'/sl.json').then(r=>r.ok?r.json():null).catch(()=>null)]);if(s)i.sl=s;IX[a]=i}return IX[a]}
function delta(nome,v){const p=IX[String(+ANO-1)];if(!p||ANO=='2026')return '';const g=p.g.find(x=>x[1]==nome);if(!g||!g[2])return '';const d=100*(v/g[2]-1);if(Math.abs(d)<1)return '';return `<span class="dl ${d>0?'up':'dn'}">${d>0?'+':''}${d.toFixed(0)}% vs ${+ANO-1}</span>`}
function bars(list,mx,dl){return list.map(([id,n,v])=>`<a class="lk" href="#${esc(id)}"><div class="gr ${n=='Demais despesas'?'mut':''}"><span class="gl">${esc(n)}${dl?delta(n,v):''}</span><div class="gb"><div style="width:${Math.max(.6,100*v/mx).toFixed(1)}%"></div></div><b>${fm(v)} ›</b></div></a>`).join('')}

let PES=null;
const PER={Q3:'jan a dez',S2:'jan a dez',Q2:'12 meses até agosto',Q1:'12 meses até abril',S1:'12 meses até junho'};
async function pessoal(){
  if(!PES){try{PES=await (await fetch('pessoal.json')).json()}catch(e){PES={linhas:[]}}}
  const L=PES.linhas||[], me=L.filter(x=>x.cidade=='Indaial').sort((a,b)=>a.ano-b.ano);
  if(!me.length) return '';
  const u=me[me.length-1], ini=me[0], ult=Math.max(...L.map(x=>x.ano));
  const viz=Object.values(L.reduce((m,x)=>{if(!m[x.cidade]||m[x.cidade].ano<x.ano)m[x.cidade]=x;return m},{})).sort((a,b)=>b.pct-a.pct);
  const pc=x=>x.pct.toFixed(1).replace('.',','), hab=x=>'R$ '+Math.round(x.dtp/x.pop).toLocaleString('pt-BR');
  const comp=me.filter(x=>x.p=='Q3'||x.p=='S2'), mx=Math.max(...me.map(x=>x.dtp)), esc60=v=>Math.max(0,100*(v-30)/30).toFixed(1);
  const cresc=comp.length>1?Math.round(100*(comp[comp.length-1].dtp/comp[0].dtp-1)):0, crr=comp.length>1?Math.round(100*(comp[comp.length-1].rcl/comp[0].rcl-1)):0;
  return `<section class="card"><h2>Folha de pagamento</h2><p class="sub">Quanto a Prefeitura gasta com servidores (salários, encargos e aposentadorias que entram na conta da Lei de Responsabilidade Fiscal), comparado com a receita. Valores em milhões de reais. Dados do Relatório de Gestão Fiscal enviado ao Tesouro Nacional.</p>
  <div class="kpis"><div class="kpi hot"><span class="lab">Gasto com pessoal (${esc(PER[u.p]||u.p)} de ${esc(u.ano)})</span><span class="n">${mi(u.dtp)}</span><span class="exp">${hab(u)} por habitante</span></div>
  <div class="kpi"><span class="lab">Parte da receita que vai para a folha</span><span class="n">${pc(u)}%</span><span class="exp">O limite da lei é 54%. Acima de 48,6% o Tribunal de Contas emite alerta.</span></div>
  ${comp.length>1?`<div class="kpi"><span class="lab">Crescimento ${esc(comp[0].ano)}–${esc(comp[comp.length-1].ano)}</span><span class="n">+${cresc}%</span><span class="exp">A receita cresceu ${crr}% no mesmo período.</span></div>`:''}</div>
  <div class="gauge"><div class="f" style="width:${esc60(u.pct)}%"></div><div class="v" style="left:${esc60(u.pct)}%">${pc(u)}%</div>
  <div class="m" style="left:${esc60(48.6)}%"><span>alerta<i> 48,6%</i></span></div><div class="m bx" style="left:${esc60(51.3)}%"><span>prudencial</span></div><div class="m lim" style="left:${esc60(54)}%"><span>limite<i> 54%</i></span></div><div class="ea">30%</div><div class="eb">60%</div></div>
  <div class="chart">${me.map(x=>`<div class="col"><div class="cv">${miC(x.dtp)}</div><div class="cb${x.p=='Q3'||x.p=='S2'?'':' gr'}" style="height:${(100*x.dtp/mx).toFixed(0)}%"></div><div class="cy">${esc(x.ano)}</div><div class="cy" style="margin-top:0">${pc(x)}%</div></div>`).join('')}</div>
  <h3 style="margin-top:26px">Indaial e os vizinhos</h3>
  <table><thead><tr><th>Cidade</th><th class="num">% da receita</th><th class="num">Por habitante</th></tr></thead><tbody>${viz.map(x=>`<tr class="${x.cidade=='Indaial'?'eu':''}"><td>${esc(x.cidade)}${x.ano<ult||x.p!=u.p?`<span class="em">${esc(PER[x.p]||x.p)} de ${esc(x.ano)}</span>`:''}</td><td class="num">${pc(x)}%</td><td class="num">${hab(x)}</td></tr>`).join('')}</tbody></table>
  <p class="nota">Barra cinza: ano ainda em andamento (últimos 12 meses). Despesa total com pessoal do Poder Executivo pela regra do art. 18 da LRF. Por habitante: estimativa de população usada pelo Tesouro.</p>${meta(`${PER[u.p]||u.p} de ${u.ano} (RGF)`,src(URL_SIC,'SICONFI/Tesouro Nacional (RGF, Anexo 1)',PES.atualizado))}</section>`;
}

let VIN=null;
const MESES=['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'];
const CORV={'COMISSIONADO':'var(--accent)','EFETIVO EM COMISSAO':'#ff9aa2','ESTATUTARIO':'#5f6b7a','ESPEC ADM':'#e8a94d','CELETISTA':'#5fc48f','ESTAGIARIOS':'#8e7cc3'};
async function vinculos(){
  if(!VIN){try{VIN=await (await fetch('vinculos.json')).json()}catch(e){VIN={meses:{}}}}
  const ks=Object.keys(VIN.meses||{}).sort(); if(!ks.length) return '';
  const k=ks[ks.length-1], d=VIN.meses[k], c=d.comissao, mesTxt=MESES[+k.slice(5)-1]+' de '+k.slice(0,4);
  const nf=n=>n.toLocaleString('pt-BR'), rs=v=>'R$ '+Math.round(v).toLocaleString('pt-BR');
  const tc=c.sem_concurso+c.concursados, est=d.vinculos.find(v=>v.regime=='ESTATUTARIO')||{};
  const ae=(c.outros_cargos||[]).find(x=>/ASSISTENTE EDUC/i.test(x[0]));
  const mxs=Math.max(...c.por_secretaria.map(x=>x[1]));
  const tm=d.temporarios, tEd=(tm.por_secretaria.find(x=>/Educa/.test(x[0]))||[0,0])[1];
  return `<section class="card"><h2>Quem trabalha na Prefeitura</h2><p class="sub">Servidores ativos em ${esc(mesTxt)}, por tipo de vínculo, e quanto cada grupo recebeu no mês. Só totais: o site não mostra nomes nem salários individuais.</p>
  <div class="kpis"><div class="kpi"><span class="lab">Servidores</span><span class="n">${nf(d.total)}</span><span class="exp">Folha bruta do mês: ${mi(d.folha)}</span></div>
  <div class="kpi hot"><span class="lab">Cargos em comissão sem concurso</span><span class="n">${c.sem_concurso} de ${tc}</span><span class="exp">${Math.round(100*c.sem_concurso/tc)}% dos cargos em comissão estão com pessoas de fora do quadro. Só ${c.concursados} são concursados.</span></div>
  <div class="kpi"><span class="lab">Temporários</span><span class="n">${nf(tm.n)}</span><span class="exp">${Math.round(100*tm.n/d.total)}% dos servidores. ${nf(tEd)} deles estão na Educação.</span></div></div>
  <div class="stk">${d.vinculos.filter(v=>v.n).map(v=>`<div title="${esc(v.rotulo)}: ${v.n}" style="width:${(100*v.n/d.total).toFixed(2)}%;background:${CORV[v.regime]||'#3a3e47'}"></div>`).join('')}</div>
  <div class="lg">${d.vinculos.filter(v=>v.n).map(v=>`<span><i style="background:${CORV[v.regime]||'#3a3e47'}"></i>${esc(v.rotulo)}</span>`).join('')}</div>
  <table><thead><tr><th>Vínculo</th><th class="num">Pessoas</th><th class="num hm">Folha do mês</th><th class="num">Média por pessoa</th></tr></thead><tbody>${d.vinculos.filter(v=>v.n).map(v=>`<tr class="${v.regime=='COMISSIONADO'?'eu':''}"><td>${esc(v.rotulo)}</td><td class="num">${nf(v.n)}</td><td class="num hm">${fm(v.folha)}</td><td class="num">${v.media?rs(v.media):'–'}</td></tr>`).join('')}</tbody></table>
  <div class="duo" style="margin-top:26px"><div><h3>Onde estão os ${c.sem_concurso} comissionados sem concurso</h3>
  ${c.por_secretaria.slice(0,7).map(([s,n])=>`<div class="gr"><span class="gl">${esc(s)}</span><div class="gb"><div style="width:${(100*n/mxs).toFixed(0)}%"></div></div><b class="gv">${n}</b></div>`).join('')}
  ${ae?`<p class="nota">${ae[1]} deles ocupam o cargo de <b>Assistente Educacional</b> nas escolas. A Constituição Federal, no ${lk('https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm','art. 37, V')}, diz que os cargos em comissão "destinam-se apenas às atribuições de direção, chefia e assessoramento". O site mostra o número; não avalia as atribuições de cada cargo.</p>`:''}</div>
  <div><h3>Quanto ganha um cargo de chefia</h3>${d.tabela_cc&&d.tabela_cc.length?`<table><thead><tr><th>Nível</th><th class="num">Remuneração padrão</th></tr></thead><tbody>${d.tabela_cc.map(([n,v])=>`<tr><td>${esc(n)}${n=='CC-1'?' (secretário)':''}</td><td class="num">${rs(v)}</td></tr>`).join('')}</tbody></table>`:''}
  <p class="nota">Em média, os comissionados em chefia (CC) receberam ${rs(c.media_cc)} no mês. Os concursados, ${rs(est.media||0)}. Ou seja, a questão é quantos são e onde estão, não supersalários.</p></div></div>
  ${d.mesmo_cargo&&d.mesmo_cargo.length?`<h3 style="margin-top:26px">Temporário ganha menos?</h3><p class="sub" style="margin-bottom:8px">Não no mesmo cargo. A média geral dos temporários é menor porque os concursados têm tempo de casa e plano de carreira.</p>
  <table><thead><tr><th>Cargo</th><th class="num">Concursado</th><th class="num">Temporário</th></tr></thead><tbody>${d.mesmo_cargo.map(m=>`<tr><td>${esc(m.cargo)}</td><td class="num">${rs(m.concursado)}</td><td class="num">${rs(m.temporario)}</td></tr>`).join('')}</tbody></table>`:''}
  <p class="nota">Fonte: Portal da Transparência de Indaial (Relação de Funcionários e Relação Funcionário x Salário de ${esc(mesTxt)}). Médias: salário bruto de quem trabalhou o mês inteiro, sem férias, afastamento, admissão ou rescisão no mês.</p>${meta(mesTxt+' (servidores)',src(URL_PORTAL,'Portal da Transparência de Indaial',VIN.atualizado))}</section>`;
}

const PAL=['#ff4d5a','#e8a94d','#5fc48f','#4da3ff','#b388ff','#ff8a65','#4dd0e1','#f06292','#aed581','#ffd54f'];
function donut(items,total){
  let a=-Math.PI/2;const R=120,r=72,cx=150,cy=150;
  const arc=(a0,a1)=>{const L=a1-a0>Math.PI?1:0,p=(rr,an)=>[cx+rr*Math.cos(an),cy+rr*Math.sin(an)];const [x0,y0]=p(R,a0),[x1,y1]=p(R,a1),[x2,y2]=p(r,a1),[x3,y3]=p(r,a0);return `M${x0},${y0}A${R},${R} 0 ${L} 1 ${x1},${y1}L${x2},${y2}A${r},${r} 0 ${L} 0 ${x3},${y3}Z`};
  const segs=items.map((it,i)=>{const s=Math.max(it.v/total*2*Math.PI,0.004),a0=a;a+=s;return `<a href="#${esc(it.id)}"><path d="${arc(a0,a-0.004)}" fill="${it.c}"><title>${esc(it.n)}: ${fm(it.v)}</title></path></a>`}).join('');
  return `<svg viewBox="0 0 300 300" role="img" aria-label="Gráfico de pizza">${segs}<text x="150" y="142" text-anchor="middle" fill="var(--muted)" font-size="13" font-family="var(--body)">Total pago</text><text x="150" y="168" text-anchor="middle" fill="var(--ink)" font-size="22" font-weight="800" font-family="var(--display)">${mi(total)}</text></svg>`;
}
function pizzaGastos(){
  const top=I.g.filter(g=>g[1]!='Demais despesas').slice(0,9), resto=I.tot-top.reduce((s,g)=>s+g[2],0);
  const it=top.map((g,i)=>({id:g[0],n:g[1],v:g[2],c:PAL[i]})); if(resto>0) it.push({id:'todas',n:'Todo o resto',v:resto,c:'#4a4e57'});
  return `<div class="dn">${donut(it,I.tot)}<div class="lgd">${it.map(x=>`<a href="#${esc(x.id)}"><i style="background:${x.c}"></i><span>${esc(x.n)} ${x.id!='todas'?delta(x.n,x.v):''}</span><b>${fm(x.v)} ›</b></a>`).join('')}</div></div>`;
}
function todas(){
  app.innerHTML=`<a class="back" href="#voltar">‹ Voltar</a><p><span class="tag">${ANO}${parcial()}</span></p><h1>Tudo o que a Prefeitura pagou em ${ANO}${parcial()}</h1>
  <section class="card"><h2>Por tipo de gasto${seloAuto(AUTO_CAT)}</h2><p class="sub">Clique para ver o que compõe cada um.</p>${bars(I.g,I.g[0][2],true)}${meta(ATE.emp(),SRC.emp())}</section>
  <section class="card"><h2>Item por item</h2><p class="sub">As ${I.c.length} categorias de despesa. Busque por palavra: combustível, software, publicidade, diárias, flores...</p>
  <input id="busca" type="search" placeholder="Buscar categoria (ex.: expediente)"><table><thead><tr><th>Categoria</th><th class="num">Empenhos</th><th class="num">Total</th></tr></thead><tbody id="cat"></tbody></table></section>`;
  const q=document.getElementById('busca'),tb=document.getElementById('cat');
  const draw=()=>{const t=sem(q.value.trim());tb.innerHTML=I.c.filter(c=>!t||sem(c[1]).includes(t)).slice(0,t?400:60).map(c=>`<tr class="cl" data-go="${esc(c[0])}"><td>${esc(c[1])}${c[4]?'<span class="em">Maior: '+esc(c[4])+'</span>':''}</td><td class="num">${c[3]}</td><td class="num">${fm(c[2])} ›</td></tr>`).join('')||'<tr><td colspan=3>Nada encontrado.</td></tr>'};
  q.addEventListener('input',draw);draw();
}
function semlic(tipo){
  const T={'sl-emerg':['Contratações emergenciais','Sem licitação por emergência (art. 75, VIII da Lei 14.133).',x=>x.emerg,I.sl.emerg],'sl-disp':['Dispensas de licitação','Contratações em que a lei permite dispensar a disputa entre empresas.',x=>x.mod=='Dispensa',I.sl.disp],'sl-inex':['Inexigibilidades','Usada quando só existe um fornecedor possível, como o hospital da cidade ou um show de um artista específico.',x=>x.mod=='Inexigibilidade',I.sl.inex]}[tipo];
  const L=I.sl.lista.filter(T[2]);
  app.innerHTML=`<a class="back" href="#voltar">‹ Voltar</a><p><span class="tag">Sem licitação · ${ANO}${parcial()}</span></p><h1>${T[0]}</h1><p class="lead">${T[1]} Dados do Portal Nacional de Contratações Públicas (PNCP).</p>
  <div class="kpis"><div class="kpi hot"><span class="lab">Total</span><span class="n">${fm(T[3][1])}</span><span class="exp">${T[3][0]} contratações em ${ANO}</span></div></div>${meta(ATE.sl(),SRC.sl())}
  <section class="card"><h2>${L.length<T[3][0]?`As ${L.length} maiores`:'Todas'}</h2><table><thead><tr><th>Mês</th><th>O quê</th><th class="num">Valor</th></tr></thead><tbody>${L.map(x=>`<tr><td class="num">${esc(x.mes)}</td><td>${x.emerg?'<span class="tag">emergencial</span> ':''}${esc(x.obj)}<span class="em">${esc(x.mod)} · ${esc(x.amp)} · ${esc(x.org)} · ${lk(x.link,'ver no PNCP')}</span></td><td class="num">${fm(x.v)}</td></tr>`).join('')||'<tr><td colspan=3>Nenhuma no ano.</td></tr>'}</tbody></table></section>`;
}
let VZ=null,VZA=null,VZM='t',VZF='';
async function vzLoad(){if(!VZ){try{VZ=await (await fetch('../vizinhos.json')).json()}catch(e){VZ={anos:{}}}}return VZ}
const vzAnos=()=>Object.keys(VZ.anos||{}).sort();
const vzCompleto=()=>{const a=vzAnos().filter(a=>Object.values(VZ.anos[a]).every(c=>c.p==6));return a[a.length-1]||vzAnos().slice(-1)[0]};
const vzPer=(a)=>{const ps=Object.values(VZ.anos[a]).map(c=>c.p);const p=Math.min(...ps);return p==6?'':` (até ${MES[2*p-1]})`};
const vzFonte=()=>{const a=vzAnos().slice(-1)[0]; const p=a?Math.min(...Object.values(VZ.anos[a]).map(c=>c.p)):0; return meta(a?`${MES[2*p-1]}/${a} (SICONFI, ${p}º bimestre)`:'',src(URL_SIC,'SICONFI/Tesouro Nacional (RREO, Anexo 2)',VZ.atualizado))};
function vzValor(c,f){return f?((c.f.find(x=>x[0]==f)||[0,0])[1]):c.tot}
function vzBarras(a,f,m){
  const cs=Object.entries(VZ.anos[a]).map(([n,c])=>[n,m=='h'?vzValor(c,f)/c.pop:vzValor(c,f)]).sort((x,y)=>y[1]-x[1]), mx=Math.max(...cs.map(x=>x[1]),1);
  const nomes=Object.keys(VZ.anos[a]), pm=Math.min(...Object.values(VZ.anos[a]).map(c=>c.p));
  return `<div class="hb">${cs.map(([n,v])=>`<a href="#vz-${nomes.indexOf(n)}" class="${n=='Indaial'?'eu':''}"><span>${esc(n)}${VZ.anos[a][n].p!=pm?`<span class="em">até ${MES[2*VZ.anos[a][n].p-1]}</span>`:''}</span><span class="t"><i style="width:${(100*v/mx).toFixed(1)}%"></i></span><b>${m=='h'?'R$ '+Math.round(v).toLocaleString('pt-BR'):fm(v)} ›</b></a>`).join('')}</div>`;
}
async function vzCard(){
  await vzLoad(); if(!vzAnos().length) return '';
  const a=vzCompleto();
  return `<section class="card" id="vzcard"><h2>Indaial e os vizinhos</h2><p class="sub">Tudo o que cada prefeitura gastou em ${esc(a)}${vzPer(a)}, pelos relatórios enviados ao Tesouro Nacional. Clique numa cidade para ver em que ela gasta.</p>
  <div class="seg" id="vzseg"><button data-m="t" class="${VZM=='t'?'on':''}">Total</button><button data-m="h" class="${VZM=='h'?'on':''}">Por habitante</button></div>
  <div id="vzb">${vzBarras(a,'',VZM)}</div>${vzFonte()}<a class="btn" href="#viz">Comparar área por área (saúde, educação, Câmara...) ›</a></section>`;
}
function vzCardBind(){const s=document.getElementById('vzseg');if(!s)return;s.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;VZM=b.dataset.m;s.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x==b));document.getElementById('vzb').innerHTML=vzBarras(vzCompleto(),'',VZM)})}
async function viz(){
  await vzLoad(); if(!VZA) VZA=vzCompleto();
  const ind=VZ.anos[VZA]['Indaial']||Object.values(VZ.anos[VZA])[0];
  const fs=ind.f.slice().sort((x,y)=>y[1]-x[1]).map(x=>x[0]);
  const fl=VZF||'Tudo';
  app.innerHTML=`<a class="back" href="#voltar">‹ Voltar</a><p><span class="tag">Comparação · Tesouro Nacional</span></p><h1>Indaial e os vizinhos: ${esc(fl=='Tudo'?'gasto total':fl)}</h1>
  <p class="lead">Despesa liquidada de cada prefeitura (com Câmara, fundos e autarquias), por área de governo. Clique numa cidade para abrir os gastos dela.</p>
  <section class="card"><div>${vzAnos().map(a=>`<span class="seg"><button data-a="${esc(a)}" class="${a==VZA?'on':''}">${esc(a)}${vzPer(a)}</button></span>`).join('')}</div>
  <div class="seg" id="mseg"><button data-m="t" class="${VZM=='t'?'on':''}">Total</button><button data-m="h" class="${VZM=='h'?'on':''}">Por habitante</button></div>
  <div class="chips">${['Tudo',...fs].map(f=>`<button data-f="${esc(f)}" class="${f==fl?'on':''}">${esc(f)}</button>`).join('')}</div>
  <h2 style="margin-top:18px">${esc(fl=='Tudo'?'Gasto total':fl)} em ${esc(VZA)}${vzPer(VZA)}${VZM=='h'?', por habitante':''}</h2>${vzBarras(VZA,VZF,VZM)}
  <p class="nota">Fonte: SICONFI/Tesouro Nacional, RREO Anexo 2 (despesa por função, liquidada, sem operações intraorçamentárias). Por habitante: população estimada usada pelo Tesouro. Timbó envia a versão simplificada do relatório.</p>${vzFonte()}</section>`;
  app.querySelectorAll('[data-a]').forEach(b=>b.addEventListener('click',()=>{VZA=b.dataset.a;viz()}));
  app.querySelectorAll('[data-m]').forEach(b=>b.addEventListener('click',()=>{VZM=b.dataset.m;viz()}));
  app.querySelectorAll('[data-f]').forEach(b=>b.addEventListener('click',()=>{VZF=b.dataset.f=='Tudo'?'':b.dataset.f;viz()}));
}
async function vzCidade(h){
  await vzLoad(); const a=VZA||vzCompleto(), nomes=Object.keys(VZ.anos[a]), n=nomes[+h.slice(3)], c=VZ.anos[a][n], ind=VZ.anos[a]['Indaial'];
  if(!c){inicio();return}
  const fs=c.f.slice().sort((x,y)=>y[1]-x[1]), mx=fs[0][1];
  const ih=f=>{const x=ind&&ind.f.find(y=>y[0]==f);return x?Math.round(x[1]/ind.pop):0};
  app.innerHTML=`<a class="back" href="#voltar">‹ Voltar</a><p><span class="tag">${esc(a)}${vzPer(a)} · Tesouro Nacional</span></p><h1>Em que ${esc(n)} gastou</h1>
  <div class="kpis"><div class="kpi hot"><span class="lab">Gasto total em ${esc(a)}${vzPer(a)}</span><span class="n">${mi(c.tot)}</span><span class="exp">R$ ${Math.round(c.tot/c.pop).toLocaleString('pt-BR')} por habitante · ${c.pop.toLocaleString('pt-BR')} habitantes</span></div></div>
  <section class="card"><h2>Por área</h2><p class="sub">Clique numa área para ver as subdivisões${n!='Indaial'?'. Entre parênteses, quanto Indaial gastou por habitante na mesma área':''}.</p>
  ${fs.map(([f,v,subs])=>`<details class="sf"><summary><div class="gr"><span class="gl">${esc(f)} <span class="em" style="display:inline">R$ ${Math.round(v/c.pop).toLocaleString('pt-BR')}/hab${n!='Indaial'?` (Indaial: R$ ${ih(f).toLocaleString('pt-BR')})`:''}</span></span><div class="gb"><div style="width:${Math.max(.6,100*v/mx).toFixed(1)}%"></div></div><b class="gv">${fm(v)} ›</b></div></summary><div class="subs">${(subs||[]).map(([s,sv])=>`<div><span>${esc(s)}</span><span>${fm(sv)}</span></div>`).join('')}</div></details>`).join('')}</section>`;
}
async function inicio(){
  if(ANO!='2024') await idx(String(+ANO-1));
  const g=Object.fromEntries(I.g.map(x=>[x[1],x[2]])), gid=Object.fromEntries(I.g.map(x=>[x[1],x[0]]));
  const fimi=I.e[0], pub=byName(I.c,/publicidade/i), cx=byName(I.f,/caixa econ/i), evt=I.e.reduce((a,b)=>a+b[2],0), exp=g['Material de expediente']||0, dv=g['Dívida (juros e amortização)']||0;
  const soma=(g['Limpeza, zeladoria e coleta de lixo']||0)+(g['Alimentação (merenda e refeições)']||0)+(g['Vigilância']||0)+(g['Transporte escolar']||0);
  const cards=[[gid['Dívida (juros e amortização)'],mi(dv),'pagos em dívida'+parcial(),dv>soma?`Mais do que limpeza e coleta de lixo, merenda e refeições, vigilância e transporte escolar somados (${mi(soma)}).`:`Limpeza, merenda, vigilância e transporte escolar somados: ${mi(soma)}.`]];
  if(fimi[2]>0) cards.push([fimi[0],fm(fimi[2]),'na '+fimi[1],(exp?`${(fimi[2]/exp).toFixed(1).replace('.',',')} vezes todo o material de expediente do ano (${fm(exp)}).`:'')+(ANO=='2025'?' Só os shows de Michel Teló e Thalles Roberto custaram R$ 550 mil.':'')]);
  if(pub) cards.push([pub[0],fm(pub[2]),'em publicidade e propaganda',pub[4]?`Maior credor: ${pub[4]}.`:'']);
  if(cx) cards.push([cx[0],fm(cx[2]),'pagos à Caixa Econômica Federal',ANO=='2025'?'Três empréstimos FINISA: I (lei de 2019), II (2021) e III (2023). Só o FINISA II custou R$ 22,2 milhões em 2025.':'Parcelas e juros de empréstimos e parcelamentos com a Caixa.']);
  const mxd=Math.max(...Object.values(DIV)), pes=await pessoal(), vin=await vinculos(), vzc=await vzCard();
  const ue=[PES&&PES.atualizado,VIN&&VIN.atualizado,VZ&&VZ.atualizado].filter(Boolean).sort((a,b)=>a.split('/').reverse().join('').localeCompare(b.split('/').reverse().join(''))).pop();
  if(ue) document.getElementById('ultexec').textContent='Última execução da coleta: '+ue+'.';
  app.innerHTML=`<div class="anos">${ANOS.map(a=>`<button data-ano="${a}" class="${a==ANO?'on':''}">${a}${a=='2026'?' (parcial)':''}</button>`).join('')}</div>
  <h1>Para onde foi o dinheiro da Prefeitura em ${ANO}${parcial()}</h1>
  <p class="lead">Cada real pago pela Prefeitura de Indaial e seus fundos, somado a partir dos ${I.n.toLocaleString('pt-BR')} empenhos publicados no Portal da Transparência. <b>Clique em qualquer item para ver os pagamentos um a um.</b></p>${meta(ATE.emp(),SRC.emp())}
  <div class="kpis"><div class="kpi"><span class="lab">Total pago${parcial()}</span><span class="n">${mi(I.tot)}</span><span class="exp">${I.n.toLocaleString('pt-BR')} empenhos para ${I.credores.toLocaleString('pt-BR')} credores</span></div>
  <div class="kpi hot"><span class="lab">Pago em dívida${seloAuto(AUTO_CAT)}</span><span class="n">${mi(dv)}</span><span class="exp">Juros e amortização de empréstimos. Em 2021 eram ${mi(DIV['2021'])} (Tesouro Nacional).</span></div>
  <div class="kpi"><span class="lab">Eventos e festas${seloAuto(AUTO_EVT)}</span><span class="n">${mi(evt)}</span><span class="exp">FIMI, Torneio de Verão, Natal, Festa do Colono, Réveillon e Páscoa</span></div></div>
  <div class="cps">${cards.map(([id,a,b,c])=>`<a class="cp" href="#${esc(id)}"><span class="cpn">${a}</span><span class="cpl">${esc(b)}</span><p>${esc(c)}</p><span class="go">Ver os pagamentos ›</span></a>`).join('')}</div>
  <section class="card"><h2>Onde foi cada real${seloAuto(AUTO_CAT)}</h2><p class="sub">Total pago${parcial()} por tipo de gasto. Clique numa fatia para abrir.</p>${pizzaGastos()}<a class="btn" href="#todas">Ver tudo o que foi gasto, item por item ›</a>${meta(ATE.emp(),SRC.emp())}</section>
  <section class="card"><h2>A conta da dívida</h2><p class="sub">Juros e amortização pagos a cada ano, em milhões de reais (Tesouro Nacional).</p><div class="chart">${Object.entries(DIV).map(([a,v])=>`<div class="col"><div class="cv">${miC(v)}</div><div class="cb" style="height:${(100*v/mxd).toFixed(0)}%"></div><div class="cy">${esc(a)}</div></div>`).join('')}</div>${meta(Object.keys(DIV).sort().pop()+' (ano completo)',src(URL_SIC,'SICONFI/Tesouro Nacional',null))}</section>
  ${pes}
  ${vin}
  <section class="card"><h2>Eventos${seloAuto(AUTO_EVT)}</h2><p class="sub">Tudo o que foi pago para cada evento: shows, estrutura, som, decoração, premiação. Os pagamentos são ligados a cada evento pelo texto do empenho.</p><table><tbody>${I.e.filter(e=>e[2]>0).map(e=>`<tr class="cl" data-go="${esc(e[0])}"><td><b>${esc(e[1])}</b><span class="em">${e[3]} pagamentos${e[4]?' · maior credor: '+esc(e[4][0])+', '+fm(e[4][1]):''}</span></td><td class="num">${fm(e[2])} ›</td></tr>`).join('')}</tbody></table>${meta(ATE.emp(),SRC.emp())}</section>
  ${I.sl?`<section class="card"><h2>Sem licitação</h2><p class="sub">Contratações sem disputa entre empresas, publicadas no Portal Nacional de Contratações Públicas (PNCP). Valor homologado ou, quando ainda não houver, o estimado.</p>${meta(ATE.sl(),SRC.sl())}
  <div class="kpis"><a class="kpi hot" href="#sl-emerg"><span class="lab">Emergenciais (art. 75, VIII)</span><span class="n">${fm(I.sl.emerg[1])}</span><span class="exp">${I.sl.emerg[0]} contratações sem licitação por emergência</span><span class="go">Ver quais ›</span></a>
  <a class="kpi" href="#sl-disp"><span class="lab">Dispensas (todas)</span><span class="n">${fm(I.sl.disp[1])}</span><span class="exp">${I.sl.disp[0]} contratações</span><span class="go">Ver quais ›</span></a>
  <a class="kpi" href="#sl-inex"><span class="lab">Inexigibilidades</span><span class="n">${fm(I.sl.inex[1])}</span><span class="exp">${I.sl.inex[0]} contratações. Quando só existe um fornecedor possível.</span><span class="go">Ver quais ›</span></a></div>
  </section>`:''}
  <section class="card"><h2>Quem mais recebeu</h2><p class="sub">As 10 empresas e entidades privadas que mais receberam (sem órgãos públicos). Clique para ver os pagamentos.</p><table><thead><tr><th class="hm">#</th><th>Credor</th><th class="num hm">Pagamentos</th><th class="num">Total</th></tr></thead><tbody>${I.f.slice(0,10).map((f,i)=>`<tr class="cl" data-go="${esc(f[0])}"><td class="hm">${i+1}</td><td>${esc(f[1])}</td><td class="num hm">${f[3]}</td><td class="num">${fm(f[2])} ›</td></tr>`).join('')}</tbody></table>${meta(ATE.emp(),SRC.emp())}</section>
  
  ${vzc}`;
  app.querySelectorAll('[data-ano]').forEach(b=>b.addEventListener('click',async()=>{ANO=b.dataset.ano;I=await idx(ANO);pilha.length=0;render('inicio')}));
  vzCardBind();
}
function grupo(id){
  const g=I.g.find(x=>x[0]==id), cs=I.c.filter(c=>c[5]==g[1]);
  app.innerHTML=`<a class="back" href="#voltar">‹ Voltar</a><p><span class="tag">Tipo de gasto · ${ANO}${parcial()}</span></p><h1>${esc(g[1])}${seloAuto(AUTO_CAT)}</h1><div class="kpis"><div class="kpi hot"><span class="lab">Total pago em ${ANO}${parcial()}</span><span class="n">${mi(g[2])}</span><span class="exp">${(100*g[2]/I.tot).toFixed(1).replace('.',',')}% de tudo o que a Prefeitura pagou ${delta(g[1],g[2])}</span></div></div>${meta(ATE.emp(),SRC.emp())}
  <section class="card"><h2>O que compõe esse total</h2><p class="sub">Clique em uma categoria para ver cada pagamento.</p>${bars(cs.map(c=>[c[0],c[1],c[2]]),cs[0]?cs[0][2]:1)}</section>`;
}
async function det(id){
  app.innerHTML='<p class="lead" style="margin-top:30px">Carregando pagamentos…</p>';
  const sk=ANO+'/s'+([...id].reduce((s,c)=>s+c.charCodeAt(0),0)%10), sh_=cache[sk]||(cache[sk]=await (await fetch('dd/'+sk+'.json')).json()), d=sh_[id];
  const mxm=Math.max(...d.mes,1), yy=ANO.slice(2);
  app.innerHTML=`<a class="back" href="#voltar">‹ Voltar</a><p><span class="tag">${esc(d.tipo)} · ${ANO}${parcial()}</span></p><h1>${esc(d.t)}</h1>
  <div class="kpis"><div class="kpi hot"><span class="lab">Total pago em ${ANO}${parcial()}</span><span class="n">${fm(d.tot)}</span><span class="exp">${d.n} empenhos${d.tipo==='Evento'?seloAuto(AUTO_EVT):''}</span></div>
  ${d.pf_n?`<div class="kpi"><span class="lab">Pagos a pessoas físicas</span><span class="n">${fm(d.pf_v)}</span><span class="exp">${d.pf_n} pagamentos. Os nomes não são exibidos.</span></div>`:''}</div>${meta(ATE.emp(),SRC.emp())}
  <section class="card"><h2>Mês a mês</h2><div class="mes">${d.mes.map((v,i)=>`<div title="${fm(v)}"><i style="height:${(100*v/mxm).toFixed(0)}%"></i><span>${MES[i]}</span></div>`).join('')}</div></section>
  ${d.cred.length>1?`<section class="card"><h2>Quem recebeu</h2><table><tbody>${d.cred.map(c=>{const f=I.f.find(x=>x[1]==c[0]);return `<tr ${f?`class="cl" data-go="${esc(f[0])}"`:''}><td>${esc(c[0])}</td><td class="num">${fm(c[1])}${f?' ›':''}</td></tr>`}).join('')}</tbody></table></section>`:''}
  ${d.cats?`<section class="card"><h2>Em que foi pago</h2><table><tbody>${d.cats.map(c=>`<tr class="cl" data-go="${esc(c[0])}"><td>${esc(c[1])}</td><td class="num">${fm(c[2])} ›</td></tr>`).join('')}</tbody></table></section>`:''}
  <section class="card"><h2>Cada pagamento</h2><p class="sub">${d.rows_total>d.rows.length?`Os ${d.rows.length} maiores de ${d.rows_total} pagamentos a empresas e entidades.`:`${d.rows.length} pagamentos a empresas e entidades.`} Cada linha é um empenho publicado no <a href="https://indaial.atende.net/transparencia/item/empenho-emitido" target="_blank" rel="noopener">Portal da Transparência</a>.</p>
  <div class="tools"><input id="q" type="search" placeholder="Buscar no texto ou credor"><select id="o"><option value="v">Maior valor</option><option value="d">Mais recente</option><option value="a">Mais antigo</option></select></div>
  <div class="tablewrap"><table><thead><tr><th>Data</th><th>Credor e descrição</th><th class="num">Valor</th></tr></thead><tbody id="rows"></tbody></table></div></section>`;
  const q=document.getElementById('q'),o=document.getElementById('o'),tb=document.getElementById('rows');
  const k=r=>r[0].split('/').reverse().join('');
  const draw=()=>{const t=sem(q.value.trim());let rs_=d.rows.filter(r=>!t||sem(r[1]+' '+r[3]+' '+r[6]).includes(t));
    rs_=rs_.slice().sort((a,b)=>o.value=='v'?b[4]-a[4]:o.value=='d'?k(b).localeCompare(k(a)):k(a).localeCompare(k(b)));
    tb.innerHTML=rs_.slice(0,300).map(r=>`<tr><td class="num">${esc(r[0])}/${yy}</td><td><b>${esc(r[1])}</b> <span class="em">Empenho ${esc(r[5])} · ${esc(r[6])} · CNPJ ${esc(r[2])}</span><span class="hist">${esc(r[3])}</span></td><td class="num">${rs(r[4])}</td></tr>`).join('')||'<tr><td colspan=3>Nada encontrado.</td></tr>'};
  q.addEventListener('input',draw);o.addEventListener('change',draw);draw();
}
let atual='inicio';const pilha=[];
function render(h){atual=h;window.scrollTo(0,0);
  if(h=='inicio')inicio();else if(h=='todas')todas();else if(h.startsWith('sl-'))semlic(h);else if(h=='viz')viz();else if(h.startsWith('vz-'))vzCidade(h);else if(h[0]=='g')grupo(h);else if(/^[cfe]\d+$/.test(h))det(h);else{atual='inicio';inicio();}}
function setHash(h){try{history.replaceState(null,'','#'+h)}catch(e){}}
async function go(h){if(h=='voltar'){const p=pilha.pop();if(p){if(p[0]!=ANO){ANO=p[0];I=await idx(ANO)}render(p[1])}else render('inicio');setHash(atual);return}
  if(h==atual){render(h);return} pilha.push([ANO,atual]);render(h);setHash(h)}
document.addEventListener('click',ev=>{const r=ev.target.closest('tr[data-go]');if(r)go(r.dataset.go)});
const irMetodo=()=>document.getElementById('metodo').scrollIntoView({behavior:'smooth'});document.addEventListener('click',ev=>{const a=ev.target.closest('a[href^="#"]');if(!a)return;ev.preventDefault();if(a.getAttribute('href')==='#metodo'){irMetodo();return}go(a.getAttribute('href').slice(1)||'inicio')});
idx(ANO).then(j=>{I=j;render('inicio');if(location.hash==='#metodo')setTimeout(irMetodo,300)});

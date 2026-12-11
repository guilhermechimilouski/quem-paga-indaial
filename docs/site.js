let D,C,V,P;
const brl=(v,d=2)=>v.toLocaleString('pt-BR',{style:'currency',currency:'BRL',minimumFractionDigits:d,maximumFractionDigits:d});
const mil=v=>v>=1e6?'R$ '+(v/1e6).toLocaleString('pt-BR',{maximumFractionDigits:2})+' mi':v>=1e4?'R$ '+(v/1e3).toLocaleString('pt-BR',{maximumFractionDigits:0})+' mil':brl(v,0);
const num=v=>v.toLocaleString('pt-BR');
const pct=(a,b,d=1)=>b?(100*a/b).toLocaleString('pt-BR',{maximumFractionDigits:d})+'%':'–';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Datas vêm do data.json: a saída já sai escapada (para datas normais, AAAA-MM-DD, nada muda).
const dt=s=>esc(String(s).slice(0,10).split('-').reverse().join('/'));
// Link vindo de dados só vira href se começar com https:// (bloqueia javascript:, data: etc.).
const urlOk=u=>typeof u==='string'&&/^https:\/\//i.test(u.trim());
const ini=n=>{const p=n.split(' ').filter(w=>w.length>2);return (p[0][0]+p[p.length-1][0]).toUpperCase()};
const short=n=>{const p=n.split(' ');return p[0]+' '+p[p.length-1]};
const tcase=s=>s.replace(/\b([a-zà-ú])([a-zà-ú]*)/g,(m,a,b)=>(['de','da','do','das','dos','e'].includes(m)?m:a.toUpperCase()+b));
const sum=o=>Object.values(o||{}).reduce((a,b)=>a+b,0);
function delta(cur,prev,label){ if(!prev) return ''; const d=100*(cur-prev)/prev; const cls=Math.abs(d)<1?'flat':d>0?'up':'down'; return `<span class="delta ${cls}">${d>0?'▲':d<0?'▼':'•'} ${Math.abs(d).toLocaleString('pt-BR',{maximumFractionDigits:0})}% ${label}</span>`; }

/* ---------- fonte, data da coleta e "dados até" (lidos do data.json; nunca uma data estimada) ---------- */
const PORTAL='https://portalcamaraindaial.atende.net/transparencia/';
const MESC=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];
const F=()=>(D&&D.fontes)||{};
const SEMDATA=()=>F().texto_sem_data||'data de coleta não registrada (anterior a 02/12/2026)';
function coleta(mapa){ // {referência: data ISO da coleta ou null}
  const e=Object.entries(mapa||{}); const com=e.filter(x=>x[1]).map(x=>x[1]).sort();
  if(!com.length) return SEMDATA();
  const a=dt(com[0]), b=dt(com[com.length-1]), txt=a===b?`coletado em ${a}`:`coletado entre ${a} e ${b}`;
  return com.length===e.length?txt:`${txt} (${com.length} de ${e.length}); demais: ${SEMDATA()}`;
}
// data.json antigo (sem o bloco fontes): não mostra fonte nem coleta, em vez de afirmar uma data que não sabe.
const TEMF=()=>!!(D&&D.fontes);
const fonte=(url,mapa,rot='fonte')=>!TEMF()?'':`<span class="src">${lk(url,rot)} · ${esc(coleta(mapa))}</span>`;
const ate=t=>{const s=String(t).split(' · ').filter(x=>x&&x!=='–').join(' · '); return s?`<span class="ate">dados até ${esc(s)}</span>`:''};
// Um só botão "fonte" por bloco: abre as fontes do bloco (sem repetir) com a data da coleta (docs/rastro.js).
const fx=(...ls)=>{const u=[...new Set(ls.filter(Boolean))]; return u.length?`<span class="fx"><button type="button" class="fx-b" aria-expanded="false">fonte</button><span class="fx-p" role="group" aria-label="Fonte e data da coleta" hidden>${u.join('')}</span></span>`:''};
// Linha discreta do bloco: "dados até …" + botão "fonte".
const meta=(t,...ls)=>{const a=t?ate(t):'', f=fx(...ls); return a||f?`<span class="meta">${a}${f}</span>`:''};
const pick=(o,ks)=>Object.fromEntries(ks.map(k=>[k,(o||{})[k]??null]));
const SESS=()=>(D.sessoes||[]).slice().sort((a,b)=>a.data.localeCompare(b.data));
const ultSessao=()=>{const s=SESS(); return s.length?s[s.length-1]:null};
const ultMesIso=()=>C.folhaMensal[C.folhaMensal.length-1].m;
const FT={
  folhaMes:()=>fonte((F().folha||{}).url||PORTAL,pick((F().folha||{}).coletado_em,[ultMesIso()]),'Folha da Câmara, último mês (Portal da Transparência)'),
  folha:()=>fonte((F().folha||{}).url||PORTAL,(F().folha||{}).coletado_em||{x:null},'Folha da Câmara (Portal da Transparência)'),
  diarias:anos=>fonte((F().diarias||{}).url||PORTAL,pick((F().diarias||{}).coletado_em,anos),'Diárias (Portal da Transparência)'),
  despesas:()=>fonte((F().despesas||{}).url||PORTAL,{d:(F().despesas||{}).coletado_em||null},'Despesas da Câmara (Portal da Transparência)'),
  votacoes:()=>{const u=ultSessao(); return fonte(u&&u.painel_url||'https://www.camaraindaial.sc.gov.br/',Object.fromEntries(SESS().map(s=>[s.data,s.painel_coletado_em||null])),'Painel de votação de cada sessão (link: a última)')},
  presenca:()=>{const u=ultSessao(); if(!TEMF()) return ''; return `<span class="src">${lk(u&&(u.ata_url||u.painel_url)||'https://www.camaraindaial.sc.gov.br/','Atas das sessões (sem ata, o painel)')} · ${esc(coleta(Object.fromEntries(SESS().map(s=>[s.data,(s.base==='ata'?s.ata_coletada_em:s.painel_coletado_em)||null]))))}</span>`},
  props:()=>fonte((F().proposicoes||{}).url||'https://www.camaraindaial.sc.gov.br/dadosabertos',{p:(F().proposicoes||{}).coletado_em||null},'Proposições (dados abertos da Câmara)')
};
const ATE={
  folha:()=>D.ultimoMes+' (folha)',
  diarias:a=>{const c=((F().diarias||{}).coletado_em||{})[a]; if(!TEMF()) return a+' (diárias)'; return c?`${dt(c)} (exportação das diárias de ${a})`:`${a} (diárias, ${SEMDATA()})`},
  despesas:()=>C.despesas.periodo+' (despesas)',
  votacoes:()=>{const u=ultSessao(); return u?dt(u.data)+' (última sessão lida)':'–'},
  props:()=>{const c=(F().proposicoes||{}).coletado_em; if(!TEMF()) return '–'; return c?dt(c)+' (proposições)':'a última coleta das proposições ('+SEMDATA()+')'}
};
const lk=(u,t)=>urlOk(u)?`<a href="${esc(u.trim())}" target="_blank" rel="noopener">${t}</a>`:t;
const linksVot=d=>!TEMF()?'':`<span class="src">${d.fonte_url?lk(d.fonte_url,'painel'):'painel (link não registrado)'}${d.proposicao_url?' · '+lk(d.proposicao_url,'proposição'):''}</span>`;
const nPainel=()=>SESS().filter(s=>s.base==='painel').length;
const selo=(cls,ic,nome,t)=>`<button type="button" class="selo ${cls}" data-tip="${esc(nome+': '+t)}" aria-label="${esc(nome+': '+t)}">${ic}</button>`;
const SELO_EST=selo('est','≈','Estimado','calculado pelo site, não publicado pela Câmara: 20% sobre os salários (Lei 8.212/1991, art. 22, I). Não inclui RAT/FAP.');
const seloAuto=t=>selo('auto','A','Classificação automática',t);
// ⓘ: texto de apoio de um número (mesmo comportamento dos selos: mouse, teclado ou toque; Esc fecha)
const info=t=>`<button type="button" class="selo info" data-tip="${esc(t)}" aria-label="${esc(t)}">i</button>`;
const AUTO_TEMA='Tema definido pelo site a partir de palavras-chave na ementa (ex.: roçada, buraco, lâmpada). Pode errar.';
const AUTO_REP='Calculado pelo site: mesmo tema por palavra-chave e mesma rua lida do texto da indicação. Pode errar.';
const AUTO_EXEC='Calculado pelo site: votação em que a autoria registrada no painel cita "Executivo" ou "Prefeito". Pode errar.';
const AUTO_PAINEL='Em sessão sem ata publicada, a presença é inferida pelo voto no painel eletrônico: quem votou conta como presente.';

const presTot=p=>p.pres+p.just+p.licenca+p.semJust;
const presPct=v=>100*v.presenca.pres/presTot(v.presenca);
const plTot=p=>(p.pl_substantivo||0)+(p.pl_rua||0)+(p.titulo||0)+(p.data_comemorativa||0)+(p.utilidade_publica||0);
/* ---------- propostas: grupos e simbólicas ---------- */
const GRUPOS=[
  {g:'Simbólicas',k:'mocao_aplauso',l:'Moções de aplauso e congratulação',um:'moção de aplauso',pl:'moções de aplauso'},
  {g:'Simbólicas',k:'mocao_pesar',l:'Moções de pesar',um:'moção de pesar',pl:'moções de pesar'},
  {g:'Simbólicas',k:'mocao_posicionamento',l:'Moções de apoio, apelo ou repúdio',um:'moção de apoio, apelo ou repúdio',pl:'moções de apoio, apelo ou repúdio',n:'Manifestação da Câmara a outro órgão ou autoridade. Não obriga ninguém a fazer nada.'},
  {g:'Simbólicas',k:'pl_rua',l:'Nomes de rua, praça ou prédio público',um:'nome de rua ou prédio',pl:'nomes de rua ou prédio',n:'Rua nova precisa de nome por lei para ter CEP e ser regularizada. A escolha do homenageado é simbólica; o ato de dar nome pode ser necessário.'},
  {g:'Simbólicas',k:'titulo',l:'Títulos de cidadão, medalhas e comendas',um:'título de cidadão',pl:'títulos de cidadão'},
  {g:'Simbólicas',k:'data_comemorativa',l:'Datas comemorativas no calendário',um:'data comemorativa',pl:'datas comemorativas',n:'Dia, semana ou evento incluído no calendário oficial. Algumas preveem ações (ex.: palestras nas escolas), mas sem obrigação de gasto ou meta.'},
  {g:'Com efeito prático',k:'pl_substantivo',l:'Projetos sobre regras e serviços',um:'projeto de lei de conteúdo',pl:'projetos de lei de conteúdo'},
  {g:'Com efeito prático',k:'utilidade_publica',l:'Utilidade pública de entidades',um:'utilidade pública',pl:'utilidades públicas',n:'Não é homenagem: o título habilita a entidade a receber verba e convênio do município.'},
  {g:'Com efeito prático',k:'req_info',l:'Pedidos de informação à Prefeitura',um:'pedido de informação',pl:'pedidos de informação'},
  {g:'Com efeito prático',k:'req_outros',l:'Outros requerimentos (convocações, convites, estudos)',um:'outro requerimento',pl:'outros requerimentos'},
  {g:'Com efeito prático',k:'indicacao',l:'Indicações de obra ou serviço',um:'indicação',pl:'indicações',n:'Pedido à Prefeitura (buraco, roçada, lâmpada…). Não obriga a Prefeitura a fazer.'},
  {g:'Com efeito prático',k:'outros',l:'Outros (resoluções e decretos da Câmara)',um:'outra',pl:'outras'}
];
const SIMB=GRUPOS.filter(x=>x.g==='Simbólicas').map(x=>x.k);
const simbN=p=>SIMB.reduce((a,k)=>a+(p[k]||0),0);
const propN=p=>Object.values(p).reduce((a,b)=>a+b,0);
const simbPct=p=>propN(p)?100*simbN(p)/propN(p):0;
const AUTO_SIMB='Classificação feita pelo site pelo tipo e pelo texto (ementa) de cada proposta, com a mesma regra para todos os vereadores. Simbólicas: moções de aplauso, pesar, apoio, apelo ou repúdio; nomes de rua, praça ou prédio; títulos de cidadão, medalhas e comendas; datas comemorativas. Pode errar: cada proposta tem link para a fonte.';
const frase=p=>{const g=GRUPOS.filter(x=>x.g==='Simbólicas'&&p[x.k]); return g.length?g.map(x=>`${num(p[x.k])} ${p[x.k]===1?x.um:x.pl}`).join(', ').replace(/, ([^,]*)$/,' e $1'):'nenhuma proposta simbólica'};
const TRAB=[
  {l:'Projetos de lei',d:'regras e serviços, utilidade pública',ks:['pl_substantivo','utilidade_publica'],c:'var(--ok)'},
  {l:'Fiscalização',d:'pedidos de informação, convocações, convites',ks:['req_info','req_outros'],c:'#7aa7e8'},
  {l:'Pedidos à Prefeitura',d:'indicações de obra ou serviço',ks:['indicacao'],c:'var(--warn)'},
  {l:'Simbólicas',d:'moções, nomes de rua, títulos, datas',ks:SIMB,c:'var(--accent)'},
  {l:'Outros',d:'resoluções e decretos da Câmara',ks:['outros'],c:'var(--grey)'}
];
function trabalho(p){
  const tot=propN(p)||1, g=TRAB.map(x=>({...x,v:x.ks.reduce((a,k)=>a+(p[k]||0),0)})).filter(x=>x.v>0), max=Math.max(...g.map(x=>x.v))||1;
  return `<div class="stackbar" role="img" aria-label="${esc(g.map(x=>x.l+': '+pct(x.v,tot,0)).join(', '))}">${g.map(x=>`<i style="width:${100*x.v/tot}%;background:${x.c}" title="${esc(x.l)}: ${x.v}"></i>`).join('')}</div>
  <div class="tbars">${g.map(x=>`<div class="tbar"><span>${esc(x.l)} · ${pct(x.v,tot,0)}<small style="display:block;color:var(--muted);font-size:12px">${esc(x.d)}</small></span><div class="track"><i style="width:${Math.max(2,100*x.v/max)}%;background:${x.c}"></i></div><span class="val">${num(x.v)}</span></div>`).join('')}</div>`;
}
const PROPS={};
function wireProps(v){
  document.querySelectorAll('#app details[data-g]').forEach(d=>d.addEventListener('toggle',()=>{
    if(!d.open||d.dataset.ok) return; const box=d.querySelector('.plist'); box.innerHTML='<p class="note">Carregando…</p>';
    (PROPS[v.slug]||(PROPS[v.slug]=fetch('propostas/'+encodeURIComponent(v.slug)+'.json',{cache:'no-cache'}).then(r=>{if(!r.ok) throw new Error(r.status); return r.json()})))
    .then(j=>{const xs=j.itens.filter(x=>x.c===d.dataset.g); d.dataset.ok=1;
      box.innerHTML=xs.length?`<div class="tablewrap" style="margin-top:8px"><table><thead><tr><th>Data</th><th>Proposta</th></tr></thead><tbody>${xs.map(x=>`<tr><td class="num">${dt(x.d)}</td><td>${x.u?lk(x.u,esc(x.t)):esc(x.t)}<span class="em">${esc(x.e)}</span></td></tr>`).join('')}</tbody></table></div>`:'<p class="note">Nenhuma proposta neste grupo.</p>';
      labelTables();})
    .catch(()=>{delete PROPS[v.slug]; box.innerHTML='<p class="note">Não foi possível carregar a lista agora. Tente de novo.</p>'});
  }));
}

/* ---------- gráficos ---------- */
function donut(segs,size=150){
  const tot=segs.reduce((a,s)=>a+s.v,0)||1, r=size/2-12, c=2*Math.PI*r; let off=0;
  const arcs=segs.filter(s=>s.v>0).map(s=>{const len=c*s.v/tot; const el=`<circle r="${r}" cx="${size/2}" cy="${size/2}" fill="none" stroke="${s.c}" stroke-width="20" stroke-dasharray="${len} ${c-len}" stroke-dashoffset="${-off}" transform="rotate(-90 ${size/2} ${size/2})"><title>${s.l}: ${s.v}</title></circle>`; off+=len; return el}).join('');
  const main=segs[0];
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" role="img" aria-label="Gráfico de presença">${arcs}<text x="50%" y="48%" text-anchor="middle" style="font-family:var(--display);font-weight:900;font-size:26px;fill:var(--ink)">${pct(main.v,tot,0)}</text><text x="50%" y="62%" text-anchor="middle" style="font-size:11px;fill:var(--muted);font-family:var(--body)">${main.l.toLowerCase()}</text></svg>`;
}
function monthly(series,keyA,keyB){
  const W=640,H=170,pad=28, n=series.length, max=Math.max(...series.map(s=>s[keyA]+(keyB?s[keyB]:0)))||1;
  const bw=(W-pad*2)/n*0.72, step=(W-pad*2)/n;
  const ticks=[0,max/2,max].map(t=>`<line x1="${pad}" x2="${W-6}" y1="${H-20-(H-40)*t/max}" y2="${H-20-(H-40)*t/max}" stroke="var(--line)"/><text x="${pad-4}" y="${H-17-(H-40)*t/max}" text-anchor="end">${t>=1000?Math.round(t/1000)+'k':Math.round(t)}</text>`).join('');
  const bars=series.map((s,i)=>{const x=pad+i*step+(step-bw)/2; const ha=(H-40)*s[keyA]/max, hb=keyB?(H-40)*s[keyB]/max:0; const y=H-20-ha;
    return `<g><title>${esc(s.m)}: ${brl(s[keyA]+(keyB?s[keyB]:0))}</title><rect x="${x}" y="${y}" width="${bw}" height="${ha}" rx="2" fill="var(--ink)"/>${keyB?`<rect x="${x}" y="${y-hb}" width="${bw}" height="${hb}" rx="2" fill="var(--accent)"/>`:''}${(i%3===0||i===n-1)?`<text x="${x+bw/2}" y="${H-6}" text-anchor="middle">${esc(s.m.slice(5)+'/'+s.m.slice(2,4))}</text>`:''}</g>`}).join('');
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Custo mês a mês">${ticks}${bars}</svg></div>`;
}
function tbars(obj,cls='',limit=8){
  const e=Object.entries(obj||{}).filter(x=>x[0]!=='Outros').sort((a,b)=>b[1]-a[1]).slice(0,limit); const max=e.length?e[0][1]:1;
  const outros=(obj||{})['Outros'];
  return `<div class="tbars">${e.map(([k,v])=>`<div class="tbar"><span>${esc(k)}</span><div class="track"><i class="${cls}" style="width:${100*v/max}%"></i></div><span class="val">${v}</span></div>`).join('')}${outros?`<div class="tbar" style="color:var(--muted)"><span>Outros temas</span><div></div><span class="val">${outros}</span></div>`:''}</div>`;
}


function moneyBars(items){ const max=items[0][1]; return `<div class="tbars">${items.map(([k,v])=>`<div class="tbar" style="grid-template-columns:minmax(120px,230px) 1fr 86px"><span>${esc(k)}</span><div class="track"><i class="${/Diárias|Passagens|Publicidade|Auxílio|INSS|FASSPI|RPPS/.test(k)?'acc':''}" style="width:${Math.max(1.5,100*v/max)}%"></i></div><span class="val">${mil(v)}</span></div>`).join('')}</div>`; }
function yearBars(h){ const ys=Object.keys(h).sort(), max=Math.max(...ys.map(y=>h[y])); const W=520,H=170,bw=52,gap=(W-40-ys.length*bw)/(ys.length-1);
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Diárias por ano">${ys.map((y,i)=>{const x=20+i*(bw+gap), hh=(H-50)*h[y]/max, yy=H-24-hh; const cur=+y>=2025; return `<rect x="${x}" y="${yy}" width="${bw}" height="${hh}" rx="4" fill="${cur?'var(--accent)':'var(--grey)'}"/><text x="${x+bw/2}" y="${yy-6}" text-anchor="middle" style="fill:var(--ink)">${Math.round(h[y]/1000)}k</text><text x="${x+bw/2}" y="${H-8}" text-anchor="middle">${esc(y)}</text>`}).join('')}</svg></div>`; }
function compareMonths(a,b){ const W=680,H=190,pad=34,n=a.length,max=Math.max(...a.map(x=>x.v),...b.map(x=>x.v)); const step=(W-pad-8)/n, bw=step*0.36;
  const ticks=[0,max/2,max].map(t=>`<line x1="${pad}" x2="${W-6}" y1="${H-22-(H-40)*t/max}" y2="${H-22-(H-40)*t/max}" stroke="var(--line)"/><text x="${pad-4}" y="${H-19-(H-40)*t/max}" text-anchor="end">${Math.round(t/1000)}k</text>`).join('');
  const bars=a.map((x,i)=>{const X=pad+i*step+step*0.12; const hb=(H-40)*b[i].v/max, ha=(H-40)*x.v/max; return `<g><title>${esc(x.m)}: ${brl(x.v,0)} · mesmo mês ${esc(b[i].m.slice(0,4))}: ${brl(b[i].v,0)}</title><rect x="${X}" y="${H-22-hb}" width="${bw}" height="${hb}" rx="2" fill="var(--grey)"/><rect x="${X+bw+1}" y="${H-22-ha}" width="${bw}" height="${ha}" rx="2" fill="var(--accent)"/>${i%3===0||i===n-1?`<text x="${X+bw}" y="${H-6}" text-anchor="middle">${esc(x.m.slice(5)+'/'+x.m.slice(2,4))}</text>`:''}</g>`}).join('');
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Folha mês a mês comparada">${ticks}${bars}</svg></div>`; }

/* ---------- rankings ---------- */
const RANKS=[
  {id:'presenca',t:'Presença',f:v=>presPct(v),fmt:v=>pct(v,100),cls:'ok',selo:()=>nPainel()?seloAuto(AUTO_PAINEL):'',src:()=>meta(ATE.votacoes(),FT.presenca()),note:()=>`Percentual de sessões em plenário (ordinárias e extraordinárias) em que o vereador esteve presente. Faltas registradas em ata contam como ausência; licenças aparecem separadas na página de cada um.${nPainel()?` Em ${nPainel()} sessões sem ata publicada, a presença foi inferida pelo voto no painel eletrônico.`:''}`},
  {id:'custo',t:'Custo no mandato',f:v=>v.custo.mandato.total,fmt:(x,v)=>`${mil(x)}<small>sem INSS estimado: ${mil(x-v.custo.mandato.patronal)}</small>`,cls:'acc',selo:()=>SELO_EST,src:()=>meta(ATE.folha(),FT.folha(),FT.diarias(Object.keys(C.diarias))),note:()=>'Inclui estimativa: salário do vereador + salários do(s) assessor(es) com 13º e férias + diárias + INSS pago pela Câmara, estimado em 20% sobre os salários (a Câmara não publica esse valor por pessoa), desde jan/2025. Abaixo de cada valor, o custo sem a estimativa. O presidente aparece no topo porque o cargo inclui dois assessores da Presidência e salário maior.'},
  {id:'diarias',t:'Diárias',f:v=>v.custo.mandato.diarias,fmt:v=>brl(v,0),cls:'acc',src:()=>meta(ATE.diarias(Object.keys(C.diarias).sort().pop()),FT.diarias(Object.keys(C.diarias))),note:'Valor pago em diárias de viagem ao próprio vereador em 2025 e 2026.'},
  {id:'pl',t:'Projetos de lei',f:v=>v.props.pl_substantivo||0,fmt:v=>num(v),src:()=>meta(ATE.props(),FT.props()),note:'Só projetos sobre regras e serviços. Nomes de rua, títulos e datas comemorativas estão de fora (veja a página de cada vereador).'},
  {id:'info',t:'Pedidos de informação',f:v=>v.props.req_info||0,fmt:v=>num(v),src:()=>meta(ATE.props(),FT.props()),note:'Requerimentos que pedem explicações à Prefeitura: é a principal ferramenta de fiscalização do vereador.'},
  {id:'ind',t:'Indicações',f:v=>v.props.indicacao||0,fmt:v=>num(v),src:()=>meta(ATE.props(),FT.props()),note:'Pedidos de obra ou serviço (buraco, roçada, iluminação…) enviados à Prefeitura. Indicar não obriga a Prefeitura a fazer.'},
  {id:'rep',t:'Pedidos repetidos',f:v=>v.pedidos.selfRep,fmt:v=>num(v),cls:'acc',selo:()=>seloAuto(AUTO_REP),src:()=>meta(ATE.props(),FT.props()),note:'Indicações do mesmo vereador para o mesmo tipo de serviço na mesma rua, feitas mais de uma vez. Tema e rua são lidos automaticamente do texto. Não prova que a Prefeitura ignorou o pedido: pode ser trecho diferente, problema que voltou ou pedido em série.'},
  {id:'contra',t:'Votos contra',f:v=>v.votos.con,fmt:v=>num(v),src:()=>meta(ATE.votacoes(),FT.votacoes()),note:'Quantas vezes votou contra o que estava em votação. Não é bom nem ruim por si: veja em quais projetos na página de cada um.'},
  {id:'simb',t:'Propostas simbólicas (%)',f:v=>simbPct(v.props),fmt:(x,v)=>`${pct(x,100)}<small>${num(simbN(v.props))} de ${num(propN(v.props))}</small>`,cls:'acc',selo:()=>seloAuto(AUTO_SIMB),src:()=>meta(ATE.props(),FT.props()),note:'Parte de tudo o que o vereador protocolou que é simbólica: moções de aplauso, pesar, apoio, apelo ou repúdio; nomes de rua, praça ou prédio; títulos de cidadão; datas comemorativas. Indicações e pedidos de informação contam no total como propostas com efeito prático. Proposta assinada por mais de um vereador conta para cada um.'}
];
function rankList(id){
  const r=RANKS.find(x=>x.id===id); const arr=V.map(v=>({v,val:r.f(v)})).sort((a,b)=>b.val-a.val); const max=Math.max(...arr.map(a=>a.val))||1;
  const note=typeof r.note==='function'?r.note():r.note;
  return `<div class="rank">${arr.map((a,i)=>`<a class="rrow" href="#v-${esc(a.v.slug)}"><span class="pos">${i+1}º</span><span class="nm">${esc(short(a.v.nome))} <span class="party">${esc(a.v.partido)}</span></span><span class="track"><i class="${r.cls||''}" style="width:${Math.max(2,100*a.val/max)}%"></i></span><span class="val">${r.fmt(a.val,a.v)}</span></a>`).join('')}</div><p class="rank-note">${r.selo?r.selo()+' ':''}${note}</p>${r.src?r.src():''}`;
}
function rankings(sel='presenca',compact=false){
  return `<section class="card" id="rk">
    <div class="sec-head"><h2>Rankings</h2><p>Os 13 vereadores em ordem, sem nota final. Escolha o que quer comparar.</p></div>
    <div class="rank-tabs" role="group" aria-label="Escolher ranking">${RANKS.map(r=>`<button type="button" data-rk="${r.id}" aria-pressed="${r.id===sel}">${r.t}${r.id==='custo'?' (com estimativa)':''}</button>`).join('')}</div>
    <div id="rkbody">${rankList(sel)}</div>
  </section>`;
}
function wireRank(){
  document.querySelectorAll('[data-rk]').forEach(b=>b.addEventListener('click',()=>{
    document.querySelectorAll('[data-rk]').forEach(x=>x.setAttribute('aria-pressed',x===b));
    document.getElementById('rkbody').innerHTML=rankList(b.dataset.rk);
  }));
}

/* ---------- páginas ---------- */
// Só o nome é link (o card inteiro continua clicável por CSS), para o ícone ≈ poder ser um botão fora do link.
function vcards(){
  return `<div class="vgrid">${V.map(v=>`
    <div class="vcard">
      <div class="vhead"><span class="avatar" aria-hidden="true">${esc(ini(v.nome))}</span>
        <div style="min-width:0"><a class="vname" href="#v-${esc(v.slug)}">${esc(v.nome)}</a><div class="vmeta"><span class="party">${esc(v.partido)}</span>${esc(v.funcao)}</div></div></div>
      <div class="vstats">
        <div><b>${mil(v.custo.mandato.total)}</b>custo no mandato${SELO_EST}<small>${mil(v.custo.mandato.total-v.custo.mandato.patronal)} sem INSS</small></div>
        <div><b>${pct(v.presenca.pres,presTot(v.presenca),0)}</b>presença</div>
        <div><b>${v.props.req_info||0}</b>pedidos de informação</div>
      </div>
    </div>`).join('')}</div>`;
}
function home(){
  const k=C;
  const presGeral=V.reduce((a,v)=>a+v.presenca.pres,0)/V.reduce((a,v)=>a+presTot(v.presenca),0)*100;
  return `
  <section class="hero home">
    <h1>Quem paga, <span>Indaial?</span></h1>
    <p>Você. Aqui está quanto custa, como vota e o que faz cada um dos 13 vereadores, com dados oficiais da Câmara e do Portal da Transparência.</p>
    <div class="stamp"><b>MANDATO 2025–2028</b> cada bloco mostra até quando vão os seus dados</div>
  </section>

  <section>
    <div class="sec-head"><h2>Quanto custa</h2><p>Valores brutos pagos pela Câmara, de ${esc(D.periodoFolha)}.${meta(ATE.folha()+' · '+ATE.diarias('2026'),FT.folha(),FT.folhaMes(),FT.diarias(Object.keys(k.diariasHist||{})))}</p></div>
    <div class="kpis">
      <div class="kpi hot"><span class="lab">Folha da Câmara no mandato</span><span class="n">${mil(k.folhaMandato)}</span><span class="exp">Tudo o que a Câmara pagou a vereadores e servidores (${k.folhaPessoasMes} pessoas hoje), com 13º e férias.</span>${delta(k.folhaMandato,k.folhaAnteriorMesmoPeriodo,'vs. 2021–22')}<span class="exp" style="font-size:12px">Mesmos 22 meses da legislatura passada, sem correção pela inflação.</span></div>
      <div class="kpi"><span class="lab">Vereadores e gabinetes</span><span class="n">${mil(k.gabinetesMandato)}</span><span class="exp">Salários dos 13 vereadores e dos assessores de cada gabinete. Sozinho, é ${pct(k.gabinetesMandato,k.folhaMandato,0)} da folha.</span></div>
      <div class="kpi"><span class="lab">Custo médio de um gabinete</span><span class="n">${brl(k.gabineteMedioMes,0)}</span><span class="exp">Por mês: salário do vereador + assessor, no último mês publicado (${esc(D.ultimoMes)}).</span></div>
      <div class="kpi hot"><span class="lab">Diárias de viagem em 2026</span><span class="n">${brl(k.diarias['2026'],0)}</span><span class="exp">Pagas a vereadores e servidores. Em 2025 foram ${brl(k.diarias['2025'],0)}.</span>${delta(k.diarias['2026'],k.diarias['2025'],'vs. 2025')} ${delta(k.diarias['2026'],k.diariasMediaAnterior,'vs. média 2021–24')}</div>
    </div>
  </section>

  <section>
    <div class="sec-head"><h2>Como trabalha</h2><p>${num(k.sessoes)} sessões em plenário e ${num(k.votacoes)} votações desde janeiro de 2025.${meta(ATE.votacoes()+' · '+ATE.props(),FT.presenca(),FT.votacoes(),FT.props())}</p></div>
    <div class="kpis">
      <div class="kpi"><span class="lab">Presença média${nPainel()?seloAuto(AUTO_PAINEL):''}</span><span class="n">${presGeral.toLocaleString('pt-BR',{maximumFractionDigits:1})}%</span><span class="exp">Das sessões, em média, com cada vereador presente.${nPainel()?` Em ${nPainel()} sessões sem ata, a presença foi inferida pelo voto no painel.`:''}</span></div>
      <div class="kpi"><span class="lab">Votações sem nenhum voto contra</span><span class="n">${pct(k.votacoes-k.divididas,k.votacoes)}</span><span class="exp">Só ${k.divididas} votações tiveram alguém contra. ${k.rejeitadas} projetos ou pedidos foram rejeitados no mandato inteiro.</span></div>
      <div class="kpi"><span class="lab">Pedidos à Prefeitura</span><span class="n">${num(P.indTotal)}</span><span class="exp">Indicações de obra e serviço. ${pct(P.indT['Buracos, asfalto e manutenção de ruas'],P.indTotal,0)} são sobre buracos e manutenção de ruas ${seloAuto(AUTO_TEMA)}.</span></div>
      ${k.propsVer?`<div class="kpi hot"><span class="lab">Propostas simbólicas${seloAuto(AUTO_SIMB)}</span><span class="n">${pct(k.propsVer.simbolicas,k.propsVer.total,0)}</span><span class="exp">${num(k.propsVer.simbolicas)} de ${num(k.propsVer.total)} propostas dos vereadores: ${frase(k.propsVer.classes)}. <a href="#rankings">Por vereador</a>.</span></div>`:''}
      ${k.propsVer&&k.propsVer.autores&&k.propsVer.autores.length?(()=>{const A=k.propsVer.autores, T=k.propsVer.simbolicas, i0=A.findIndex(x=>2*x.cob>=T); let i=i0<0?A.length-1:i0; while(i+1<A.length&&A[i+1].n===A[i].n) i++; const top=A.slice(0,i+1);
        return `<div class="kpi hot"><span class="lab">Quem faz as simbólicas${seloAuto(AUTO_SIMB)}</span><span class="n">${top.length} vereadores</span><span class="exp">aparecem como autores de ${pct(top[top.length-1].cob,T,0)} das ${num(T)} propostas simbólicas: ${top.map(x=>`${esc(short(x.nome))} (${num(x.n)})`).join(', ').replace(/, ([^,]*)$/,' e $1')}. Proposta assinada por mais de um vereador conta para todos os autores.</span></div>`})():''}
      <div class="kpi hot"><span class="lab">Sessões sem ata publicada</span><span class="n">${D.atas.length}</span><span class="exp">E ${k.rejSemAta} das ${k.rejeitadas} rejeições do mandato aconteceram justamente nessas sessões.</span></div>
    </div>
  </section>

  <div class="grid g2">
    <section class="card">
      <h3>Para onde vai o dinheiro da Câmara</h3>
      <p class="sub">Valores pagos em ${esc(C.despesas.periodo)}. Total: ${brl(C.despesas.pagoTotal,0)}.</p>
      <div class="line receipt"><span>Salários, gratificações, 13º e férias</span><span class="v">${mil(C.despesas.itens.filter(i=>/Salários|Gratifica|13º|Férias/.test(i[0])).reduce((a,i)=>a+i[1],0))}</span></div>
      <p class="sub" style="margin:12px 0 8px">Além dos salários:</p>
      ${moneyBars(C.despesas.itens.filter(i=>!/Salários|Gratifica|13º|Férias/.test(i[0])).slice(0,12))}
      <p class="note">Contratos ainda em execução já reservaram mais: publicidade (${brl(C.despesas.contratado['Publicidade e propaganda'],0)}), vigilância (${brl(C.despesas.contratado['Vigilância'],0)}) e passagens aéreas (${brl(C.despesas.contratado['Passagens aéreas'],0)}).</p>
      ${meta(ATE.despesas(),FT.despesas())}
    </section>
    <section class="card">
      <h3>Diárias de viagem por ano</h3>
      <p class="sub">Câmara inteira (vereadores e servidores). Legislatura passada em cinza.</p>
      ${yearBars(C.diariasHist)}
      <p class="note">2026 já é o dobro de 2025, mas ainda abaixo da média de ${brl(C.diariasMediaAnterior,0)} por ano da legislatura passada.</p>
      ${meta(ATE.diarias('2026'),FT.diarias(Object.keys(C.diariasHist||{})))}
    </section>
  </div>
  <section class="card">
    <h3>Folha da Câmara mês a mês</h3>
    <p class="sub">Vermelho: este mandato. Cinza: mesmos meses da legislatura passada (2021–2022). Picos em julho e dezembro são férias e 13º.</p>
    ${compareMonths(C.folhaMensal,C.folhaMensalAnt)}
    <p class="note">Valores nominais, sem correção pela inflação. O salário de vereador passou de ${brl(C.subsidio2025)} em 2025 para ${brl(C.subsidio2026)} em 2026 (valores pagos na folha).</p>
    ${meta(ATE.folha(),FT.folha())}
  </section>

  ${rankings()}

  <section>
    <div class="sec-head"><h2>Os 13 vereadores</h2><p>Clique para ver custo mês a mês, presença, votos e pedidos.${meta(ATE.folha()+' · '+ATE.votacoes()+' · '+ATE.props(),FT.folha(),FT.diarias(Object.keys(C.diarias)),FT.presenca(),FT.votacoes(),FT.props())}</p></div>
    ${vcards()}
  </section>`;
}

function vereador(v){
  const vt=v.votos, pr=v.presenca, p=v.props, c=v.custo, m=c.mandato, pd=v.pedidos;
  const pt=presTot(pr);
  const segs=[{l:'Presente',v:pr.pres,c:'var(--ok)'},{l:'Licença registrada em ata',v:pr.licenca,c:'var(--grey)'},{l:'Falta registrada em ata',v:pr.just+pr.semJust,c:'var(--warn)'}];
  const ass=c.mesAtual.assessores.map(a=>`<div class="line"><span>${esc(a.cargo)}<small>${esc(tcase(a.nome.toLowerCase()))}</small></span><span class="v">${brl(a.bruto)}</span></div>`).join('');
  const contra=v.contra.map(i=>D.divididas[i]);
  const rep=(pd.selfTop||[]).map(([k,n])=>{const [t,r]=k.split('|'); return `<div class="line"><span>${esc(tcase(r))}<small>${esc(t)}</small></span><span class="v">${n}×</span></div>`}).join('');
  const tot=vt.fav+vt.con+vt.nr+vt.abs+vt.pres;
  const sb=(n,col)=>n?`<i style="width:${100*n/tot}%;background:${col}" title="${n}"></i>`:'';
  return `
  <a class="back" href="#vereadores">← Todos os vereadores</a>
  <section class="card">
    <div class="profile"><span class="avatar big" aria-hidden="true">${esc(ini(v.nome))}</span>
      <div><h2>${esc(v.nome)}</h2><div class="vmeta"><span class="party">${esc(v.partido)}</span>${esc(v.funcao)} · ${num(v.votosEleicao)} votos em 2024 (<a href="https://apps.tre-sc.jus.br/site/fileadmin/arquivos/eleicoes/eleicoes2024/resultados_turno_1/relatorios_totalizacao_municipio/TOT2024_INDAIAL.pdf" target="_blank" rel="noopener">fonte: TRE-SC</a>) · ${urlOk(v.perfil)?`<a href="${esc(v.perfil.trim())}">perfil oficial e foto</a>`:'perfil oficial e foto'}</div></div></div>
  </section>
  <div class="kpis">
    <div class="kpi hot"><span class="lab">Custo no mandato${SELO_EST}</span><span class="n">${mil(m.total)}</span><span class="exp">${mil(m.total-m.patronal)} sem INSS</span></div>
    <div class="kpi"><span class="lab">Presença${nPainel()?seloAuto(AUTO_PAINEL):''}${info(pr.pres+' de '+pt+' sessões')}</span><span class="n">${pct(pr.pres,pt)}</span></div>
    <div class="kpi"><span class="lab">Pedidos de informação${info('requerimentos à Prefeitura')}</span><span class="n">${p.req_info||0}</span></div>
    <div class="kpi"><span class="lab">Votos contra${info('em '+num(tot)+' votações')}</span><span class="n">${vt.con}</span></div>
  </div>
  ${meta(ATE.folha()+' · '+ATE.votacoes()+' · '+ATE.props(),FT.folha(),FT.diarias(Object.keys(C.diarias)),FT.presenca(),FT.props(),FT.votacoes())}
  <div class="grid g2">
    <section class="card">
      <h3>Quanto custa por mês</h3>
      <p class="sub">Último mês publicado (${esc(D.ultimoMes)}), valores brutos.</p>
      <div class="receipt">
        <div class="line"><span>Salário de vereador${v.funcao==='Presidente'?' (presidente)':''}</span><span class="v">${brl(c.mesAtual.subsidio)}</span></div>
        ${ass}
        <div class="total"><span>Por mês</span><span class="v">${brl(c.mesAtual.total)}</span></div>
      </div>
      ${v.funcao==='Presidente'?'<p class="note">Os assessores acima são cargos da Presidência da Câmara, não do gabinete pessoal.</p>':''}
      ${meta(ATE.folha(),FT.folhaMes())}
    </section>
    <section class="card">
      <h3>Quanto já custou no mandato</h3>
      <p class="sub">Soma de ${esc(D.periodoFolha)}.</p>
      <div class="receipt">
        <div class="line"><span>Salários do vereador</span><span class="v">${brl(m.subsidio)}</span></div>
        <div class="line"><span>${v.funcao==='Presidente'?'Assessores da Presidência':'Salários do(s) assessor(es)'}<small>com 13º, férias e rescisões</small></span><span class="v">${brl(m.assessores)}</span></div>
        <div class="line"><span>Diárias de viagem do vereador</span><span class="v">${brl(m.diarias)}</span></div>
        <div class="line"><span>Total sem a estimativa</span><span class="v">${brl(m.total-m.patronal)}</span></div>
        <div class="line"><span>INSS pago pela Câmara${SELO_EST}<small>20% sobre os salários acima</small></span><span class="v">${brl(m.patronal)}</span></div>
        <div class="total"><span>Total com a estimativa</span><span class="v">${brl(m.total)}</span></div>
      </div>
      <p class="note">Vereador não recebe 13º nem férias. ${c.assessorDesde&&c.assessorDesde!=='2025-01'?`O assessor atual aparece na folha a partir de ${esc(c.assessorDesde.slice(5)+'/'+c.assessorDesde.slice(0,4))}; quem ocupava o gabinete antes ainda não foi identificado, então o custo real pode ser maior. `:''}Passagens aéreas são contratadas pela Câmara e ainda não estão separadas por pessoa.</p>
      ${meta(ATE.folha()+' · '+ATE.diarias('2026'),FT.folha(),FT.diarias(Object.keys(C.diarias)))}
    </section>
  </div>
  <section class="card">
    <h3>Custo do gabinete mês a mês</h3>
    <p class="sub">Preto: salário do vereador · vermelho: assessor(es).</p>
    ${monthly(c.serie,'v','a')}
    ${meta(ATE.folha(),FT.folha())}
  </section>
  <div class="grid g2">
    <section class="card">
      <h3>Presença nas sessões${nPainel()?seloAuto(AUTO_PAINEL):''}</h3>
      <div class="donut-wrap">${donut(segs)}
        <div class="legend">${segs.filter(s=>s.v>0).map(s=>`<span style="--c:${s.c}">${s.l}<b>${s.v}</b></span>`).join('')}</div>
      </div>
      ${pr.semAta?`<p class="note"><b>${pr.semAta} ${pr.semAta>1?'sessões':'sessão'} sem ata publicada e sem voto deste vereador ${pr.semAta>1?'ficaram':'ficou'} fora da conta.</b></p>`:''}
      <p class="note">Baseado nas atas (quem é citado como ausente e por quê) e no painel eletrônico. Sessão sem ata publicada em que o vereador não votou fica fora da conta (nem presença, nem falta): sem a ata, não dá para saber se faltou.${nPainel()?` Em ${nPainel()} das ${SESS().length} sessões não há ata publicada: nelas, a presença foi inferida pelo voto no painel.`:''}</p>
      ${meta(ATE.votacoes(),FT.presenca())}
    </section>
    <section class="card">
      <h3>Como vota</h3>
      <div class="stackbar">${sb(vt.fav,'var(--ok)')}${sb(vt.con,'var(--accent)')}${sb(vt.abs,'var(--warn)')}${sb(vt.nr,'var(--grey)')}${sb(vt.pres,'var(--line)')}</div>
      <div class="kv">
        <span class="k">A favor</span><span class="v">${num(vt.fav)}</span>
        <span class="k">Contra</span><span class="v">${num(vt.con)}</span>
        <span class="k">· contra projetos da Prefeitura${seloAuto(AUTO_EXEC)}</span><span class="v">${vt.conExec}</span>
        ${vt.abs?`<span class="k">Abstenção</span><span class="v">${vt.abs}</span>`:''}
        <span class="k">Sem voto registrado</span><span class="v">${num(vt.nr)}</span>
        ${vt.pres?`<span class="k">Presidindo a sessão (não vota)</span><span class="v">${num(vt.pres)}</span>`:''}
      </div>
      ${meta(ATE.votacoes(),FT.votacoes())}
    </section>
  </div>
  <div class="grid g2">
    <section class="card">
      <h3>Como é dividido o trabalho do vereador${seloAuto(AUTO_SIMB)}</h3>
      <p class="sub">As ${num(propN(p))} propostas que protocolou desde jan/2025, por tipo.</p>
      ${trabalho(p)}
      <h3 style="margin-top:22px">O que propõe</h3>
      <p style="margin:6px 0 0;line-height:1.2"><b style="font-size:32px;color:var(--accent)">${pct(simbPct(p),100)}</b><br><span class="sub">das propostas são simbólicas: ${num(simbN(p))} de ${num(propN(p))} desde jan/2025.</span></p>
      <p class="sub" style="margin-top:10px">Apresentou ${num(propN(p))} propostas: ${frase(p)}. Toque em um grupo para ler proposta por proposta.</p>
      ${['Simbólicas','Com efeito prático'].map(g=>`<p class="kv" style="margin:14px 0 4px"><span class="grp">${g}</span></p>${GRUPOS.filter(x=>x.g===g&&p[x.k]).map(x=>`<details data-g="${x.k}"><summary>${esc(x.l)} · ${num(p[x.k])} (${pct(p[x.k],propN(p),0)})${x.k==='indicacao'&&pd.selfRep?` · ${num(pd.selfRep)} repetem pedido na mesma rua${seloAuto(AUTO_REP)}`:''}</summary>${x.n?`<p class="note" style="margin-top:4px">${esc(x.n)}</p>`:''}<div class="plist"></div></details>`).join('')}`).join('')}
      <p class="note">Proposta assinada por mais de um vereador conta para cada um. A classificação é automática e usa a mesma regra para todos; se achar uma proposta no grupo errado, avise pelo contato.</p>
      ${meta(ATE.props(),FT.props())}
    </section>
    <section class="card">
      <h3>Sobre o que pede${seloAuto(AUTO_TEMA)}</h3>
      <p class="sub">Indicações de obra ou serviço, por tema.</p>
      ${tbars(pd.ind)}
      ${meta(ATE.props(),FT.props())}
    </section>
  </div>
  <div class="grid g2">
    <section class="card">
      <h3>Sobre o que pede informação${seloAuto(AUTO_TEMA)}</h3>
      <p class="sub">Pedidos de informação à Prefeitura, por tema.</p>
      ${sum(pd.inf)?tbars(pd.inf,'acc'):'<p class="note">Nenhum pedido de informação no período.</p>'}
      ${meta(ATE.props(),FT.props())}
    </section>
    <section class="card">
      <h3>Pedidos que se repetem${seloAuto(AUTO_REP)}</h3>
      <p class="sub">${pd.selfRep} indicações para o mesmo serviço na mesma rua, feitas mais de uma vez por este vereador.</p>
      <div class="receipt">${rep||'<p class="note">Nenhuma rua com 3 pedidos ou mais.</p>'}</div>
      ${meta(ATE.props(),FT.props())}
    </section>
  </div>
  <section class="card">
    <details><summary>Votos contra (${contra.length})</summary>
    ${contra.length?`<div class="tablewrap" style="margin-top:10px"><table><thead><tr><th>Data</th><th>Matéria</th><th>Resultado</th></tr></thead><tbody>${contra.map(d=>`<tr><td class="num">${dt(d.data)}</td><td>${esc(d.materia)}<span class="em">${esc(d.ementa)}</span>${linksVot(d)}</td><td>${d.rejeitada?'<span class="pill red">Rejeitado</span>':'<span class="pill">Aprovado</span>'} ${d.semAta?'<span class="pill warn">sem ata</span>':''}</td></tr>`).join('')}</tbody></table></div>`:'<p class="note">Nenhum voto contrário.</p>'}
    </details>
    ${contra.length?meta(ATE.votacoes(),FT.votacoes()):''}
  </section>`;
}

function pedidos(){
  return `
  <section class="hero"><h1>O que os vereadores pedem</h1><p>${num(P.indTotal)} indicações de obra e serviço e ${num(P.infTotal)} pedidos de informação desde janeiro de 2025, classificados por tema ${seloAuto(AUTO_TEMA)}.</p>${meta(ATE.props(),FT.props())}</section>
  <div class="grid g2">
    <section class="card"><h3>Indicações por tema${seloAuto(AUTO_TEMA)}</h3>${tbars(P.indT,'',14)}${meta('',FT.props())}</section>
    <section class="card"><h3>Pedidos de informação por tema${seloAuto(AUTO_TEMA)}</h3>${tbars(P.infT,'acc',14)}${meta('',FT.props())}</section>
  </div>
  <section class="callout"><p><b>${num(P.repPedidos)} indicações (${pct(P.repPedidos,P.indTotal,0)})</b> repetem o mesmo tipo de serviço na mesma rua ${seloAuto(AUTO_REP)}. Pedido repetido não prova que a Prefeitura ignorou: em ruas longas podem ser trechos diferentes, e o serviço pode ter sido feito e o problema ter voltado. O número mostra onde o mesmo pedido volta à Câmara.</p>${meta('',FT.props())}</section>
  <section>
    <div class="sec-head"><h2>Ruas com mais pedidos repetidos${seloAuto(AUTO_REP)}</h2><p>Mesmo tema, mesma rua, desde jan/2025.${meta(ATE.props(),FT.props())}</p></div>
    <div class="tablewrap"><table><thead><tr><th>Rua</th><th>Tema</th><th>Pedidos</th><th>Período</th><th>Quem pediu</th></tr></thead><tbody>
    ${P.top.map(t=>`<tr><td><b>${esc(tcase(t.rua))}</b></td><td>${esc(t.tema)}</td><td class="num">${t.n}${(t.fontes||[]).length?`<span class="src">${t.fontes.map((f,i)=>f.fonte_url?lk(f.fonte_url,'fonte '+(i+1)):'').filter(Boolean).join(' · ')}</span>`:''}</td><td class="num">${dt(t.de)} a ${dt(t.ate)}</td><td>${Object.entries(t.aut).sort((a,b)=>b[1]-a[1]).map(([n,c])=>`${esc(short(n))} (${c})`).join(', ')}</td></tr>`).join('')}
    </tbody></table></div>
  </section>`;
}

function votacoes(){
  return `<section class="hero"><h1>Votações divididas</h1><p>${C.divididas} das ${num(C.votacoes)} votações tiveram ao menos um voto contra.</p><p class="destaque">Nas outras <b>${num(C.votacoes-C.divididas)} votações</b>, todos os vereadores que votaram votaram igual. Por isso elas não aparecem nesta lista.</p>${meta(ATE.votacoes(),FT.votacoes())}</section>
  <div class="filters">
    <label for="fv">Vereador</label><select id="fv"><option value="">Todos</option>${V.map(v=>`<option>${esc(v.nome)}</option>`).join('')}</select>
    <label class="chk"><input type="checkbox" id="fr"> só rejeitadas</label>
    <label class="chk"><input type="checkbox" id="fa"> só sessões sem ata</label>
  </div>
  <div class="filters">
    <label for="fq">Buscar</label><input id="fq" type="search" placeholder="Nº do projeto (ex.: 19/2025) ou palavra" autocomplete="off">
    <label for="fd1">De</label><input id="fd1" type="date" min="2025-01-01">
    <label for="fd2">Até</label><input id="fd2" type="date" min="2025-01-01">
    <label for="fo">Ordenar</label><select id="fo"><option value="desc">Mais recentes primeiro</option><option value="asc">Mais antigas primeiro</option><option value="mat">Matéria (tipo e número)</option></select>
  </div>
  <p class="note" id="fcount"></p>
  <div class="tablewrap"><table><thead><tr><th>Data</th><th>Matéria</th><th>Resultado</th><th>Votaram contra</th></tr></thead><tbody id="tb"></tbody></table></div>`;
}
function wireVot(){
  const g=id=>document.getElementById(id), fv=g('fv'),fr=g('fr'),fa=g('fa'),tb=g('tb'),fq=g('fq'),fd1=g('fd1'),fd2=g('fd2'),fo=g('fo'),fc=g('fcount');
  const sem=s=>(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const numMat=m=>{const x=/n[ºo°]?\s*([\d.]+)\s*\/\s*(\d{4})/i.exec(m||'');return x?[+x[2],+x[1].replace(/\./g,'')]:[0,0];};
  const casa=(d,q)=>{ if(!q) return true; const alvo=sem(d.materia+' '+d.ementa+' '+(d.autoria||''));
    if(/^\d+(\/\d{2,4})?$/.test(q)){ const [n,a]=q.split('/'); const re=new RegExp('n[ºo°]?\\s*0*'+n+'\\s*/\\s*'+(a?(a.length==2?'20'+a:a):'\\d{4}'),'i'); return re.test(d.materia); }
    return sem(q).split(/\s+/).every(w=>alvo.includes(w)); };
  const draw=()=>{ const q=fq.value.trim(); let r=D.divididas.filter(d=>(!fv.value||d.contra.includes(fv.value))&&(!fr.checked||d.rejeitada)&&(!fa.checked||d.semAta)&&(!fd1.value||d.data>=fd1.value)&&(!fd2.value||d.data<=fd2.value)&&casa(d,q));
    r=r.slice().sort((a,b)=>fo.value==='asc'?a.data.localeCompare(b.data):fo.value==='mat'?(sem(a.materia).replace(/n[ºo°]?\s*[\d.].*/,'').localeCompare(sem(b.materia).replace(/n[ºo°]?\s*[\d.].*/,''))||numMat(a.materia)[0]-numMat(b.materia)[0]||numMat(a.materia)[1]-numMat(b.materia)[1]):b.data.localeCompare(a.data));
    fc.textContent=r.length+' de '+D.divididas.length+' votações divididas';
    tb.innerHTML=r.map(d=>`<tr><td class="num">${dt(d.data)}</td><td>${esc(d.materia)}<span class="em">${esc(d.ementa)}${d.autoria?' · Autoria: '+esc(d.autoria):''}</span>${linksVot(d)}</td><td>${d.rejeitada?'<span class="pill red">Rejeitado</span>':'<span class="pill">Aprovado</span>'} ${d.semAta?'<span class="pill warn">sem ata</span>':''}<span class="em">${esc(d.resultado)}</span></td><td>${d.contra.map(n=>esc(short(n))).join(', ')}</td></tr>`).join('')||'<tr><td colspan="4">Nenhuma votação com esses filtros.</td></tr>'; labelTables(); };
  [fv,fr,fa,fd1,fd2,fo].forEach(e=>e.addEventListener('change',draw)); fq.addEventListener('input',draw); draw();
}
function atas(){
  return `<section class="hero"><h1>Atas que faltam</h1><p>A ata é o registro oficial de cada sessão. Estas ${D.atas.length} sessões ordinárias aconteceram, mas a ata não está no site da Câmara. As votações delas existem no painel eletrônico.</p>${meta(ATE.votacoes(),FT.presenca())}</section>
  <div class="kpis">
    <div class="kpi hot"><span class="lab">Rejeições em sessões sem ata</span><span class="n">${C.rejSemAta} de ${C.rejeitadas}</span><span class="exp">Metade de tudo o que a Câmara rejeitou no mandato.</span></div>
    <div class="kpi"><span class="lab">Votações divididas sem ata</span><span class="n">${C.divSemAta} de ${C.divididas}</span><span class="exp">Votações com ao menos um voto contra.</span></div>
    <div class="kpi"><span class="lab">Atraso mais antigo</span><span class="n">${dt(D.atas[0].data)}</span><span class="exp">Sessão de 2025 ainda sem ata publicada.</span></div>
  </div>
  <div class="tablewrap"><table><thead><tr><th>Data</th><th>Sessão</th><th>Votações divididas nessa sessão</th></tr></thead><tbody>
  ${D.atas.map(a=>{const ds=D.divididas.filter(d=>d.data===a.data), s=SESS().find(x=>x.data===a.data); return `<tr><td class="num">${dt(a.data)}</td><td>${esc(a.num)}ª Sessão Ordinária de ${esc(a.ano)}${s&&s.painel_url?`<span class="src">${lk(s.painel_url,'painel da sessão')}${s.pauta_url?' · '+lk(s.pauta_url,'pauta'):''}</span>`:''}</td><td>${ds.length?ds.map(d=>`${esc(d.materia)} ${d.rejeitada?'<span class="pill red">Rejeitado</span>':''}`).join('<br>'):'<span class="em">nenhuma</span>'}</td></tr>`}).join('')}
  </tbody></table></div>`;
}
function metodo(){
  return `<section class="card" style="max-width:820px">
    <h2 style="margin-bottom:12px">Como calculamos</h2>
    <ul class="plain">
      <li><b>Custos:</b> folha de pagamento mês a mês do Portal da Transparência da Câmara (${esc(D.periodoFolha)}), somando salário bruto, 13º e férias. O assessor de cada vereador vem da biografia oficial no site da Câmara. Diárias de viagem do mesmo portal. A comparação com a legislatura passada usa os mesmos meses de 2021–2022.</li>
      <li><b>Encargos e benefícios:</b> o INSS que a Câmara paga sobre cada salário é estimado em 20% (alíquota patronal do INSS, Lei 8.212/1991, art. 22, I) e aparece com o ícone ≈ (estimado; a explicação abre ao passar o mouse ou tocar); o custo também é mostrado sem essa estimativa. Auxílio-alimentação, fundo de saúde e previdência própria aparecem nas despesas da Câmara como um todo, porque o portal não os separa por pessoa. Pelo que o portal mostra, o auxílio-alimentação é pago aos servidores.</li>
      <li><b>Limites:</b> o vínculo assessor ↔ vereador usa o assessor citado hoje na biografia oficial. Ex-assessores ainda não foram ligados aos gabinetes. Passagens aéreas não estão separadas por pessoa.</li>
      <li><b>Presença:</b> cada sessão em plenário desde jan/2025. Ausente é quem a ata cita como ausente e não votou na sessão; quem votou conta como presente. Licença vem do texto da ata; a separação entre falta justificada e sem justificativa está em conferência e, por enquanto, não é mostrada. Quando a ata não foi publicada, vale o voto: quem votou conta como presente; quem não votou fica de fora da conta (nem presença, nem falta) até a Câmara publicar a ata.</li>
      <li><b>Votos:</b> ${num(C.votacoes)} votações nominais lidas dos relatórios do painel eletrônico, sessão por sessão.</li>
      <li><b>Pedidos:</b> ${num(C.propsTotal)} proposições da API de dados abertos. Temas definidos por palavras-chave no texto da ementa (ex.: "roçada", "buraco", "lâmpada"). "Repetido" é o mesmo tema na mesma rua mais de uma vez.</li>
      <li><b>Propostas simbólicas:</b> cada proposta é classificada pelo tipo e pelo texto da ementa, com a mesma regra para os 13. Simbólicas: moções de aplauso, congratulação ou reconhecimento; moções de pesar; moções de apoio, apelo ou repúdio; projetos que dão nome a rua, praça ou prédio público; títulos de cidadão, medalhas e comendas; datas, semanas e eventos no calendário oficial. Ficam fora: utilidade pública de entidades (habilita a receber verba), projetos sobre regras e serviços, requerimentos e indicações. O percentual é simbólicas ÷ tudo o que o vereador protocolou desde jan/2025. Proposta com mais de um autor conta para cada um. Cada proposta tem link para a fonte.</li>
      <li><b>Classificação automática:</b> o ícone A marca o que o site calcula por regra, e não vem pronto da fonte: temas por palavra-chave, pedidos repetidos, votos "contra projetos da Prefeitura" (autoria que cita Executivo ou Prefeito) e presença inferida pelo painel em sessão sem ata. Pode haver erro de classificação.</li>
      <li><b>Votos na eleição:</b> relatório de totalização do TRE-SC, 1º turno de 2024.</li>
      <li><b>Fotos:</b> este protótipo não reproduz fotos. A foto oficial de cada vereador está no link "perfil oficial".</li>
    </ul>
    <h3 style="margin:18px 0 8px">Como conferir</h3>
    <ul class="plain">
      <li>Cada bloco tem, no canto, até quando vão os dados e um botão <b>fonte</b>: ao clicar ou tocar, ele mostra o link de cada fonte usada no bloco e a data em que o dado foi coletado. Onde a data não foi guardada, aparece "${esc(SEMDATA())}".</li>
      <li><b>Folha e diárias:</b> abra o link no Portal da Transparência da Câmara, escolha o mesmo mês (ou ano) e some a coluna de proventos das pessoas citadas.</li>
      <li><b>Votações e presença:</b> cada votação dividida tem o link do relatório do painel daquela sessão; as sessões com ata trazem o link da ata.</li>
      <li><b>Arquivos usados:</b> o registro público <a href="https://github.com/${esc(D.repo||'')}/blob/main/dados/fontes.json">dados/fontes.json</a> traz, para cada exportação manual, o portal, a data e o SHA-256 do arquivo: quem baixar o mesmo relatório pode conferir se é idêntico. Todos os números do site estão em <a href="data.json">data.json</a>.</li>
    </ul>
    <p class="note">Encontrou um erro? Veja <a href="#sobre">como pedir correção</a>. Todo número aqui pode ser conferido na fonte.</p>
  </section>`;
}


function sobre(){
  const corr=(D.correcoes||[]);
  return `<section class="hero"><h1>Quem faz</h1><p>Um projeto independente, feito por um morador da região de Indaial.</p></section>
  <div class="grid g2">
    <section class="card">
      <h3>Responsável</h3>
      <p style="margin:0 0 10px"><b>Guilherme Patrick Chimilouski Glatz</b><br>Morador da região, profissional da área de dados.</p>
      <div class="receipt">
        <div class="line"><span>Contato e correções<small>contato@quempagaindaial.com.br</small></span><span class="v"><a href="mailto:contato@quempagaindaial.com.br">escrever</a></span></div>
        ${D.repo?`<div class="line"><span>Código e dados abertos<small>github.com/${esc(D.repo)}</small></span><span class="v"><a href="https://github.com/${esc(D.repo)}">abrir</a></span></div>`:''}
      </div>
      
    </section>
    <section class="card">
      <h3>Por que existe</h3>
      <ul class="plain">
        <li>Os dados da Câmara são públicos, mas estão espalhados em PDFs, atas e consultas difíceis. Aqui eles ficam num lugar só.</li>
        <li>O site não dá nota, não faz campanha e não apoia partido ou candidato. Mostra números e de onde eles vêm.</li>
        <li>Não recebe dinheiro de político, partido, empresa ou da Câmara. O custo direto é só o domínio; os custos indiretos (ferramentas, internet, energia e computador) também são bancados pelo responsável. Veja <a href="#quem-paga">Quem paga o Quem paga?</a></li>
      </ul>
    </section>
  </div>
  <section class="card">
    <h3>Encontrou um erro?</h3>
    <ul class="plain">
      <li>Escreva para <b>contato@quempagaindaial.com.br</b> dizendo qual número está errado e, se possível, a fonte correta.</li>
      <li>Vereadores, assessores e a própria Câmara podem pedir correção ou enviar esclarecimentos. Esclarecimentos com fonte oficial são publicados junto ao dado.</li>
      <li>Correções são feitas em até 2 dias úteis e ficam registradas abaixo, com data.</li>
    </ul>
  </section>
  <section class="card">
    <h3>Registro de correções</h3>
    ${corr.length?`<div class="kv">${corr.map(c=>`<span class="k">${esc(c.texto)}</span><span class="v">${esc(c.data)}</span>`).join('')}</div>`:'<p class="note">Nenhuma correção até agora.</p>'}
  </section>`;
}


function quemPaga(){
  return `<section class="hero"><h1>Quem paga o Quem paga?</h1><p>Um site que pergunta quem paga a conta precisa responder a mesma pergunta sobre si.</p></section>
  <div class="grid g2">
    <section class="card">
      <h3>Quanto custa manter o site</h3>
      <div class="receipt">
        <div class="line"><span>Por mês<small>estimativa</small></span><span class="v">R$ 339</span></div>
        <div class="total"><span>Por ano</span><span class="v">R$ 4.070</span></div>
      </div>
      <p class="note">Estimativa que soma o domínio e os custos indiretos de manter o projeto funcionando (ferramentas, internet, energia e equipamento). O tempo de trabalho não entra na conta.</p>
    </section>
    <section class="card">
      <h3>Quem banca hoje</h3>
      <ul class="plain">
        <li>O responsável, <b>Guilherme Patrick Chimilouski Glatz</b>, do próprio bolso.</li>
        <li>Até agora, o site <b>não recebeu nenhum apoio</b> em dinheiro, de ninguém.</li>
        <li>Se um dia receber, esta página passa a mostrar quanto entrou, de quantas pessoas e para onde foi cada real.</li>
      </ul>
      ${(window.QP_APOIO&&QP_APOIO.ativo&&urlOk(QP_APOIO.url))?`<p style="margin:14px 0 0"><a href="${esc(QP_APOIO.url)}" style="display:inline-block;background:#ff4d5a;color:#0f1013;font-weight:700;text-decoration:none;padding:12px 18px;border-radius:12px" target="_blank" rel="noopener">Apoiar no Apoia.se</a></p>`:''}
    </section>
  </div>
  <section class="card">
    <h3>Quem nunca paga</h3>
    <p style="margin:0 0 10px">O site não aceita dinheiro, nem como apoio nem como patrocínio, de:</p>
    <ul class="plain">
      <li>Empresa que aparece como fornecedora da Prefeitura ou da Câmara de Indaial.</li>
      <li>Político, partido, pré-candidato ou assessor parlamentar.</li>
      <li>Servidor comissionado ou qualquer pessoa ligada à gestão da Prefeitura ou da Câmara.</li>
    </ul>
    <p class="note">A regra vale também no período eleitoral de 2028. Se alguém desses grupos fizer um apoio, o valor é devolvido e o caso fica registrado aqui.</p>
  </section>
  <section class="card">
    <h3>O que um apoio não compra</h3>
    <ul class="plain">
      <li>Apoio não escolhe o que o site publica, nem quem aparece nele.</li>
      <li>Apoio não muda número, não apaga dado e não acelera correção. Correções seguem a mesma regra para todos: com fonte oficial, em até 2 dias úteis (veja <a href="#sobre">Quem faz</a>).</li>
    </ul>
  </section>
  <section class="card">
    <h3>Registro de apoios</h3>
    <p class="note">Nenhum apoio recebido até agora.</p>
  </section>`;
}


let VZ=null,VZA=null,VZM='h',VZS='Indaial';
const MESV=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];
const vzAnos=()=>Object.keys((VZ&&VZ.anos)||{}).sort();
const vzComp=()=>{const a=vzAnos().filter(a=>Object.values(VZ.anos[a]).every(c=>c.p==6));return a[a.length-1]||vzAnos().slice(-1)[0]};
const leg=c=>{const f=c.f.find(x=>/^Legislativa/.test(x[0]));return f?f[1]:0};
const vzPer=a=>{const p=Math.min(...Object.values(VZ.anos[a]).map(c=>c.p));return p==6?'':` (até ${MESV[2*p-1]})`};
const vzAte=()=>{const a=vzAnos().slice(-1)[0]; if(!a) return '–'; const p=Math.min(...Object.values(VZ.anos[a]).map(c=>c.p)); return `${MESV[2*p-1]}/${a} (SICONFI, ${p}º bimestre)`};
const vzFonte=()=>meta(vzAte(),`<span class="src">${lk('https://siconfi.tesouro.gov.br/','SICONFI/Tesouro Nacional (RREO, Anexo 2)')} · ${VZ.atualizado?'coletado em '+esc(VZ.atualizado):esc(SEMDATA())}</span>`);
function vzBar(a,m,sel){
  const pm=Math.min(...Object.values(VZ.anos[a]).map(c=>c.p));
  const cs=Object.entries(VZ.anos[a]).map(([n,c])=>[n,m=='h'?leg(c)/c.pop:leg(c),c]).sort((x,y)=>y[1]-x[1]),mx=Math.max(...cs.map(x=>x[1]),1);
  return `<div class="hb">${cs.map(([n,v,c])=>`<a data-c="${esc(n)}" class="${n=='Indaial'?'eu':''} ${n==sel?'sel':''}"><span>${esc(n)}${c.p!=pm?`<span class="em">até ${MESV[2*c.p-1]}</span>`:''}</span><span class="t"><i style="width:${(100*v/mx).toFixed(1)}%"></i></span><b>${m=='h'?brl(v,0):mil(v)}</b></a>`).join('')}</div>`;
}
function vzSerie(n){
  const as=vzAnos().filter(a=>VZ.anos[a][n]), vs=as.map(a=>leg(VZ.anos[a][n])), mx=Math.max(...vs,1);
  return `<div class="vzc">${as.map((a,i)=>`<div title="${mil(vs[i])}"><s>${mil(vs[i]).replace('R$ ','')}</s><i class="${VZ.anos[a][n].p==6?'':'g'}" style="height:${(100*vs[i]/mx).toFixed(0)}%"></i><u>${esc(a)}</u></div>`).join('')}</div>`;
}
function camViz(){
  if(!VZ||!vzAnos().length) return `<section class="hero"><h1>Câmaras vizinhas</h1></section><section class="card"><p class="note">Os dados de comparação ainda não foram carregados.</p></section>`;
  if(!VZA) VZA=vzComp();
  const a=VZA, I=VZ.anos[a]['Indaial'], rk=Object.entries(VZ.anos[a]).map(([n,c])=>[n,leg(c)/c.pop]).sort((x,y)=>y[1]-x[1]).findIndex(x=>x[0]=='Indaial')+1, tot=Object.keys(VZ.anos[a]).length;
  const S=VZ.anos[a][VZS]||I, subs=(S.f.find(x=>/^Legislativa/.test(x[0]))||[0,0,[]])[2];
  return `<section class="hero"><h1>Quanto custa a Câmara, <span>comparada às vizinhas</span></h1><p>Despesa da função Legislativa (Câmara de Vereadores) de cada município, no relatório enviado ao Tesouro Nacional. Clique numa cidade para ver a evolução dela.</p></section>
  <div class="kpis"><div class="kpi"><span class="lab">Câmara de Indaial em ${esc(a)}${vzPer(a)}</span><span class="n">${mil(leg(I))}</span><span class="exp">${brl(leg(I)/I.pop,0)} por habitante</span></div>
  <div class="kpi"><span class="lab">Posição por habitante</span><span class="n">${rk}º de ${tot}</span><span class="exp">1º é a Câmara que mais custa por morador</span></div>
  <div class="kpi"><span class="lab">Parte do orçamento municipal</span><span class="n">${(100*leg(I)/I.tot).toFixed(1).replace('.',',')}%</span><span class="exp">de tudo o que o município gastou</span></div></div>
  <section class="card" style="margin-top:16px"><div>${vzAnos().map(x=>`<span class="seg"><button data-a="${esc(x)}" class="${x==a?'on':''}">${esc(x)}${vzPer(x)}</button></span>`).join('')}</div>
  <div class="seg"><button data-m="t" class="${VZM=='t'?'on':''}">Total</button><button data-m="h" class="${VZM=='h'?'on':''}">Por habitante</button></div>
  <h3 style="margin-top:14px">Custo da Câmara em ${esc(a)}${vzPer(a)}${VZM=='h'?', por habitante':''}</h3>${vzBar(a,VZM,VZS)}</section>
  <section class="card" style="margin-top:16px"><h3>${esc(VZS)}: custo da Câmara ano a ano</h3><p class="note" style="margin-top:0">Barra cinza: ano em andamento. ${VZS!='Indaial'?'<a href="#vizinhos" data-c="Indaial">Voltar para Indaial</a>':''}</p>${vzSerie(VZS)}
  ${subs&&subs.length?`<p class="note">Em ${esc(a)}: ${subs.map(s=>esc(s[0])+' '+mil(s[1])).join(' · ')}. População: ${S.pop.toLocaleString('pt-BR')}.</p>`:''}</section>
  <p class="note">Fonte: SICONFI/Tesouro Nacional, RREO Anexo 2, função 01 Legislativa, despesa liquidada. Inclui salários de vereadores e servidores, diárias, contratos e manutenção da Câmara. Timbó envia a versão simplificada do relatório.</p>${vzFonte()}`;
}
function wireViz(){
  const app=document.getElementById('app');
  app.querySelectorAll('[data-a]').forEach(b=>b.addEventListener('click',()=>{VZA=b.dataset.a;app.innerHTML=camViz();wireViz()}));
  app.querySelectorAll('[data-m]').forEach(b=>b.addEventListener('click',()=>{VZM=b.dataset.m;app.innerHTML=camViz();wireViz()}));
  app.querySelectorAll('[data-c]').forEach(b=>b.addEventListener('click',e=>{e.preventDefault();VZS=b.dataset.c;app.innerHTML=camViz();wireViz()}));
}
function vzTeaser(){
  if(!VZ||!vzAnos().length) return '';
  const a=vzComp();
  return `<section class="card" style="margin-top:22px"><h3>A Câmara de Indaial e as vizinhas</h3><p class="note" style="margin-top:0">Custo de cada Câmara por habitante em ${esc(a)}. Clique para comparar por total, por ano e ver a evolução.</p>${vzBar(a,'h','')}${vzFonte()}<p style="margin-top:14px"><a class="btn" href="#vizinhos" style="display:inline-block;padding:10px 16px;border:1px solid var(--accent);border-radius:10px;color:var(--accent);font-weight:700;text-decoration:none">Abrir a comparação completa ›</a></p></section>`;
}
function route(){
  const h=location.hash.slice(1)||'inicio', app=document.getElementById('app'); let tab=h, after=null;
  if(h.startsWith('v-')){ const v=V.find(x=>'v-'+x.slug===h); app.innerHTML=v?vereador(v):home(); tab='vereadores'; if(v) after=()=>wireProps(v); }
  else if(h==='rankings'){ app.innerHTML=rankings(); after=wireRank; }
  else if(h==='vereadores'){ app.innerHTML=`<section class="hero"><h1>Os 13 vereadores</h1><p>Mandato 2025–2028.</p>${meta(ATE.folha()+' · '+ATE.votacoes()+' · '+ATE.props(),FT.folha(),FT.diarias(Object.keys(C.diarias)),FT.presenca(),FT.votacoes(),FT.props())}</section>`+vcards(); }
  else if(h==='pedidos') app.innerHTML=pedidos();
  else if(h==='votacoes'){ app.innerHTML=votacoes(); after=wireVot; }
  else if(h==='atas') app.innerHTML=atas();
  else if(h==='vizinhos'){ app.innerHTML=camViz(); after=wireViz; }
  else if(h==='metodo') app.innerHTML=metodo();
  else if(h==='sobre') app.innerHTML=sobre();
  else if(h==='quem-paga') app.innerHTML=quemPaga();
  else { app.innerHTML=home()+vzTeaser(); tab='inicio'; after=()=>{wireRank();document.querySelectorAll('#app .hb a').forEach(x=>x.addEventListener('click',()=>{location.hash='vizinhos'}))}; }
  document.querySelectorAll('nav.tabs a').forEach(a=>{ if(a.getAttribute('href')==='#'+tab) a.setAttribute('aria-current','page'); else a.removeAttribute('aria-current'); });
  if(after) after();
  labelTables();
  window.scrollTo(0,0);
}
function labelTables(){ document.querySelectorAll('.tablewrap table').forEach(tb=>{ const h=[...tb.querySelectorAll('thead th')].map(th=>th.textContent.trim()); tb.querySelectorAll('tbody tr').forEach(tr=>[...tr.children].forEach((td,i)=>{ if(h[i]&&!td.hasAttribute('colspan')) td.setAttribute('data-label',h[i]); })); }); }
window.addEventListener('hashchange',route);
fetch('vizinhos.json',{cache:'no-cache'}).then(r=>r.ok?r.json():null).then(j=>{VZ=j;if(D)route()}).catch(()=>{});
fetch('data.json',{cache:'no-cache'}).then(r=>{ if(!r.ok) throw new Error(r.status); return r.json(); }).then(j=>{ D=j; C=D.camara; V=D.vereadores; P=D.pedidos; document.getElementById('ultexec').textContent='Última execução da coleta: '+D.atualizado+'.'; route(); })
  .catch(()=>{ document.getElementById('app').innerHTML='<section class="card"><h2>Não foi possível carregar os dados</h2><p class="note">Tente recarregar a página. Se continuar, escreva para contato@quempagaindaial.com.br.</p></section>'; });

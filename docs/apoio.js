/* Quem paga, Indaial? — pop-up de apoio de leitores.
   Só aparece quando APOIO_URL estiver preenchido E a data de hoje for igual ou posterior a INICIO.
   Para cada visitante aparece no máximo uma vez a cada 7 dias. */
(function(){
  var APOIO_URL = '';            /* link da campanha no Apoia.se (preencher quando existir) */
  var INICIO = '2027-03-02';     /* primeiro dia em que o pop-up pode aparecer */
  var INTERVALO_DIAS = 7;
  var hoje = new Date(), d = hoje.getFullYear()+'-'+String(hoje.getMonth()+1).padStart(2,'0')+'-'+String(hoje.getDate()).padStart(2,'0');
  var ativo = !!APOIO_URL && d >= INICIO;
  window.QP_APOIO = {url: APOIO_URL, ativo: ativo};
  if(!ativo) return;
  var CHAVE = 'qp_apoio_visto';
  try { var ult = +localStorage.getItem(CHAVE) || 0; if(Date.now() - ult < INTERVALO_DIAS*864e5) return; } catch(e) {}
  function fechar(){ var o=document.getElementById('qp-apoio'); if(o) o.remove(); document.removeEventListener('keydown', esc); }
  function esc(e){ if(e.key==='Escape') fechar(); }
  function abrir(){
    try { localStorage.setItem(CHAVE, String(Date.now())); } catch(e) {}
    var raiz = location.pathname.indexOf('/prefeitura') === 0 ? '../' : '';
    var o = document.createElement('div');
    o.id = 'qp-apoio';
    o.setAttribute('role','dialog'); o.setAttribute('aria-modal','true'); o.setAttribute('aria-labelledby','qp-apoio-t');
    o.innerHTML = '<style>#qp-apoio{position:fixed;inset:0;z-index:9999;display:flex;align-items:flex-end;justify-content:center;background:rgba(0,0,0,.55);padding:16px}'+
      '@media(min-width:640px){#qp-apoio{align-items:center}}'+
      '#qp-apoio .bx{background:#17181d;color:#eee;border:1px solid #2a2c33;border-radius:18px;max-width:440px;width:100%;padding:22px 22px 18px;font:15px/1.5 "IBM Plex Sans",system-ui,sans-serif;box-shadow:0 20px 60px rgba(0,0,0,.5)}'+
      '#qp-apoio h2{font:900 22px/1.15 Archivo,"Arial Black",sans-serif;margin:0 0 8px;color:#fff}#qp-apoio h2 span{color:#ff4d5a}'+
      '#qp-apoio p{margin:0 0 12px;color:#c9cad1}#qp-apoio small{color:#8d8f99;font-size:13px}'+
      '#qp-apoio .bt{display:flex;gap:10px;margin-top:14px;flex-wrap:wrap}#qp-apoio a.ok{flex:1;min-width:180px;text-align:center;background:#ff4d5a;color:#0f1013;font-weight:700;text-decoration:none;padding:12px 16px;border-radius:12px}'+
      '#qp-apoio button{flex:0 0 auto;background:transparent;color:#c9cad1;border:1px solid #3a3c44;border-radius:12px;padding:12px 16px;font:inherit;cursor:pointer}'+
      '#qp-apoio a.lk{color:#ff8a93;display:inline;padding:0;margin:0;border:0;background:none}</style>'+
      '<div class="bx"><h2 id="qp-apoio-t">Quem paga o <span>Quem paga?</span></h2>'+
      '<p>Este site é feito por um morador, sem dinheiro de político, partido, empresa ou governo. Se ele é útil para você, ajude a mantê-lo no ar.</p>'+
      '<small>Cada real que entrar aparece na página <a class="lk" href="'+raiz+'#quem-paga">Quem paga o Quem paga?</a>. Fornecedores da Prefeitura e da Câmara, políticos, partidos e comissionados não podem apoiar.</small>'+
      '<div class="bt"><a class="ok" href="'+APOIO_URL+'" target="_blank" rel="noopener">Apoiar no Apoia.se</a><button type="button">Agora não</button></div></div>';
    o.addEventListener('click', function(e){ if(e.target===o) fechar(); });
    o.querySelector('button').addEventListener('click', fechar);
    o.querySelector('a.lk').addEventListener('click', fechar);
    document.body.appendChild(o);
    document.addEventListener('keydown', esc);
  }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function(){ setTimeout(abrir, 6000); });
  else setTimeout(abrir, 6000);
})();

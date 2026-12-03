/* Rastreabilidade discreta (Câmara, Prefeitura e páginas de vereador).
   - Botão "fonte" (.fx-b): um por bloco; ao clicar ou tocar, abre ao lado a fonte e a data da coleta (.fx-p).
   - Selos (.selo, ícone ≈ "estimado" e A "classificação automática"): a explicação (data-tip) aparece ao passar
     o mouse, ao focar pelo teclado ou ao tocar. O texto completo também está no aria-label do botão.
   Esc fecha; clicar fora fecha. Sem JavaScript inline: funciona com script-src 'self'. */
(() => {
  const M = 8;
  // Posiciona o elemento (position:fixed) junto do botão, sem sair da tela.
  function pos(el, b) {
    const r = b.getBoundingClientRect(), w = el.offsetWidth, h = el.offsetHeight;
    const vw = document.documentElement.clientWidth, vh = window.innerHeight;
    const x = Math.min(Math.max(M, r.left + r.width / 2 - w / 2), vw - w - M);
    let y = r.bottom + 6;
    if (y + h > vh - M && r.top - h - 6 > M) y = r.top - h - 6;
    el.style.left = x + 'px';
    el.style.top = y + 'px';
  }

  let tip = null, alvo = null, fixo = false;
  function mostrar(b, pin) {
    if (!tip) {
      tip = document.createElement('div');
      tip.id = 'qp-tip';
      tip.setAttribute('role', 'tooltip');
      tip.hidden = true;
      document.body.appendChild(tip);
    }
    alvo = b; fixo = pin;
    tip.textContent = b.dataset.tip || '';
    tip.hidden = false;
    pos(tip, b);
  }
  function esconder() { if (tip) tip.hidden = true; alvo = null; fixo = false; }

  let aberto = null;
  const painel = b => b && b.nextElementSibling;
  function abrir(b) {
    fechar();
    const p = painel(b);
    if (!p) return;
    p.hidden = false;
    b.setAttribute('aria-expanded', 'true');
    aberto = b;
    pos(p, b);
  }
  function fechar() {
    if (!aberto) return;
    const p = painel(aberto);
    if (p) p.hidden = true;
    aberto.setAttribute('aria-expanded', 'false');
    aberto = null;
  }

  document.addEventListener('click', e => {
    const s = e.target.closest('.selo');
    if (s) { e.preventDefault(); if (alvo === s && fixo) esconder(); else mostrar(s, true); return; }
    const f = e.target.closest('.fx-b');
    if (f) { e.preventDefault(); esconder(); if (aberto === f) fechar(); else abrir(f); return; }
    if (!e.target.closest('.fx-p')) fechar();
    if (fixo) esconder();
  });
  document.addEventListener('mouseover', e => {
    const s = e.target.closest && e.target.closest('.selo');
    if (s && !fixo) mostrar(s, false);
  });
  document.addEventListener('mouseout', e => {
    const s = e.target.closest && e.target.closest('.selo');
    if (s && !fixo && !s.contains(e.relatedTarget)) esconder();
  });
  document.addEventListener('focusin', e => {
    const t = e.target;
    if (t.matches && t.matches('.selo')) mostrar(t, false);
    else if (alvo && !fixo) esconder();
    if (aberto && t !== aberto && !(painel(aberto) && painel(aberto).contains(t))) fechar();
  });
  document.addEventListener('focusout', e => {
    if (e.target.matches && e.target.matches('.selo') && !fixo) esconder();
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (aberto) { const b = aberto; fechar(); b.focus(); }
    esconder();
  });
  const seguir = () => {
    if (aberto) { if (aberto.isConnected) pos(painel(aberto), aberto); else aberto = null; }
    if (alvo) { if (alvo.isConnected) pos(tip, alvo); else esconder(); }
  };
  window.addEventListener('scroll', seguir, { passive: true });
  window.addEventListener('resize', seguir);
  window.addEventListener('hashchange', () => { fechar(); esconder(); });
})();

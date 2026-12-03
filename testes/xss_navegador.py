"""Teste de XSS no navegador (local, manual; precisa do Google Chrome ou do Edge instalado).

Cria uma cópia temporária de docs/ com dados maliciosos e abre as páginas em um Chrome sem janela:
  - <img src=x onerror=alert(1)> (e uma variante que marca o <body>) numa ementa de votação, num nome de credor,
    no objeto de uma contratação sem licitação, no partido, na função e numa rua;
  - links javascript: e com "><img ...> no lugar de fonte_url, proposicao_url, perfil oficial e link do PNCP.
Um script de teste (mesma origem, permitido pela CSP) navega pelas abas e pelos detalhes. No fim confere que:
  - nenhum payload executou (o <body> não ganhou o atributo data-xss);
  - não existe <img> vinda dos dados nem href="javascript:" na página;
  - o payload aparece como TEXTO (escapado).
Roda duas vezes: com a CSP e sem ela (prova que o escape sozinho já basta).

Uso: python -m testes.xss_navegador            (nada é gravado em docs/: tudo vai para uma pasta temporária)
Também roda no workflow guarda (o ubuntu-latest já traz o Chrome). Fica fora de testes.test_coletor porque
precisa de navegador, e o ATUALIZAR_DIARIO.bat não depende dele.
"""
import functools
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from coletor import comum, paginas

RAIZ = Path(__file__).resolve().parents[1]
ALERTA = "<img src=x onerror=alert(1)>"
MARCA = "<img src=x onerror=\"document.body.setAttribute('data-xss','1')\">"
PAYLOAD = ALERTA + " " + MARCA
LINK_JS = "javascript:document.body.setAttribute('data-xss','link')"
LINK_QUEBRA = "\"><img src=x onerror=\"document.body.setAttribute('data-xss','href')\">"

NAVEGADORES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
               "/usr/bin/google-chrome", "/usr/bin/chromium"]

# Script de teste: percorre as telas e guarda o texto de cada uma num <pre id="xss-log">.
DRIVER_CAMARA = """
window.alert=()=>document.body.setAttribute('data-xss','alert');
(async()=>{const espera=ms=>new Promise(r=>setTimeout(r,ms));const log=[];
 for(let i=0;i<100&&!(window.D&&document.querySelector('#app section'));i++) await espera(100);
 for(const h of %s){location.hash=h;await espera(400);log.push(h+' :: '+document.getElementById('app').innerHTML)}
 const p=document.createElement('pre');p.id='xss-log';p.textContent=log.join('\\n');document.body.appendChild(p);
 document.body.setAttribute('data-fim','1')})();
"""
DRIVER_PREF = """
window.alert=()=>document.body.setAttribute('data-xss','alert');
(async()=>{const espera=ms=>new Promise(r=>setTimeout(r,ms));const log=[];
 for(let i=0;i<100&&!document.querySelector('#app .cps');i++) await espera(100);
 log.push('inicio :: '+app.innerHTML);
 const linha=document.querySelector('tr[data-go^="f"]'); if(linha){linha.click(); await espera(1500); log.push('credor :: '+app.innerHTML)}
 for(const h of ['sl-emerg','sl-disp','sl-inex','todas']){await go(h);await espera(800);log.push(h+' :: '+app.innerHTML)}
 const p=document.createElement('pre');p.id='xss-log';p.textContent=log.join('\\n');document.body.appendChild(p);
 document.body.setAttribute('data-fim','1')})();
"""


def _ler(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _gravar(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")


def envenenar(site):
    """Coloca os payloads nos JSON da cópia. Devolve o slug do vereador alterado."""
    d = _ler(site / "data.json")
    v = d["vereadores"][0]
    v["partido"], v["funcao"], v["perfil"] = PAYLOAD, PAYLOAD, LINK_JS
    contra = set(v.get("contra") or [0])
    i = sorted(contra)[0] if contra else 0
    d["divididas"][i]["ementa"] = PAYLOAD
    d["divididas"][i]["fonte_url"] = LINK_JS
    d["divididas"][i]["proposicao_url"] = LINK_QUEBRA
    for dv in d["divididas"][:5]:
        dv["materia"] = dv["materia"] + " " + PAYLOAD
    d["pedidos"]["top"][0]["rua"] = PAYLOAD
    d["pedidos"]["top"][0]["fontes"] = [{"fonte_url": LINK_JS}, {"fonte_url": LINK_QUEBRA}]
    for s in d["sessoes"][-3:]:
        s["painel_url"], s["ata_url"], s["pauta_url"] = LINK_JS, LINK_QUEBRA, LINK_JS
    d["periodoFolha"] = d["periodoFolha"] + " " + PAYLOAD
    _gravar(site / "data.json", d)

    for pasta in sorted((site / "prefeitura" / "dd").iterdir()):
        ix = pasta / "index.json"
        if not ix.exists():
            continue
        I = _ler(ix)
        fid = I["f"][0][0]
        I["f"][0][1] = PAYLOAD                       # nome de credor (top 10 e linha clicável)
        if I.get("sl") and I["sl"].get("lista"):
            for x in I["sl"]["lista"][:3]:
                x["obj"], x["link"] = PAYLOAD, LINK_JS
        _gravar(ix, I)
        sl = pasta / "sl.json"
        if sl.exists():
            S = _ler(sl)
            for x in (S.get("lista") or [])[:3]:
                x["obj"], x["link"] = PAYLOAD, LINK_JS
            _gravar(sl, S)
        # detalhe do credor: mesmo cálculo de arquivo que o prefeitura.js
        shard = pasta / f"s{sum(ord(c) for c in fid) % 10}.json"
        if shard.exists():
            sh = _ler(shard)
            if fid in sh:
                sh[fid]["t"] = PAYLOAD
                if sh[fid].get("rows"):
                    sh[fid]["rows"][0][1] = PAYLOAD
                _gravar(shard, sh)
    return v["slug"]


def preparar(destino, com_csp):
    site = destino / "docs"
    shutil.copytree(RAIZ / "docs", site)
    slug = envenenar(site)
    # páginas estáticas de vereador geradas a partir do data.json envenenado (na cópia, nunca em docs/)
    antigo = comum.SITE
    comum.SITE = site
    try:
        paginas.gerar()
    finally:
        comum.SITE = antigo
    hashes = ["#inicio", "#rankings", "#vereadores", f"#v-{slug}", "#pedidos", "#votacoes", "#atas", "#vizinhos"]
    (site / "xss_driver.js").write_text(DRIVER_CAMARA % json.dumps(hashes), encoding="utf-8")
    (site / "prefeitura" / "xss_driver.js").write_text(DRIVER_PREF, encoding="utf-8")
    for html, drv in ((site / "index.html", "xss_driver.js"), (site / "prefeitura" / "index.html", "xss_driver.js")):
        t = html.read_text(encoding="utf-8")
        if not com_csp:
            t, n = re.subn(r'<meta http-equiv="Content-Security-Policy"[^>]*>', "", t)
            assert n == 1, "CSP não encontrada"
        t = t.replace("</body>", f'<script src="{drv}"></script></body>')
        html.write_text(t, encoding="utf-8")
    return site, slug


def servir(site):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()

    class H(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript",
                          ".json": "application/json", ".woff2": "font/woff2"}

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", porta), functools.partial(H, directory=str(site)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{porta}"


def dom(nav, url, perfil):
    try:
        return _dom(nav, url, perfil)
    except subprocess.TimeoutExpired:
        raise AssertionError(f"{url}: o navegador travou (um alert() de payload pode ter aberto)") from None


def _dom(nav, url, perfil):
    r = subprocess.run([nav, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={perfil}",
                        "--virtual-time-budget=30000", "--dump-dom", url],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    return r.stdout


def conferir(html, onde):
    body = re.search(r"<body[^>]*>", html)
    assert body, f"{onde}: página não carregou"
    assert "data-xss" not in body.group(0), f"{onde}: PAYLOAD EXECUTOU ({body.group(0)})"
    assert 'data-fim="1"' in body.group(0) or "/vereador/" in onde, f"{onde}: o roteiro de teste não terminou"
    # O <pre id="xss-log"> guarda o innerHTML de cada tela como texto; no DOM exportado ele aparece escapado
    # mais uma vez. Lá dentro: "&amp;lt;img" = payload exibido como texto (certo); "&lt;img" = virou elemento.
    m = re.search(r'<pre id="xss-log">(.*?)</pre>', html, re.S)
    log, resto = (m.group(1), html[:m.start()] + html[m.end():]) if m else ("", html)
    for parte, nome in ((resto, "página"), (log, "telas percorridas")):
        # no log, um <img> de verdade aparece como &lt;img src="x" onerror=... (aspas cruas, sem &amp;)
        bruto_img = r"<img[^>]*onerror" if parte is resto else r"&lt;img\s[^&]*onerror"
        bruto_js = r"href=[\"']?\s*javascript:" if parte is resto else r"href=[\"']\s*javascript:"
        assert not re.search(bruto_img, parte, re.I), f"{onde} ({nome}): <img onerror> virou elemento"
        assert not re.search(bruto_js, parte, re.I), f"{onde} ({nome}): href javascript: na página"
    texto = "&lt;img src=x onerror=alert(1)&gt;" in resto or "&amp;lt;img src=x onerror=alert(1)&amp;gt;" in log
    assert texto, f"{onde}: payload não apareceu como texto"
    return log.count("&amp;lt;img src=x onerror=alert(1)&amp;gt;") + resto.count("&lt;img src=x onerror=alert(1)&gt;")


def main():
    nav = next((n for n in NAVEGADORES if os.path.exists(n)), None)
    if not nav:
        sys.exit("Chrome/Edge não encontrado.")
    for com_csp in (True, False):
        with tempfile.TemporaryDirectory() as tmp:
            site, slug = preparar(Path(tmp), com_csp)
            srv, base = servir(site)
            try:
                rot = "com CSP" if com_csp else "SEM CSP (só o escape)"
                for caminho in ("/", "/prefeitura/", f"/vereador/{slug}/"):
                    html = dom(nav, base + caminho, Path(tmp) / "perfil")
                    n = conferir(html, caminho)
                    print(f"ok {rot}: {caminho} (payload exibido {n} vezes como texto; nada executou)")
            finally:
                srv.shutdown()


if __name__ == "__main__":
    main()

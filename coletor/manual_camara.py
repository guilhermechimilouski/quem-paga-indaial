"""Votações e atas da Câmara baixadas à mão (o site pede verificação anti-robô para o coletor).

Procura na pasta Downloads, só arquivos baixados desde a última leitura (mínimo 2 dias):
  - PDFs de votação (votacao_print_pdf.php): texto com "RELATÓRIO DE VOTAÇÕES"
  - páginas de ata salvas no Chrome (.html/.htm, ou .mhtml): título "Ata da Nª Sessão Ordinária de AAAA"
Grava no mesmo banco do coletor e gera PENDENTES_CAMARA.html com os links do que ainda falta.

PDFs que não são da Câmara: só a 1ª página é lida (e PDFs acima de 5 MB nem são abertos).
Depois de olhados uma vez, ficam marcados em importados.txt e não são relidos.
"""
import hashlib
import os
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from .comum import DADOS, RAIZ

DOWNLOADS = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Downloads"
GUARDA = RAIZ / "entrada" / "camara"
FEITOS = GUARDA / "importados.txt"
ULTIMA = GUARDA / "ultima_leitura.txt"
PENDENTES = RAIZ / "PENDENTES_CAMARA.html"
RE_TITULO_ATA = re.compile(r"Ata da\s+(\d+)\s*[ªºa]\s*Sess[ãa]o Ordin[áa]ria de\s+(20\d{2})", re.I)
RE_VOTACAO = re.compile(r"RELAT[ÓO]RIO DE VOTA[ÇC][ÕO]ES", re.I)
TAMANHO_MAX_PDF = 5_000_000


def _assinatura(p):
    st = p.stat()
    return hashlib.sha1(f"{p.name}|{st.st_size}|{st.st_mtime:.0f}".encode()).hexdigest()


def _limite():
    """Desde a última leitura (menos 1 dia de folga), nunca menos que 2 dias; sem registro, 45 dias.
    Assim, se o PC ficar dias desligado, nada baixado nesse meio tempo é ignorado."""
    agora = datetime.now().timestamp()
    try:
        ultima = float(ULTIMA.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return agora - 45 * 86400
    return min(agora - 2 * 86400, ultima - 86400)


def _recentes(exts, nome=None):
    limite = _limite()
    if not DOWNLOADS.exists():
        return []
    saida = []
    for p in DOWNLOADS.iterdir():
        try:
            if (p.is_file() and p.suffix.lower() in exts and (nome is None or nome in p.name.lower())
                    and p.stat().st_mtime >= limite):
                saida.append(p)
        except OSError:
            continue
    return saida


def _parece_votacao(p):
    """Olha só a 1ª página: é relatório de votação da Câmara?"""
    import pdfplumber
    try:
        if p.stat().st_size > TAMANHO_MAX_PDF:
            return False
        with pdfplumber.open(p) as pdf:
            if not pdf.pages:
                return False
            return bool(RE_VOTACAO.search(pdf.pages[0].extract_text() or ""))
    except Exception:
        return False


def _gravar_votacoes(con, data_sessao, vts):
    for v in vts:
        vid = con.execute("""INSERT INTO votacoes (sessao_data, materia, ementa, autoria, data_votacao, destino, resultado, tipo_votacao)
            VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(sessao_data, materia, data_votacao, destino) DO UPDATE SET
            ementa=excluded.ementa, autoria=excluded.autoria, resultado=excluded.resultado, tipo_votacao=excluded.tipo_votacao
            RETURNING id""", (data_sessao, v["materia"], v["ementa"], v["autoria"], v["data_votacao"], v["destino"],
                              v["resultado"], v["tipo_votacao"])).fetchone()[0]
        con.executemany("INSERT OR REPLACE INTO votos VALUES (?,?,?)", [(vid, n, x) for n, x in v["votos"]])
    con.execute("UPDATE sessoes SET votacao_coletada=1, qtd_votacoes=? WHERE data=?", (len(vts), data_sessao))


def importar_votacoes(con, feitos):
    from .coletar import PLENARIO, ler_votacao, texto_pdf
    n = 0
    for p in _recentes({".pdf"}):
        try:
            ass = _assinatura(p)
        except OSError:
            continue
        if ass in feitos:
            continue
        if not _parece_votacao(p):
            feitos.add(ass)  # não é da Câmara: não olha de novo
            continue
        try:
            txt = texto_pdf(p.read_bytes())
        except Exception:
            continue
        if not RE_VOTACAO.search(txt):
            feitos.add(ass)
            continue
        vts = ler_votacao(txt)
        datas = [v["data_votacao"] for v in vts if v["data_votacao"]]
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", datas[0]) if datas else None
        if not m:
            print(f"  Votação manual: {p.name} sem data de votação, ignorado")
            continue
        dia = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        ses = con.execute("SELECT data, titulo FROM sessoes WHERE substr(data,1,10)=? AND tipo IN (?,?)", (dia, *PLENARIO)).fetchone()
        if not ses:
            print(f"  Votação manual: {p.name} é de {dia}, mas não há sessão plenária nessa data; ignorado")
            continue
        _gravar_votacoes(con, ses[0], vts)
        GUARDA.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, GUARDA / f"votacao_{dia}.pdf")
        feitos.add(ass)
        n += 1
        print(f"  Votação manual: {ses[1]} ({dia}): {len(vts)} votações [arquivo: {p.name}]")
    return n


def _texto_ata(p):
    from .coletar import limpar_html
    bruto = p.read_bytes().decode("utf-8", errors="ignore")
    if p.suffix.lower() == ".mhtml":
        import quopri
        bruto = quopri.decodestring(bruto.encode("latin-1", errors="ignore")).decode("utf-8", errors="ignore")
    m = re.search(r"(?is)<title>(.*?)</title>", bruto)
    titulo = limpar_html(m.group(1)) if m else ""
    return titulo, limpar_html(bruto)


def importar_atas(con, feitos):
    from .coletar import BASE, data_por_extenso
    n = 0
    for p in _recentes({".html", ".htm", ".mhtml"}):
        try:
            ass = _assinatura(p)
        except OSError:
            continue
        if ass in feitos:
            continue
        try:
            titulo, txt = _texto_ata(p)
        except OSError:
            continue
        m = RE_TITULO_ATA.search(titulo) or RE_TITULO_ATA.search(txt[:20000])
        if not m:
            feitos.add(ass)  # não é ata: não olha de novo
            continue
        num, ano = int(m.group(1)), int(m.group(2))
        corpo = txt[txt.find(m.group(0)):] if m.group(0) in txt else txt
        data = data_por_extenso(m.group(0) + " " + corpo[:600]) or data_por_extenso(corpo)
        con.execute("INSERT OR REPLACE INTO atas VALUES (?,?,?,?,?)",
                    (ano, num, data, f"{BASE}/atas/sessao_ordinaria/{ano}/1/0", corpo[:60000]))
        GUARDA.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, GUARDA / f"ata_{ano}_{num:03d}{p.suffix.lower()}")
        feitos.add(ass)
        n += 1
        print(f"  Ata manual: {num}ª Sessão Ordinária de {ano} ({data})")
    return n


def gerar_pendentes(con):
    from .coletar import BASE, PLENARIO, VOTACAO_PDF
    hoje = datetime.now()
    recente = (hoje - timedelta(days=60)).strftime("%Y-%m-%d")
    sessoes = con.execute("""SELECT data, titulo FROM sessoes WHERE tipo IN (?,?) AND data <= ? AND data >= ?
        AND (votacao_coletada = 0 OR COALESCE(qtd_votacoes,0) = 0) ORDER BY data""",
                          (*PLENARIO, hoje.strftime("%Y-%m-%d %H:%M:%S"), recente)).fetchall()
    ultima_ata = con.execute("SELECT MAX(numero) FROM atas WHERE ano=?", (hoje.year,)).fetchone()[0] or 0
    itens = "".join(
        f'<li><a href="{VOTACAO_PDF}?data={quote(d)}" target="_blank">{t.replace("Pauta da ", "")} ({d[8:10]}/{d[5:7]})</a></li>'
        for d, t in sessoes) or "<li>Nenhuma votação pendente.</li>"
    html_ = f"""<!doctype html><meta charset="utf-8"><title>Pendentes da Câmara</title>
<style>body{{font:16px system-ui;max-width:640px;margin:40px auto;padding:0 16px;line-height:1.5}}a{{color:#b3121f}}</style>
<h1>Pendentes da Câmara</h1><p>Atualizado em {hoje:%d/%m/%Y %H:%M}. Abra este arquivo no Chrome normal.</p>
<h2>1. Votações</h2><p>Clique em cada link. O PDF baixa para Downloads. Se abrir na tela em vez de baixar, use o botão de download do leitor de PDF.</p><ul>{itens}</ul>
<p style="color:#666;font-size:14px">Sessões dos últimos 60 dias sem votação lida. Uma sessão sem votação nominal pode continuar na lista; tudo bem.</p>
<h2>2. Atas</h2><p>A última ata no site é a {ultima_ata}ª de {hoje.year}. Abra a <a href="{BASE}/atas/sessao_ordinaria/{hoje.year}/1/0" target="_blank">lista de atas</a>.
Se houver ata com número maior, abra cada uma e salve com Ctrl+S (formato "Página da Web, somente HTML") em Downloads.</p>
<p>Na próxima rotina das 8h (ou com dois cliques em rodar_oculto.vbs) tudo é lido e publicado.</p>"""
    PENDENTES.write_text(html_, encoding="utf-8")
    return len(sessoes), ultima_ata


def importar(con):
    feitos = set(FEITOS.read_text(encoding="utf-8").split()) if FEITOS.exists() else set()
    nv = importar_votacoes(con, feitos)
    na = importar_atas(con, feitos)
    con.commit()
    GUARDA.mkdir(parents=True, exist_ok=True)
    FEITOS.write_text("\n".join(sorted(feitos)), encoding="utf-8")
    ULTIMA.write_text(f"{datetime.now().timestamp():.0f}", encoding="utf-8")
    pend, ult = gerar_pendentes(con)
    print(f"Manual Câmara: {nv} PDFs de votação e {na} atas importados; {pend} sessões pendentes (ver PENDENTES_CAMARA.html)")
"""Manifesto das exportações manuais: dados/fontes.json.

Para cada arquivo baixado à mão e importado (folha, diárias, PDF de votação, ata, empenhos, pessoal da Prefeitura),
registra de onde veio (portal e URL), quando foi salvo e importado, o tamanho e o SHA-256. Com o SHA-256, qualquer
pessoa que exporte o mesmo relatório do portal pode conferir se é o mesmo arquivo usado aqui.

O manifesto é publicado; os arquivos, NUNCA (têm nomes de pessoas e ficam em entrada/, fora do Git). Por isso o
nome original do arquivo só entra no manifesto quando é feito apenas de palavras previsíveis (relatório, votação,
data...). Se não for, fica de fora: alguém pode salvar o CSV com o nome de uma pessoa.

Um registro por (tipo, referência). Arquivo relido sozinho do mesmo lugar (pessoal da Prefeitura) com o mesmo SHA-256
não muda nada, para não gerar commit todo dia. Arquivo importado da pasta novo/ atualiza importado_em mesmo se for
igual ao anterior: o site mostra a data da exportação mais recente. Arquivo novo para a mesma referência substitui o anterior.

Uso manual (uma vez, para registrar o que já está em processados/):
  python -m coletor.manifesto --processados [pasta entrada]
"""
import hashlib
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from . import comum

ARQUIVO = "fontes.json"  # em dados/

PORTAL_CAMARA = "https://portalcamaraindaial.atende.net/transparencia/"
PORTAL_PREFEITURA = "https://indaial.atende.net/transparencia/"
ORIGEM = {
    "folha": ("Portal da Transparência da Câmara: Relação Funcionário x Salário",
              PORTAL_CAMARA + "item/relacao-funcionario-x-salario"),
    "diarias": ("Portal da Transparência da Câmara: Despesas com Diárias", PORTAL_CAMARA + "item/despesas-com-diarias"),
    "votacao_pdf": ("Relatório do painel eletrônico de votação da Câmara (PDF da sessão)", None),  # URL vem da sessão
    "ata": ("Ata da sessão ordinária no site da Câmara", None),  # URL vem da ata
    "empenhos": ("Portal da Transparência da Prefeitura: Empenho Emitido", PORTAL_PREFEITURA + "item/empenho-emitido"),
    "pessoal": ("Portal da Transparência da Prefeitura: Pessoal (Relação de Funcionários, Relação Funcionário x "
                "Salário, Cargos em Comissão)", PORTAL_PREFEITURA),
}
# Palavras que podem aparecer no nome de um arquivo publicado no manifesto. Qualquer outra palavra = nome omitido.
PALAVRAS_OK = {"relatorio", "relacao", "votacao", "votacoes", "ata", "sessao", "ordinaria", "extraordinaria", "pauta",
               "da", "de", "do", "dos", "das", "x", "e", "empenho", "empenhos", "emitido", "emitidos", "funcionario",
               "funcionarios", "salario", "salarios", "cargo", "cargos", "comissao", "em", "despesas", "diarias",
               "folha", "pagamento", "copia", "download", "export", "exportacao", "camara", "prefeitura", "indaial",
               "pessoal", "print", "pdf", "php", "processados", "substituido", "ignorado"}


def _agora():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _iso_arquivo(p):
    return datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def nome_seguro(nome):
    """O nome do arquivo, se só tiver palavras previsíveis; senão None."""
    base = unicodedata.normalize("NFD", nome).encode("ascii", "ignore").decode().lower()
    stem, _, ext = base.rpartition(".")
    if ext not in ("csv", "pdf", "html", "htm", "mhtml") or not stem:
        return None
    palavras = [w for w in re.split(r"[^a-z]+", stem) if w]
    return nome if all(w in PALAVRAS_OK for w in palavras) else None


def ler():
    return comum.ler(comum.DADOS / ARQUIVO, []) or []


AGORA = "agora"  # padrão de importado_em: a hora da importação. None = data não registrada (arquivo antigo).


def registrar(tipo, referencia, caminho, url=None, importado_em=AGORA, nome_original=None):
    """Registra o arquivo `caminho` (antes de ele ser movido). Devolve o registro gravado."""
    caminho = Path(caminho)
    nome_portal, url_padrao = ORIGEM[tipo]
    novo = dict(tipo=tipo, referencia=str(referencia), arquivo=nome_seguro(nome_original or caminho.name),
                portal=nome_portal, url=url or url_padrao, arquivo_salvo_em=_iso_arquivo(caminho),
                importado_em=_agora() if importado_em == AGORA else importado_em,
                tamanho_bytes=caminho.stat().st_size, sha256=sha256(caminho))
    regs = ler()
    velho = next((r for r in regs if r["tipo"] == tipo and r["referencia"] == novo["referencia"]), None)
    if velho and velho["sha256"] == novo["sha256"]:
        if importado_em != AGORA or tipo == "pessoal":
            return velho  # mesmo arquivo relido sozinho (pessoal) ou data fixa: nada muda
        # mesmo arquivo exportado e importado de novo: atualiza a data, para o site mostrar a exportação mais recente
        novo = dict(velho, importado_em=novo["importado_em"], arquivo_salvo_em=novo["arquivo_salvo_em"])
    regs = [r for r in regs if r is not velho] + [novo]
    regs.sort(key=lambda r: (r["tipo"], r["referencia"]))
    comum.gravar(comum.DADOS / ARQUIVO, regs)
    return novo


def importado_em(tipo, referencia):
    r = next((r for r in ler() if r["tipo"] == tipo and r["referencia"] == str(referencia)), None)
    return r["importado_em"] if r else None


RE_CARIMBO = re.compile(r"^(\d{8})-(\d{6})_(.+)$")  # nome dado ao mover para processados/


def _carimbo(nome):
    m = RE_CARIMBO.match(nome)
    if not m:
        return None, nome
    quando = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").astimezone()
    return quando.isoformat(timespec="seconds"), m.group(3)


def registrar_processados(entrada):
    """Registra o que já está em processados/ (importado antes do manifesto existir). A data da importação vem do
    carimbo que o próprio sistema põe no nome ao mover o arquivo; sem carimbo, fica null."""
    from .coletar import url_painel
    entrada = Path(entrada)
    feitos = []
    cam = entrada / "camara" / "processados"
    for p in sorted(cam.glob("*")) if cam.exists() else []:
        quando, original = _carimbo(p.name)
        if re.fullmatch(r"20\d{2}-\d{2}\.csv", original):
            feitos.append(registrar("folha", original[:7], p, importado_em=quando, nome_original=original))
        elif re.fullmatch(r"20\d{2}\.csv", original):
            feitos.append(registrar("diarias", original[:4], p, importado_em=quando, nome_original=original))
        elif m := re.fullmatch(r"votacao_(20\d{2}-\d{2}-\d{2})\.pdf", p.name):
            # o nome original se perdeu ao renomear; a URL exata depende da hora da sessão, que está no banco
            feitos.append(registrar("votacao_pdf", m.group(1), p, url=_url_sessao(m.group(1), url_painel),
                                    importado_em=None, nome_original="(renomeado)"))
        elif m := re.fullmatch(r"ata_(20\d{2})_(\d{3})\.(html?|mhtml)", p.name):
            feitos.append(registrar("ata", f"{m.group(1)}-{int(m.group(2))}", p, url=_url_ata(m.group(1), int(m.group(2))),
                                    importado_em=None, nome_original="(renomeado)"))
    emp = entrada / "empenhos" / "processados"
    for p in sorted(emp.glob("*.csv")) if emp.exists() else []:
        quando, original = _carimbo(p.name)
        if original.startswith("substituido_") or not quando:
            continue  # não foi importado (substituído por um mais novo)
        ano = _ano_empenhos(p)
        if ano:
            feitos.append(registrar("empenhos", ano, p, importado_em=quando, nome_original=original))
    feitos += registrar_pessoal(entrada / "pessoal", importado_em=None)  # lidos no lugar: sem data registrada
    return feitos


def registrar_pessoal(pasta, importado_em=AGORA):
    """Pessoal da Prefeitura: os CSVs ficam em entrada/pessoal/AAAA-MM/ e são relidos a cada rodada.
    Arquivo já registrado (mesmo SHA-256) mantém a data da primeira vez em que foi lido."""
    feitos = []
    pasta = Path(pasta)
    for mes in sorted(pasta.iterdir()) if pasta.exists() else []:
        if mes.is_dir() and re.fullmatch(r"\d{4}-\d{2}", mes.name):
            for p in sorted(mes.glob("*.csv")):
                feitos.append(registrar("pessoal", f"{mes.name}/{_tipo_pessoal(p)}", p, importado_em=importado_em))
    return feitos


def _tipo_pessoal(p):
    bruto = p.read_bytes()
    try:
        cab = bruto.decode("utf-8-sig")[:4000]
    except UnicodeDecodeError:
        cab = bruto.decode("latin-1")[:4000]
    if "Regime" in cab:
        return "relacao_funcionarios"
    if "Salário Bruto" in cab:
        return "funcionario_x_salario"
    if "Início Cargo Comissão" in cab:
        return "cargos_comissao"
    return "outro_" + sha256(p)[:8]


def _ano_empenhos(p):
    m = re.search(rb"\d{2}/\d{2}/(20\d{2})", p.read_bytes()[:200000])
    return m.group(1).decode() if m else None


def _url_sessao(dia, url_painel):
    import sqlite3
    try:
        con = sqlite3.connect(comum.DB)
        r = con.execute("SELECT data FROM sessoes WHERE substr(data,1,10)=? AND tipo IN (?,?)",
                        (dia, "Sessão Ordinária", "Sessão Extraordinária")).fetchone()
        con.close()
        return url_painel(r[0]) if r else None
    except sqlite3.Error:
        return None


def _url_ata(ano, num):
    import sqlite3
    try:
        con = sqlite3.connect(comum.DB)
        r = con.execute("SELECT link FROM atas WHERE ano=? AND numero=?", (int(ano), num)).fetchone()
        con.close()
        return r[0] if r else None
    except sqlite3.Error:
        return None


if __name__ == "__main__":
    if "--processados" in sys.argv:
        resto = [a for a in sys.argv[1:] if a != "--processados"]
        regs = registrar_processados(resto[0] if resto else comum.RAIZ / "entrada")
        print(f"Manifesto: {len(regs)} arquivos registrados em dados/{ARQUIVO}")

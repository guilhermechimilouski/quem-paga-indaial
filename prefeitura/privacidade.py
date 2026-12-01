"""Redação de dados pessoais em texto livre (histórico dos empenhos).

Remove CPF, CNH, RG, telefone, placa, número de BO e e-mail não-.gov.br.
CNPJ NÃO é removido: dado de pessoa jurídica é público.
Também corta listas de pessoas (atletas, alunos, inscritos etc.).

Uso:
  python -m prefeitura.privacidade --aplicar   redige o histórico em docs/prefeitura/dd/*/s*.json no lugar
  python -m prefeitura.privacidade --varrer    conta padrões pessoais em docs/ (só contagens, nunca valores)
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REMOVIDO = '[removido]'
LISTA_REMOVIDA = '[lista de pessoas removida]'

_N = r'(?:N[º°ºo.]*|NUM(?:ERO)?\.?|NR\.?)?'  # "nº", "n.", "no", "número"
_SEP = r'\s*[:\-–]?\s*'

# Marcadores de lista de pessoas: corta dali até o fim do texto.
MARCADORES = re.compile(
    r'(?:\bATLETAS?\s*:|\bALUNOS?\s*:|\bALUNAS?\s*:|\bINSCRITOS?\s*:|\bPARTICIPANTES?\s*:|\bMEMBROS? DO CONSELHO'
    r'|\bPROPRIET[AÁ]RI[OA]S?\b|\bVE[IÍ]CULO EM NOME D[EAO]S?\b|\bSERVIDOR[AE]?S?\s*:)',
    re.I)

PADROES = [
    # CPF com rótulo (qualquer pontuação) ou formatado ddd.ddd.ddd-dd
    ('cpf', re.compile(r'\bC\.?P\.?F\.?' + _SEP + _N + _SEP + r'\d{3}[.\s]?\d{3}[.\s]?\d{3}[-\s.]?\d{2}(?!\d)', re.I)),
    ('cpf', re.compile(r'(?<![\d./])\d{3}\.\d{3}\.\d{3}-?\d{2}(?![\d/])')),
    # CNH / habilitação / registro
    ('cnh', re.compile(r'\b(?:CNH|CARTEIRA (?:NACIONAL )?DE HABILITA[CÇ][AÃ]O|HABILITA[CÇ][AÃ]O)' + _SEP + r'(?:REGISTRO' + _SEP + r')?' + _N + _SEP + r'\d[\d.\-\s]{6,13}\d', re.I)),
    # RG / identidade
    # (não inclui "CI": nos empenhos "CI nº" é Comunicação Interna, não carteira de identidade)
    ('rg', re.compile(r'(?<![A-Z])(?:R\.?G\.?|IDENT(?:IDADE)?\.?)' + _SEP + _N + _SEP + r'\d[\d.\-]{3,12}[\dX]?(?:\s*[-/]?\s*(?:SSP|SESP|SSPSC|SC)\b(?:\s*/\s*[A-Z]{2}\b)?)?', re.I)),
    # BO
    ('bo', re.compile(r'(?:\bB\.\s?O\.?|\bBO\b|BOLETIM DE OCORR[EÊ]NCIA)' + _SEP + _N + _SEP + r'\d[\d./\-]{3,20}', re.I)),
    # Telefone com rótulo
    ('telefone', re.compile(r'\b(?:FONE|TELEFONE|TEL\.?|CONTATO|CEL(?:ULAR)?\.?|WHATS(?:APP)?)' + _SEP + r'(?:\(?\+?55\)?\s*)?(?:\(?0?\d{2}\)?\s*)?9?\s?\d{4}[-.\s]?\d{4}(?!\d)', re.I)),
    # Telefone com DDD 47 (ou outro DDD entre parênteses)
    ('telefone', re.compile(r'\(\s*0?\d{2}\s*\)\s*9?\s?\d{4}[-.\s]?\d{4}(?!\d)')),
    ('telefone~', re.compile(r'(?<![\d./])(?<!\d-)47\s*9?\s?\d{4}[-.\s]?\d{4}(?!\d)')),
    # ---- Números SEM rótulo (as regras abaixo nunca removem número de NF, empenho, processo etc.: ver _RASTREIO) ----
    # Celular 9dddd-dddd ou 9 dddd-dddd; fixo com hífen 3ddd-dddd (não ano-ano)
    ('telefone~', re.compile(r'(?<![\d./-])9\s?\d{4}[-.]\d{4}(?![\d/])')),
    ('telefone~', re.compile(r'(?<![\d./-])(?!(?:19|20)\d\d-(?:19|20)\d\d)[2-5]\d{3}-\d{4}(?![\d/-])')),
    # 8 dígitos separados por espaço: SÓ com contexto de veículo/documento pessoal (_PESSOAL)
    ('telefone+', re.compile(r'(?<![\d./-])(?!(?:19|20)\d\d (?:19|20)\d\d)(?:9\s?)?\d{4} \d{4}(?![\d/-])')),
    # 11 dígitos soltos (CPF/NIS/celular com DDD sem formatação)
    ('cpf~', re.compile(r'(?<![\d./-])\d{11}(?![\d/-])')),
    # 9 dígitos soltos começando com 9 (celular sem formatação)
    ('telefone~', re.compile(r'(?<![\d./-])9\d{8}(?![\d/-])')),
    # Placas: com rótulo, padrão antigo (3 letras + 4 dígitos) e Mercosul (3 letras, dígito, letra, 2 dígitos)
    ('placa', re.compile(r'\bPLACAS?' + _SEP + r'[A-Z]{3}\s?-?\s?\d[A-Z0-9]\d{2}\b', re.I)),
    ('placa', re.compile(r'\b[A-Z]{3}[\s-]?\d[A-Z]\d{2}\b')),
    ('placa', re.compile(r'\b[A-Z]{3}[\s-]?\d{4}\b')),
    # E-mail (exceto .gov.br)
    ('email', re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', re.I)),
]

# Palavras/siglas de 3 letras seguidas de 4 dígitos que NÃO são placa: normas, "ANO 2025", "LEI 1234",
# meses, modelos de carro + ano ("GOL 2015", "LTZ 2019"), viatura ("VTR 1234") etc.
_NAO_PLACA = re.compile(
    r'^(?:NBR|ISO|LEI|ART|DEC|POR|RES|PRT|CNT|PRC|PMI|SEI|NFS|NFE|NFC|ANO|COD|REF|DOC|ATA|CEP|NUM|COM|DIA|MES|SEM'
    r'|JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ|ADI|CDI|CIM|CRF|DDE|FIA|FME|GOL|IDS|LTZ|MOD|MOP'
    r'|PRO|RFB|RRT|SES|SIR|VIP|VNS|VTR|SCC|UPA|UBS|CEI|EEB|EMEF|APA|CIN)(?![A-Z])', re.I)


# Número logo depois destas palavras é de rastreabilidade (NF, empenho, processo...): nunca é removido
# pelas regras sem rótulo. Olha só o trecho imediatamente antes do número.
_RASTREIO = re.compile(
    r'(?:\bN\.?\s?F\.?(?:\s?-?\s?E|S\s?-?\s?E|S)?|NOTAS? FISCA(?:L|IS)(?: ELETR[OÔ]NICAS?)?|\bNFC?-?E|DANFE|EMPENHOS?|PROCESSOS?(?: ADMINISTRATIVOS?| LICITAT[OÓ]RIOS?)?'
    r'|\bPROC\.?|PROTOCOLOS?|LICITA[CÇ](?:[AÃ]O|[OÕ]ES)|PREG[AÃ]O(?: ELETR[OÔ]NICO| PRESENCIAL)?|\bLEIS?(?: COMPLEMENTAR| MUNICIPAL| FEDERAL)?'
    r'|DECRETOS?|PORTARIAS?|CONTRATOS?|EDITAL|DISPENSA|INEXIGIBILIDADE|\bATAS?(?: DE REGISTRO DE PRE[CÇ]OS?)?|CONV[EÊ]NIOS?'
    r'|FATURAS?|BOLETOS?|\bOF[IÍ]CIOS?|MEMORANDOS?|\bCI|AUTORIZA[CÇ][AÃ]O DE FORNECIMENTO|\bAF|ORDEM DE (?:SERVI[CÇ]O|COMPRA)'
    r'|\bOS|TERMO(?: ADITIVO)?|RESOLU[CÇ][AÃ]O|INSTRU[CÇ][AÃ]O NORMATIVA|\bSEI|C[OÓ]DIGO|GUIA|UNIDADE CONSUMIDORA|\bUC|MATR[IÍ]CULA DO IM[OÓ]VEL'
    r'|PEDIDO|REQUISI[CÇ][AÃ]O|PARECER|MANDADO|AUTOS|\bN[º°o.]+)'
    r'\s*(?:N[º°o.]*\s*|NR\.?\s*|N[UÚ]MERO\s*)?[:\-–]?\s*$', re.I)
# Contexto de veículo / documento pessoal (até 40 caracteres antes do número).
_PESSOAL = re.compile(r'VE[IÍ]CULO|RENAVA[MN]|CHASSI|\bCNH\b|\bR\.?G\.?\b|PROPRIET|\bC\.?P\.?F\b|\bNIS\b|\bPIS\b|IDENTIDADE|HABILITA|PLACA', re.I)


def _contexto(texto, inicio):
    """'rastreio' se o número vem logo depois de NF/empenho/processo...; 'pessoal' se há contexto de veículo/doc."""
    antes = texto[max(0, inicio - 40):inicio]
    if _RASTREIO.search(antes[-30:]):
        return 'rastreio'
    return 'pessoal' if _PESSOAL.search(antes) else ''


_REF_DOC = re.compile(r'\b(?:OF|OF[IÍ]CIO|MEMO(?:RANDO)?|CI|PROC|DOC)\.?\s*(?:N[º°o.]*\s*)?\d{1,5}\s*[-/]\s*$', re.I)


def _ref_documento(texto, inicio, s):
    """Ofício 'OF 12-<sigla>-<ano>': sigla de setor com 3 letras + ano numa referência de ofício/memorando, não é placa."""
    return bool(re.fullmatch(r'[A-Z]{3}[-\s]?(?:19|20)\d\d', s)) and bool(_REF_DOC.search(texto[max(0, inicio - 20):inicio]))


def _troca(nome):
    def f(m):
        s = m.group(0)
        if nome == 'placa' and _ref_documento(m.string, m.start(), s):
            return s
        if nome.endswith('~') or nome.endswith('+'):
            c = _contexto(m.string, m.start())
            if c == 'rastreio' or (nome.endswith('+') and c != 'pessoal'):
                return s
        if nome == 'email' and s.lower().endswith('.gov.br'):
            return s
        if nome == 'placa' and _NAO_PLACA.match(s) and not s.upper().startswith('PLACA'):
            return s
        return REMOVIDO
    return f


def cortar_listas(texto):
    m = MARCADORES.search(texto)
    if not m:
        return texto
    antes = texto[:m.start()].rstrip(' ,;:-')
    return (antes + ' ' + LISTA_REMOVIDA).strip()


def _cortar_final(t):
    """Texto cortado em 400 caracteres: um número pela metade no final só sai se puder ser documento pessoal
    (formato de início de CPF, ou depois de rótulo de telefone / contexto de veículo e documento).
    Nunca mexe em CNPJ, NF/processo/etc. nem em código colado a letras."""
    m = re.search(r'(?<![A-Za-zÀ-ÿ\d])\d[\d.\-/]{2,}$', t)
    if not m:
        return t
    antes, num = t[:m.start()], m.group(0)
    if re.search(r'CNPJ\W{0,10}$', antes, re.I) or _contexto(t, m.start()) == 'rastreio':
        return t
    if (re.fullmatch(r'\d{3}\.\d{0,3}(?:\.\d{0,3})?-?\d{0,2}', num) or _contexto(t, m.start()) == 'pessoal'
            or re.search(r'(?:FONE|TEL|CEL|CONTATO|WHATS(?:APP)?)\W{0,12}(?:\(?\d{2}\)?\s*)?$', antes, re.I)):
        return antes.rstrip(' :') + ' ' + REMOVIDO
    return t


# ---------- nomes de credores pessoa física (dicionário vindo dos CSVs locais; nunca commitado) ----------
NOME_REMOVIDO = '[nome removido]'
_ACENTO = {'A': '[AÁÀÂÃaáàâã]', 'E': '[EÉÊeéê]', 'I': '[IÍií]', 'O': '[OÓÔÕoóôõ]', 'U': '[UÚÜuúü]', 'C': '[CÇcç]'}


def _sem_acento(s):
    import unicodedata
    return unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().upper()


def compilar_nomes(nomes, excluir=()):
    """Regex que acha qualquer um dos nomes (sem diferenciar acento, maiúscula ou espaço extra).
    Só nomes com 2+ palavras e 10+ letras. 'excluir': razões sociais de PJ (MEI), que já são públicas."""
    fora = {tuple(re.findall(r'[A-Z]+', _sem_acento(x))) for x in excluir}
    toks = set()
    for n in nomes:
        t = tuple(re.findall(r'[A-Z]+', _sem_acento(n)))
        if len(t) >= 2 and len(''.join(t)) >= 10 and t not in fora:
            toks.add(t)
    if not toks:
        return None
    letra = lambda c: _ACENTO.get(c, f'[{c}{c.lower()}]')  # noqa: E731
    alts = sorted((r'\s+'.join(''.join(letra(c) for c in w) for w in t) for t in toks), key=len, reverse=True)
    return re.compile(r'(?<![A-Za-zÀ-ÿ])(?:' + '|'.join(alts) + r')(?![A-Za-zÀ-ÿ])')


def redigir(texto, truncado=False, nomes=None):
    """Devolve o texto sem dados pessoais. truncado=True: o texto foi cortado no fim e
    um número pela metade no final é removido também. nomes: regex de compilar_nomes()."""
    if not texto:
        return texto
    t = cortar_listas(texto)
    if nomes is not None:
        t = nomes.sub(NOME_REMOVIDO, t)
    for nome, p in PADROES:
        t = p.sub(_troca(nome), t)
    if truncado:
        t = _cortar_final(t)
    t = re.sub(r'(?:\[removido\][\s,;/\-]*){2,}', REMOVIDO + ' ', t).strip()
    return texto if t == texto.strip() else t  # nada removido: devolve o original (nem espaço muda)


# ---------- validação (usada também por coletor/sanidade.py) ----------
VALIDACAO = {
    'cpf': re.compile(r'\b[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}\b'),
    'cnh': re.compile(r'\bC\.?N\.?H\.?\D{0,15}\d{5,}', re.I),  # inclui CNH grudada no número, sem espaço
    'telefone': re.compile(r'(?<![\d./])(?<!\d-)(?:\(?\d{2}\)?\s?)?(?:9\s?\d{4}|[2-5]\d{3})[-.\s]\d{4}(?![\d/])'),
    'placa': re.compile(r'\b[A-Z]{3}[\s-]?\d[A-Z0-9]\d{2}\b'),
}
# Falsos positivos legítimos fora dos históricos: datas/anos (2025-2026), CEP (89130-000) etc.
_ANO_ANO = re.compile(r'^(?:19|20)\d\d[-.\s](?:19|20)\d\d$')


def _textos(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _textos(k)
            yield from _textos(v)
    elif isinstance(o, list):
        for v in o:
            yield from _textos(v)


def contar(texto):
    c = {}
    for nome, p in VALIDACAO.items():
        n = 0
        for m in p.finditer(texto):
            s = m.group(0).strip()
            if nome == 'telefone':
                if _ANO_ANO.match(s):
                    continue
                c_ = _contexto(texto, m.start())
                if c_ == 'rastreio':  # NF/processo/empenho: não é telefone
                    continue
                if re.search(r'\d \d{4}$', s) and '(' not in s and c_ != 'pessoal':  # "#### ####" solto: mesma regra da redação
                    continue
            if nome == 'placa' and (_NAO_PLACA.match(s) or _ref_documento(texto, m.start(), s)):
                continue
            n += 1
        c[nome] = n
    return c


def varrer(pasta=RAIZ / 'docs', exts=('.json', '.html', '.js', '.txt', '.xml')):
    """Conta padrões pessoais em arquivos de texto. Devolve {arquivo: {padrão: n}} só com n>0.
    Em JSON, olha só os valores de texto (não números)."""
    achados = {}
    for f in sorted(Path(pasta).rglob('*')):
        if not f.is_file() or f.suffix.lower() not in exts:
            continue
        bruto = f.read_text(encoding='utf-8', errors='replace')
        if f.suffix == '.json':
            try:
                textos = list(_textos(json.loads(bruto)))
            except ValueError:
                textos = [bruto]
        else:
            textos = [bruto]
        tot = {}
        for t in textos:
            for k, v in contar(t).items():
                tot[k] = tot.get(k, 0) + v
        tot = {k: v for k, v in tot.items() if v}
        if tot:
            achados[str(f.relative_to(RAIZ)) if f.is_relative_to(RAIZ) else str(f)] = tot
    return achados


def aplicar_em_pasta(dd=RAIZ / 'docs' / 'prefeitura' / 'dd', anos=None, nomes='locais'):
    """Redige o histórico (posição 3 de cada linha) dos s*.json já publicados. Devolve nº de históricos alterados.
    Usado para anos cujo CSV original não está mais no computador (o certo é regenerar pelo CSV)."""
    if nomes == 'locais':
        from prefeitura.empenhos import nomes_pf_locais
        nomes = nomes_pf_locais()
    mud = 0
    for f in sorted(Path(dd).glob('*/s[0-9].json')):
        if anos and f.parent.name not in anos:
            continue
        d = json.loads(f.read_text(encoding='utf-8'))
        alterou = False
        for p in d.values():
            for z in p.get('rows', []):
                if len(z) > 3 and isinstance(z[3], str):
                    novo = redigir(z[3], truncado=len(z[3]) >= 400, nomes=nomes)
                    if novo != z[3]:
                        z[3] = novo
                        mud += 1
                        alterou = True
        if alterou:
            f.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return mud


if __name__ == '__main__':
    if '--aplicar' in sys.argv:
        anos = [a for a in sys.argv[1:] if a.isdigit()] or None
        print(f'Históricos redigidos: {aplicar_em_pasta(anos=anos)}')
    if '--varrer' in sys.argv or '--aplicar' not in sys.argv:
        a = varrer()
        for arq, c in a.items():
            print(arq, c)
        print('Total:', {k: sum(c.get(k, 0) for c in a.values()) for k in VALIDACAO})
        sys.exit(1 if a else 0)

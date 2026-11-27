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
    ('telefone', re.compile(r'(?:\(\s*0?\d{2}\s*\)|(?<!\d)47)\s*9?\s?\d{4}[-.\s]?\d{4}(?!\d)')),
    # Celular sem rótulo: 9dddd-dddd ou 9 dddd-dddd; fixo com hífen 3ddd-dddd (não ano-ano)
    ('telefone', re.compile(r'(?<![\d./-])9\s?\d{4}[-.]\d{4}(?![\d/])')),
    ('telefone', re.compile(r'(?<![\d./-])(?!(?:19|20)\d\d[- ](?:19|20)\d\d)[2-5]\d{3}[- ]\d{4}(?![\d/-])')),
    ('telefone', re.compile(r'(?<![\d./-])9\s?\d{4} \d{4}(?![\d/])')),
    # 11 dígitos soltos (CPF/NIS/celular com DDD sem formatação)
    ('cpf', re.compile(r'(?<![\d./-])\d{11}(?![\d/-])')),
    # 9 dígitos soltos começando com 9 (celular sem formatação)
    ('telefone', re.compile(r'(?<![\d./-])9\d{8}(?![\d/-])')),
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


def _troca(nome):
    def f(m):
        s = m.group(0)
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


def redigir(texto, truncado=False):
    """Devolve o texto sem dados pessoais. truncado=True: o texto foi cortado no fim e
    um número pela metade no final é removido também."""
    if not texto:
        return texto
    t = cortar_listas(texto)
    for nome, p in PADROES:
        t = p.sub(_troca(nome), t)
    if truncado:
        t = re.sub(r'[\s:]*[\d.\-/]{3,}$', ' ' + REMOVIDO, t).rstrip()
    t = re.sub(r'(?:\[removido\][\s,;/\-]*){2,}', REMOVIDO + ' ', t).strip()
    return t


# ---------- validação (usada também por coletor/sanidade.py) ----------
VALIDACAO = {
    'cpf': re.compile(r'\b[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}\b'),
    'cnh': re.compile(r'\bCNH\b\D{0,15}\d{5,}', re.I),
    'telefone': re.compile(r'(?<![\d./-])(?:\(?\d{2}\)?\s?)?(?:9\s?\d{4}|[2-5]\d{3})[-.\s]\d{4}(?![\d/])'),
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
            if nome == 'telefone' and _ANO_ANO.match(s):
                continue
            if nome == 'placa' and _NAO_PLACA.match(s):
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


def aplicar_em_pasta(dd=RAIZ / 'docs' / 'prefeitura' / 'dd', anos=None):
    """Redige o histórico (posição 3 de cada linha) dos s*.json já publicados. Devolve nº de históricos alterados.
    Usado para anos cujo CSV original não está mais no computador (o certo é regenerar pelo CSV)."""
    mud = 0
    for f in sorted(Path(dd).glob('*/s[0-9].json')):
        if anos and f.parent.name not in anos:
            continue
        d = json.loads(f.read_text(encoding='utf-8'))
        alterou = False
        for p in d.values():
            for z in p.get('rows', []):
                if len(z) > 3 and isinstance(z[3], str):
                    novo = redigir(z[3], truncado=len(z[3]) >= 400)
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

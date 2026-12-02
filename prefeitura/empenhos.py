"""Empenhos da Prefeitura: lê o CSV exportado do Atende.net e regera docs/prefeitura/dd/<ano>/.

Uso: python -m prefeitura.empenhos [arquivo.csv] [--permitir-ano-antigo]
Sem argumento, lê SÓ a pasta entrada/empenhos/novo/ (nunca a pasta Downloads): usa o CSV mais recente que
tenha o cabeçalho de Empenho Emitido e, depois de importar, move o arquivo para entrada/empenhos/processados/.
Se a importação for PARADA (exportação incompleta, ano antigo, dado pessoal), o arquivo fica em novo/.
"""
import collections
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

from prefeitura.privacidade import _textos, compilar_nomes, contar, redigir

RAIZ = Path(__file__).resolve().parent.parent
DD = RAIZ / "docs" / "prefeitura" / "dd"
ENTRADA = RAIZ / "entrada" / "empenhos"
NOVO = ENTRADA / "novo"            # onde você salva a exportação do Atende.net
PROCESSADOS = ENTRADA / "processados"  # para onde o arquivo vai depois de importado
CABECALHO = '"Entidade";"Credor - Nome/Raz'
SHARDS = 10

pub = re.compile(r'SECRETARIA|MUNICIPIO|FUNDO|INDAPREV|FASSPI|CAMARA|INSS|INSTITUTO NACIONAL|TRIBUNAL|RECEITA FEDERAL|CONSORCIO', re.I)
G = [('Salários e encargos dos servidores', r'sal[aá]ri|vencimento|13º|f[eé]rias|gratifica|aux[ií]lio- ?alimenta|aux[ií]lio- ?transporte|adicionais|patronal|INSS|FGTS|estagi|indeniza|substitui[cç][aã]o de m[aã]o|servi[cç]os extraordin|contrata[cç][oõ]es por tempo|PIS|professores|tempor[aá]ri|agentes de sa[uú]de|pec[uú]nia'),
     ('Aposentadorias e previdência', r'provento|pens[õo]|RPPS|aporte|compensa[cç][oõ]es a regimes|atuarial'),
     ('Hospital e serviços de saúde contratados', r'm[eé]dico- ?hospitalar|assistencial em sa[uú]de'),
     ('Dívida (juros e amortização)', r'd[ií]vida'), ('Obras', r'^obras|instala[cç][oõ]es incorpor|reforma'),
     ('Limpeza, zeladoria e coleta de lixo', r'limpeza e conserva|coleta de lixo|material de limpeza'),
     ('Alimentação (merenda e refeições)', r'alimenta[cç][aã]o'), ('Energia elétrica', r'energia el'), ('Vigilância', r'vigil[aâ]ncia'),
     ('Transporte escolar', r'transporte escolar'), ('Combustível', r'combust'), ('Sistemas e software', r'software|processamento de dados'),
     ('Publicidade e propaganda', r'publicidade'), ('Material de expediente', r'material de expediente'), ('Diárias de viagem', r'di[aá]rias'), ('Sentenças judiciais', r'senten')]
EV = [('FIMI (feira)', r'FIMI'), ('Torneio de Verão', r'TORNEIO DE VER'), ('Natal em Indaial (decoração e programação)', r'NATAL EM INDAIAL|DECORA[CÇ][AÃ]O NATAL|EVENTO NATAL|ILUMINA[CÇ][AÃ]O NATAL|PAPAI NOEL|PROJE[CÇ][AÃ]O MAPEADA'),
      ('Festa do Colono', r'FESTA DO COLONO'), ('Réveillon', r'R[EÉ]VEILLON|VIRADA'), ('Páscoa', r'P[AÁ]SCOA')]
NUM = re.compile(r'^-?\d+(\.\d+)?$')


def ler_csv(caminho):
    t = Path(caminho).read_bytes().decode('latin1').replace('\r\n', '\n').strip()
    if not t.startswith(CABECALHO):
        raise ValueError(f'{caminho} não parece a exportação de Empenho Emitido')
    regs = re.split(r'"\n(?=")', t)
    saida, ruins = [], 0
    for r in regs[1:]:
        f = r.strip('"').split('";"')
        if len(f) != 14 or not all(NUM.match(v or '0') for v in f[11:]):
            ruins += 1
            continue
        saida.append({'entidade': f[0], 'credor': f[1].strip(), 'doc': f[2].strip(), 'empenho': f[3].replace(' ', ''),
                      'data': f[4], 'despesa': f[5].strip(), 'historico': re.sub(r'\s+', ' ', f[6]).strip(),
                      'liq': float(f[12] or 0)})
    return saida, ruins


def grupo(desp):
    for n, p in G:
        if re.search(p, desp, re.I):
            return n
    return 'Demais despesas'


_NOMES = None  # regex com os nomes de credores pessoa física (montada em gerar(), a partir dos CSVs locais)


def nomes_pf_locais(registros=()):
    """Regex dos nomes de credores PESSOA FÍSICA: dos registros dados + todos os CSVs locais de empenhos
    (entrada/empenhos/*.csv e processados/). A lista nunca é gravada nem commitada. None se não houver nenhum."""
    pf, pj = set(), set()
    fontes = [list(registros)]
    for arq in sorted(set(ENTRADA.glob('*.csv')) | set(PROCESSADOS.glob('*.csv'))):
        try:
            fontes.append(ler_csv(arq)[0])
        except (OSError, ValueError):
            continue
    for regs in fontes:
        for x in regs:
            (pj if '/' in x['doc'] else pf).add(x['credor'])
    return compilar_nomes(pf, excluir=pj)


def row(x):
    pj = '/' in x['doc']
    # Pessoa física: só data, valor e categoria (nada de nome, documento ou histórico).
    # Pessoa jurídica: histórico passa pela redação de dados pessoais (inclusive nome de credor pessoa física)
    # ANTES do corte em 400 caracteres.
    hist = redigir(x['historico'], nomes=_NOMES)[:400] if pj else ''
    return [x['data'][:5], x['credor'].title() if pj else None, x['doc'] if pj else None, hist, round(x['liq'], 2), x['empenho'], x['despesa']]


def pack(xs, titulo, tipo):
    rows = [row(x) for x in xs]
    pf = [z for z in rows if z[1] is None]
    keep = sorted([z for z in rows if z[1]], key=lambda z: -z[4])
    mes = [0] * 12
    for x in xs:
        try:
            mes[int(x['data'][3:5]) - 1] += x['liq']
        except ValueError:
            pass
    cr = collections.defaultdict(float)
    for z in keep:
        cr[z[1]] += z[4]
    return {'t': titulo, 'tipo': tipo, 'tot': round(sum(x['liq'] for x in xs), 2), 'n': len(xs), 'pf_n': len(pf), 'pf_v': round(sum(z[4] for z in pf), 2),
            'mes': [round(m, 2) for m in mes], 'cred': [[a, round(b, 2)] for a, b in sorted(cr.items(), key=lambda z: -z[1])[:10]], 'rows': keep[:600], 'rows_total': len(keep)}


def shard(i):
    return sum(ord(c) for c in i) % SHARDS


def gerar(r, ano):
    global _NOMES
    _NOMES = nomes_pf_locais(r)
    det = {}
    idx = {'c': [], 'f': [], 'e': [], 'g': []}
    cats = collections.defaultdict(list)
    for x in r:
        cats[x['despesa']].append(x)
    cid = {}
    for i, (k, xs) in enumerate(sorted(cats.items(), key=lambda z: -sum(x['liq'] for x in z[1]))):
        i = f'c{i}'
        cid[k] = i
        p = pack(xs, k, 'Categoria de despesa')
        det[i] = p
        idx['c'].append([i, k, round(p['tot']), p['n'], (p['cred'][0][0] if p['cred'] else ''), grupo(k)])
    fr = collections.defaultdict(list)
    for x in r:
        if '/' in x['doc'] and not pub.search(x['credor']):
            fr[x['credor'][:60]].append(x)
    for i, (k, xs) in enumerate(sorted(fr.items(), key=lambda z: -sum(x['liq'] for x in z[1]))[:40]):
        i = f'f{i}'
        p = pack(xs, xs[0]['credor'].title(), 'Credor (' + xs[0]['doc'] + ')')
        cc = collections.defaultdict(float)
        for x in xs:
            cc[x['despesa']] += x['liq']
        p['cats'] = [[cid[q], q, round(v, 2)] for q, v in sorted(cc.items(), key=lambda z: -z[1])[:8]]
        det[i] = p
        idx['f'].append([i, p['t'], round(p['tot']), p['n']])
    for i, (n, pat) in enumerate(EV):
        xs = [x for x in r if re.search(pat, x['historico'].upper()) and 'GRATIFICA' not in x['historico'].upper()]
        nome = n.replace('FIMI', f'FIMI {ano}')
        p = pack(xs, nome, 'Evento')
        det[f'e{i}'] = p
        idx['e'].append([f'e{i}', nome, round(p['tot']), p['n'], (p['cred'][0] if p['cred'] else None)])
    gs = collections.defaultdict(float)
    for c in idx['c']:
        gs[c[5]] += c[2]
    idx['g'] = [[f'g{i}', k, round(v)] for i, (k, v) in enumerate(sorted(gs.items(), key=lambda z: (z[0] == 'Demais despesas', -z[1])))]
    idx['tot'] = round(sum(x['liq'] for x in r))
    idx['n'] = len(r)
    idx['credores'] = len({x['credor'] for x in r})
    ds = sorted(x['data'][6:] + x['data'][3:5] + x['data'][:2] for x in r if len(x['data']) == 10)
    idx['ate'] = ds[-1][6:] + '/' + ds[-1][4:6]
    return idx, det


class DadoPessoalError(RuntimeError):
    pass


def checar_privacidade(det):
    """Trava final: nenhum texto que vai para o site pode ter CPF, CNH, telefone ou placa. Só conta, nunca mostra."""
    tot = {}
    for t in _textos(det):
        for k, v in contar(t).items():
            tot[k] = tot.get(k, 0) + v
    if _NOMES is not None:
        tot['nome_pf'] = sum(len(_NOMES.findall(t)) for t in _textos(det))
    achados = {k: v for k, v in tot.items() if v}
    if achados:
        raise DadoPessoalError(f'dados pessoais no resultado (contagens): {achados}')


def gravar(ano, idx, det):
    checar_privacidade(det)  # falha ANTES de tocar em qualquer arquivo
    pasta = DD / ano
    antigo = pasta / 'index.json'
    if antigo.exists():
        velho = json.loads(antigo.read_text(encoding='utf-8'))
        for k, v in velho.items():
            if k not in idx:
                idx[k] = v
    tmp = DD / f'.{ano}.tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    S = [{} for _ in range(SHARDS)]
    for i, p in det.items():
        S[shard(i)][i] = p
    dump = lambda p, o: p.write_text(json.dumps(o, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    dump(tmp / 'index.json', idx)
    for k, s in enumerate(S):
        dump(tmp / f's{k}.json', s)
    pasta.mkdir(parents=True, exist_ok=True)
    for f in tmp.iterdir():
        os.replace(f, pasta / f.name)
    tmp.rmdir()


def _rel(p):
    try:
        return p.relative_to(RAIZ)
    except ValueError:
        return p


def achar_csv():
    """CSVs de Empenho Emitido em entrada/empenhos/novo/, do mais novo para o mais antigo."""
    cands, outros = [], 0
    for p in NOVO.glob('*.csv'):
        try:
            with open(p, 'rb') as fh:
                if fh.read(len(CABECALHO)).decode('latin1') == CABECALHO:
                    cands.append(p)
                else:
                    outros += 1
        except OSError:
            outros += 1
    if outros:
        print(f'Empenhos: {outros} arquivo(s) em {_rel(NOVO)} não são exportação de Empenho Emitido e foram ignorados.')
    return sorted(cands, key=lambda p: p.stat().st_mtime, reverse=True)


def mover_processado(arq, prefixo=''):
    PROCESSADOS.mkdir(parents=True, exist_ok=True)
    destino = PROCESSADOS / f'{datetime.now():%Y%m%d-%H%M%S}_{prefixo}{arq.name}'
    shutil.move(str(arq), destino)
    return destino


def main():
    for d in (ENTRADA, NOVO, PROCESSADOS):
        d.mkdir(parents=True, exist_ok=True)
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    print(f'Empenhos: início {datetime.now():%d/%m/%Y %H:%M}')
    if args:
        arq, automatico = Path(args[0]), False
    else:
        cands = achar_csv()
        if not cands:
            print(f'Empenhos: nenhum CSV em {_rel(NOVO)}. Nada a fazer.')
            return 0
        arq, automatico = cands[0], True
        for velho in cands[1:]:  # exportações mais antigas que a usada: não servem mais
            print(f'Empenhos: {velho.name} é mais antigo que {arq.name}; movido para processados sem importar.')
            mover_processado(velho, 'substituido_')
    r, ruins = ler_csv(arq)
    anos = collections.Counter(x['data'][6:] for x in r if len(x['data']) == 10)
    if not anos:
        print('Empenhos: CSV sem linhas válidas.')
        return 1
    ano = anos.most_common(1)[0][0]
    # Só regenera o ano corrente (e o anterior em janeiro, para fechar o ano). Anos antigos só com
    # --permitir-ano-antigo, de propósito: os anos já publicados não devem ser refeitos sem revisão.
    agora = datetime.now()
    permitidos = {str(agora.year)} | ({str(agora.year - 1)} if agora.month == 1 else set())
    if ano not in permitidos and '--permitir-ano-antigo' not in sys.argv:
        print(f'Empenhos: PARADO. O CSV é de {ano}; só o ano corrente é atualizado automaticamente. '
              f'Para refazer {ano} de propósito: python -m prefeitura.empenhos <arquivo.csv> --permitir-ano-antigo')
        return 2
    r = [x for x in r if x['data'][6:] == ano]
    antigo = DD / ano / 'index.json'
    if antigo.exists():
        n_velho = json.loads(antigo.read_text(encoding='utf-8')).get('n', 0)
        if len(r) < 0.95 * n_velho:
            print(f'Empenhos: PARADO. O CSV tem {len(r)} empenhos e o site já tem {n_velho}. Exportação incompleta (filtro aplicado?).')
            return 2
    idx, det = gerar(r, ano)
    idx['coletado_em'] = agora.astimezone().isoformat(timespec='seconds')  # o site mostra "coletado em" no bloco de empenhos
    try:
        gravar(ano, idx, det)
    except DadoPessoalError as e:
        print(f'Empenhos: PARADO, nada foi gravado: {e}. Ajuste prefeitura/privacidade.py e rode de novo.')
        return 3
    from coletor import manifesto
    manifesto.registrar('empenhos', ano, arq)  # dados/fontes.json: portal, data e SHA-256 (o CSV nunca é publicado)
    copia = ENTRADA / f'{ano}.csv'
    if arq.resolve() != copia.resolve():
        shutil.copy2(arq, copia)
    if automatico:
        print(f'Empenhos: {arq.name} importado e movido para {_rel(mover_processado(arq))}')
    print(f'Empenhos {ano}: {idx["n"]} empenhos, R$ {idx["tot"] / 1e6:.1f} mi liquidados, até {idx["ate"]} ({ruins} linhas ignoradas)')
    return 0


if __name__ == '__main__':
    sys.exit(main())

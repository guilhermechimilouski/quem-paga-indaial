"""Conta dados pessoais em TODAS as versões de TODOS os commits (git rev-list --all). Só lê, nunca altera.
Mostra só contagens, nunca valores.

    python seguranca/verificar_historico.py                 situação atual do histórico
    python seguranca/verificar_historico.py --simular       como fica DEPOIS de limpar_historico.py (em memória)
    ... --simular --como-merge   ANTES do merge: trata o HEAD desta branch como o commit de merge na main
    ... --csv-dir <pasta>   pasta com os CSVs de empenhos (para a checagem de nomes); padrão: entrada/empenhos

Grupos varridos (todos os JSON/HTML/JS/TXT/XML/CSV de docs/ e dados/, separados assim):
  shards (docs/prefeitura/dd/*/s*.json), dd/*/index.json, dd/*/sl.json, docs/prefeitura/*.json,
  dados/brutos/*.json, outros docs/ e dados/.
Padrões: CPF, CNH, telefone, placa, listas de pessoas e nome de credor pessoa física (dicionário montado dos CSVs
locais, nunca gravado). Nomes de agentes públicos que o site publica de propósito (folha da Câmara, vereadores,
assessores, na versão atual) não contam como nome de credor. Tem que dar tudo 0 depois da limpeza.
"""
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from prefeitura.privacidade import MARCADORES, _sem_acento, _textos, compilar_nomes, contar  # noqa: E402

DADOS = re.compile(r'^(docs|dados)/.*\.(json|html|js|txt|xml|csv)$')
SHARD = re.compile(r'^docs/prefeitura/dd/\d{4}/s\d\.json$')
CPF = re.compile(rb'\b\d{3}\.\d{3}\.\d{3}-\d{2}\b')
GRUPOS = [('shards', SHARD), ('dd/*/index.json', re.compile(r'^docs/prefeitura/dd/\d{4}/index\.json$')),
          ('dd/*/sl.json', re.compile(r'^docs/prefeitura/dd/\d{4}/sl\.json$')),
          ('docs/prefeitura/*.json', re.compile(r'^docs/prefeitura/[^/]+\.json$')),
          ('dados/brutos/*.json', re.compile(r'^dados/brutos/[^/]+\.json$')), ('outros docs/dados', DADOS)]
CAMPOS = ('cpf', 'cnh', 'telefone', 'placa', 'listas', 'nome_pf')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, check=True, cwd=RAIZ).stdout


def expressoes():
    linhas = (RAIZ / 'seguranca' / 'expressoes_filter_repo.txt').read_text(encoding='utf-8').splitlines()
    return [(re.compile(l[6:].split('==>')[0].encode()), l.split('==>')[1].encode()) for l in linhas if l.startswith('regex:')]


def agentes_publicos():
    """Nomes publicados de propósito (servidores e vereadores da Câmara) na versão atual."""
    nomes = set()
    try:
        fu = json.loads((RAIZ / 'dados/brutos/folha_ultimo.json').read_text(encoding='utf-8'))
        pessoas = fu.get('pessoas') or []
        for p in (pessoas.values() if isinstance(pessoas, dict) else pessoas):
            nomes.add(str(p[0] if isinstance(p, list) else p))
        d = json.loads((RAIZ / 'docs/data.json').read_text(encoding='utf-8'))
        for v in d.get('vereadores', []):
            nomes.add(v['nome'])
            nomes.update(a['nome'] for a in v['custo'].get('mesAtual', {}).get('assessores', []))
    except (OSError, ValueError, KeyError):
        pass
    return nomes


def dicionario_nomes(csv_dir):
    from prefeitura import empenhos
    if csv_dir:
        empenhos.ENTRADA = Path(csv_dir)
        empenhos.PROCESSADOS = Path(csv_dir) / 'processados'
    pf, pj = set(), set()
    for arq in sorted(set(empenhos.ENTRADA.glob('*.csv')) | set(empenhos.PROCESSADOS.glob('*.csv'))):
        try:
            regs = empenhos.ler_csv(arq)[0]
        except (OSError, ValueError):
            continue
        for x in regs:
            (pj if '/' in x['doc'] else pf).add(x['credor'])
    pub = {_sem_acento(n) for n in agentes_publicos()}
    pf = {n for n in pf if _sem_acento(n) not in pub}
    return compilar_nomes(pf, excluir=pj)


def grupo(caminho):
    return next(g for g, rx in GRUPOS if rx.match(caminho))


def main():
    simular = '--simular' in sys.argv
    csv_dir = sys.argv[sys.argv.index('--csv-dir') + 1] if '--csv-dir' in sys.argv else None
    commits = git('rev-list', '--all').decode().split()
    velhos = set()
    exprs = []
    if simular:
        sys.path.insert(0, str(RAIZ / 'seguranca'))
        import limpar_historico as L
        if '--como-merge' in sys.argv:
            # Antes do merge: o HEAD desta branch faz o papel do commit de merge na main (mesma árvore).
            cabeca = git('rev-parse', 'HEAD').decode().strip()
            velhos = set(commits) - {cabeca}
        else:
            ref = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else None
            velhos = L.antigos(L.referencia(ref))
        exprs = expressoes()
    nomes = dicionario_nomes(csv_dir)
    blobs = {}
    for c in commits:
        for ln in git('ls-tree', '-r', c).decode('utf-8', 'replace').splitlines():
            meta, caminho = ln.split('\t', 1)
            if simular and c in velhos and L.cobre(caminho):
                continue
            blobs.setdefault(meta.split()[2], caminho)
    tot = collections.defaultdict(collections.Counter)
    cpf_qualquer = 0
    for blob, caminho in blobs.items():
        b = git('cat-file', 'blob', blob)
        for p, r in exprs:
            b = p.sub(r, b)
        cpf_qualquer += len(CPF.findall(b))
        if not DADOS.match(caminho):
            continue
        g = grupo(caminho)
        t = b.decode('utf-8', 'replace')
        try:
            textos = list(_textos(json.loads(t))) if caminho.endswith('.json') else [t]
        except ValueError:
            textos = [t]
        for x in textos:
            tot[g].update({k: v for k, v in contar(x).items() if v})
            tot[g]['listas'] += len(MARCADORES.findall(x))
        if nomes is not None:
            # Nos shards, nome de credor PF só conta no HISTÓRICO: a razão social de empresa (CNPJ) é pública,
            # mesmo quando contém o nome do dono.
            if g == 'shards':
                try:
                    textos = [z[3] for pk in json.loads(t).values() for z in pk.get('rows', [])
                              if isinstance(z, list) and len(z) > 3 and isinstance(z[3], str)]
                except (ValueError, AttributeError):
                    pass
            tot[g]['nome_pf'] += sum(len(nomes.findall(x)) for x in textos)
    print(f'{"SIMULAÇÃO pós-limpeza" if simular else "Histórico atual"}: {len(commits)} commits, {len(blobs)} versões de arquivo'
          f'{"" if nomes is not None else " (sem CSV local: nome_pf não checado)"}')
    print(f'  CPF formatado em qualquer arquivo (inclusive código): {cpf_qualquer}')
    print('  ' + 'grupo'.ljust(24) + ''.join(k.rjust(10) for k in CAMPOS))
    for g, _ in GRUPOS:
        print('  ' + g.ljust(24) + ''.join(str(tot[g][k]).rjust(10) for k in CAMPOS))
    sujo = cpf_qualquer or any(tot[g][k] for g in tot for k in CAMPOS)
    sys.exit(1 if sujo else 0)


if __name__ == '__main__':
    main()

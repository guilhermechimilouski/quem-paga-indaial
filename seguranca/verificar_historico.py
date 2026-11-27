"""Conta dados pessoais em TODAS as versões de TODOS os commits (git rev-list --all). Só lê, nunca altera.
Mostra só contagens, nunca valores.

    python seguranca/verificar_historico.py              situação atual do histórico
    python seguranca/verificar_historico.py --simular    como o histórico fica DEPOIS de limpar_historico.py
                                                         (simulação em memória, sem reescrever nada)
Tem que dar tudo 0 depois da limpeza.
"""
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from prefeitura.privacidade import MARCADORES, _textos, contar  # noqa: E402

DADOS = re.compile(r'^(docs|dados)/.*\.(json|html|js|txt|xml|csv)$')
SHARD = re.compile(r'^docs/prefeitura/dd/\d{4}/s\d\.json$')
CPF = re.compile(rb'\b\d{3}\.\d{3}\.\d{3}-\d{2}\b')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, check=True).stdout


def expressoes():
    linhas = Path('seguranca/expressoes_filter_repo.txt').read_text(encoding='utf-8').splitlines()
    return [(re.compile(l[6:].split('==>')[0].encode()), l.split('==>')[1].encode()) for l in linhas if l.startswith('regex:')]


def main():
    simular = '--simular' in sys.argv
    commits = git('rev-list', '--all').decode().split()
    velhos = set()
    if simular:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import limpar_historico as L
        velhos = L.antigos(L.referencia())
        exprs = expressoes()
    blobs = {}  # blob -> caminho
    for c in commits:
        for ln in git('ls-tree', '-r', c).decode('utf-8', 'replace').splitlines():
            meta, caminho = ln.split('\t', 1)
            if simular and c in velhos and SHARD.match(caminho):
                continue
            blobs.setdefault(meta.split()[2], caminho)
    tot = collections.Counter()
    for blob, caminho in blobs.items():
        b = git('cat-file', 'blob', blob)
        if simular:
            for p, r in exprs:
                b = p.sub(r, b)
        tot['cpf_formatado_qualquer_arquivo'] += len(CPF.findall(b))
        if not DADOS.match(caminho):
            continue
        t = b.decode('utf-8', 'replace')
        try:
            textos = list(_textos(json.loads(t))) if caminho.endswith('.json') else [t]
        except ValueError:
            textos = [t]
        for x in textos:
            tot.update({k: v for k, v in contar(x).items() if v})
            tot['listas_de_pessoas'] += len(MARCADORES.findall(x))
    print(f'{"SIMULAÇÃO pós-limpeza" if simular else "Histórico atual"}: {len(commits)} commits, {len(blobs)} versões de arquivo')
    for k in ('cpf_formatado_qualquer_arquivo', 'cpf', 'cnh', 'telefone', 'placa', 'listas_de_pessoas'):
        print(f'  {k}: {tot[k]}')
    sys.exit(1 if any(tot.values()) else 0)


if __name__ == '__main__':
    main()

"""Limpeza do histórico. NÃO RODE sem o "APROVADO" do dono do repositório.

Rode num clone NOVO (nunca na pasta de trabalho do coletor), DEPOIS do merge do PR na main:
    python seguranca/limpar_historico.py [--ref <commit>] [--csv-dir <pasta com os CSVs de empenhos>]

O que faz, numa única reescrita:
1. Commit de referência: o commit de merge (ou squash) na main que grava de uma vez TODOS os shards
   docs/prefeitura/dd/<ano>/s<N>.json já redigidos. Sem --ref, é o mais recente commit da linha principal
   (first-parent) cujo diff grava todos os shards atuais. "Rebase and merge" não serve: nenhum commit sozinho grava todos.
   Antes de reescrever, confere que os shards desse commit estão LIMPOS (zero CPF, CNH, telefone, placa, listas e,
   se houver CSV local, nome de credor pessoa física). Se não estiverem, para sem mexer em nada.
2. Em todo commit que NÃO descende da referência (anteriores, paralelos e os próprios commits da branch do PR),
   apaga os caminhos cobertos (cobre(): os shards s<N>.json e, se preciso, os de EXTRA). index.json e sl.json ficam:
   não têm histórico de empenho (texto livre) e a verificação deu zero neles em todos os commits.
3. Aplica seguranca/expressoes_filter_repo.txt (--replace-text) em todos os blobs restantes.
4. Mostra o hash da árvore do último commit antes e depois: tem que ser IGUAL.

Requer: pip install git-filter-repo==2.47.0
"""
import json
import re
import subprocess
import sys
from pathlib import Path

SHARD = re.compile(r'^docs/prefeitura/dd/\d{4}/s\d\.json$')
EXPRESSOES = 'seguranca/expressoes_filter_repo.txt'
# Outros caminhos que também saem dos commits antigos, se a verificação achar dado pessoal neles.
# Medido em 27/11/2026: index.json, sl.json, docs/prefeitura/*.json e dados/brutos/*.json deram zero em todos os commits.
EXTRA = []


def cobre(caminho):
    """True se o caminho é apagado dos commits que não descendem do commit de referência."""
    return bool(SHARD.match(caminho)) or any(re.match(x, caminho) for x in EXTRA)


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True, encoding='utf-8').stdout.strip()


def _shards(rev):
    return {f for f in git('ls-tree', '-r', '--name-only', rev, 'docs/prefeitura/dd').splitlines() if SHARD.match(f)}


def _grava_todos(c, atuais):
    tocados = {f for f in git('diff-tree', '--no-commit-id', '--name-only', '-r', '-m', '--first-parent', c).splitlines()
               if SHARD.match(f)}
    return atuais <= tocados


def referencia(ref=None):
    atuais = _shards('HEAD')
    if ref:
        ref = git('rev-parse', ref)
        if not _grava_todos(ref, atuais):
            sys.exit(f'PARADO: o commit {ref[:8]} não grava todos os shards atuais. Nada foi alterado.')
        return ref
    for c in git('rev-list', '--first-parent', 'HEAD').split():  # do mais novo para o mais antigo
        if _grava_todos(c, atuais):
            return c
    sys.exit('PARADO: nenhum commit da linha principal grava todos os shards. Faça o merge com "Create a merge commit" '
             'ou "Squash and merge" (não "Rebase and merge"). Nada foi alterado.')


def conferir_limpo(ref, csv_dir=None):
    """Zero dado pessoal nos shards do commit de referência (só contagens)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from prefeitura.privacidade import MARCADORES, _textos, contar
    from verificar_historico import dicionario_nomes
    nomes = dicionario_nomes(csv_dir)
    tot = {}
    for f in sorted(_shards(ref)):
        d = json.loads(git('show', f'{ref}:{f}'))
        for t in _textos(d):
            for k, v in contar(t).items():
                tot[k] = tot.get(k, 0) + v
            tot['listas'] = tot.get('listas', 0) + len(MARCADORES.findall(t))
        if nomes is not None:
            # nome de credor PF só conta no HISTÓRICO (razão social de empresa é pública), igual ao verificador
            hist = [z[3] for pk in d.values() for z in pk.get('rows', []) if isinstance(z, list) and len(z) > 3 and isinstance(z[3], str)]
            tot['nome_pf'] = tot.get('nome_pf', 0) + sum(len(nomes.findall(t)) for t in hist)
    sujo = {k: v for k, v in tot.items() if v}
    if sujo:
        sys.exit(f'PARADO: os shards do commit de referência {ref[:8]} ainda têm dado pessoal {sujo}. Nada foi alterado.')
    print(f'Shards do commit de referência {ref[:12]}: limpos{"" if nomes is not None else " (sem CSV: nomes não checados)"}')


def antigos(ref):
    todos = set(git('rev-list', '--all').split())
    descendentes = set(git('rev-list', '--ancestry-path', f'{ref}..HEAD').split()) | {ref}
    return todos - descendentes


def main():
    ref_arg = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else None
    csv_dir = sys.argv[sys.argv.index('--csv-dir') + 1] if '--csv-dir' in sys.argv else None
    if git('status', '--porcelain'):
        sys.exit('PARADO: há alterações não commitadas. Use um clone novo.')
    import git_filter_repo as fr  # só importa aqui: o resto do script roda sem o pacote (para revisão)
    ref = referencia(ref_arg)
    conferir_limpo(ref, csv_dir)
    velhos = {h.encode() for h in antigos(ref)}
    arvore = git('rev-parse', 'HEAD^{tree}')
    print(f'Commit de referência: {ref[:12]} | commits que perdem os shards: {len(velhos)} | árvore antes: {arvore}')

    def sem_shards(commit, _metadata):
        if commit.original_id in velhos:
            commit.file_changes = [c for c in commit.file_changes if not cobre(c.filename.decode('utf-8', 'replace'))]

    args = fr.FilteringOptions.parse_args(['--replace-text', EXPRESSOES, '--force'])
    fr.RepoFilter(args, commit_callback=sem_shards).run()
    depois = git('rev-parse', 'HEAD^{tree}')
    print(f'árvore depois: {depois} -> {"IGUAL (ok)" if depois == arvore else "DIFERENTE: NÃO FAÇA PUSH"}')
    sys.exit(0 if depois == arvore else 1)


if __name__ == '__main__':
    main()

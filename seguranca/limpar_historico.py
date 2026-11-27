"""Limpeza do histórico. NÃO RODE sem o "APROVADO" do dono do repositório.

Rode num clone NOVO (nunca na pasta de trabalho do coletor):
    python seguranca/limpar_historico.py

O que faz, numa única reescrita:
1. Acha o commit redigido de referência: o primeiro em HEAD com "Fase 1 (P0)" na mensagem. Confere que ele
   grava TODOS os shards docs/prefeitura/dd/<ano>/s<N>.json que existem hoje (se não, para sem mexer em nada).
2. Em todo commit que NÃO descende desse commit (os anteriores e também os paralelos, como commits do bot feitos
   na main enquanto o PR estava aberto), apaga os shards s<N>.json. index.json e sl.json ficam: não têm
   histórico de empenho (texto livre) e não são regravados no commit de referência.
3. Aplica seguranca/expressoes_filter_repo.txt (--replace-text) em todos os blobs restantes.
4. Mostra o hash da árvore do último commit antes e depois: tem que ser IGUAL.

Requer: pip install git-filter-repo==2.47.0
"""
import re
import subprocess
import sys

SHARD = re.compile(r'^docs/prefeitura/dd/\d{4}/s\d\.json$')
EXPRESSOES = 'seguranca/expressoes_filter_repo.txt'


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, check=True, encoding='utf-8').stdout.strip()


def referencia():
    refs = git('log', '--reverse', '--format=%H', '-F', '--grep=Fase 1 (P0)', 'HEAD').split()
    if not refs:
        sys.exit('PARADO: commit "Fase 1 (P0)" não encontrado em HEAD. Faça o merge antes (merge commit ou rebase).')
    ref = refs[0]
    tocados = {f for f in git('show', '--name-only', '--format=', '-m', '--first-parent', ref).splitlines() if SHARD.match(f)}
    atuais = {f for f in git('ls-tree', '-r', '--name-only', 'HEAD', 'docs/prefeitura/dd').splitlines() if SHARD.match(f)}
    if not atuais <= tocados:
        sys.exit(f'PARADO: o commit {ref[:8]} não grava {len(atuais - tocados)} shard(s) atuais. Nada foi alterado.')
    return ref


def antigos(ref):
    todos = set(git('rev-list', 'HEAD').split())
    descendentes = set(git('rev-list', '--ancestry-path', f'{ref}..HEAD').split()) | {ref}
    return todos - descendentes


def main():
    if git('status', '--porcelain'):
        sys.exit('PARADO: há alterações não commitadas. Use um clone novo.')
    import git_filter_repo as fr  # só importa aqui: o resto do script roda sem o pacote (para revisão)
    ref = referencia()
    velhos = {h.encode() for h in antigos(ref)}
    arvore = git('rev-parse', 'HEAD^{tree}')
    print(f'Commit de referência: {ref[:12]} | commits que perdem os shards: {len(velhos)} | árvore antes: {arvore}')

    def sem_shards(commit, _metadata):
        if commit.original_id in velhos:
            commit.file_changes = [c for c in commit.file_changes if not SHARD.match(c.filename.decode('utf-8', 'replace'))]

    args = fr.FilteringOptions.parse_args(['--replace-text', EXPRESSOES, '--force'])
    fr.RepoFilter(args, commit_callback=sem_shards).run()
    depois = git('rev-parse', 'HEAD^{tree}')
    print(f'árvore depois: {depois} -> {"IGUAL (ok)" if depois == arvore else "DIFERENTE: NÃO FAÇA PUSH"}')
    sys.exit(0 if depois == arvore else 1)


if __name__ == '__main__':
    main()

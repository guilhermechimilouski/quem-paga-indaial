# Limpeza do histórico do Git (dados pessoais nos empenhos)

> **Status: NÃO EXECUTADO.** Cada etapa marcada com 🔒 só acontece depois de um "APROVADO" do dono para aquela etapa.
> Nenhum arquivo desta pasta contém dado real: só expressões regulares e scripts.

## Por que

As versões antigas de `docs/prefeitura/dd/<ano>/s<N>.json`, anteriores à Fase 1, têm no campo "histórico" dos empenhos:
CPF, CNH, RG, telefone, placa, número de BO, e-mail pessoal e listas de nomes (atletas, alunos, proprietários).
Corrigir os arquivos atuais não basta, porque qualquer pessoa consegue abrir um commit antigo no GitHub.

## Como a limpeza funciona (`seguranca/limpar_historico.py`)

É uma única reescrita com `git filter-repo`, em duas camadas:

1. **Remoção dos shards antigos.** O commit de referência é o primeiro com "Fase 1 (P0)" na mensagem, que grava
   os 30 shards já redigidos. Em **todo commit que não descende dele**, os arquivos `docs/prefeitura/dd/<ano>/s<N>.json`
   são apagados. Isso inclui os commits anteriores e também os paralelos, como commits do bot feitos na main
   enquanto o PR estava aberto. Então nenhuma versão antiga desses shards sobra, e com ela somem os nomes,
   as listas de pessoas e os e-mails pessoais.
   - `index.json` e `sl.json` **ficam**. Eles não têm histórico de empenho (texto livre) e não são regravados no commit de
     referência. Apagar `docs/prefeitura/dd` inteiro dos commits antigos faria esses arquivos sumirem também da
     versão atual do site.
   - Commits antigos que só mexiam nos shards ficam vazios e o filter-repo os descarta (comportamento padrão).
2. **Expressões em todos os blobs** (`--replace-text seguranca/expressoes_filter_repo.txt`, 11 expressões: CPF,
   CNH, RG, BO, telefones e placas). Elas pegam o que sobra no próprio commit de referência: 2 telefones
   no formato "e-47 9…" que a primeira versão da redação deixou passar e a revisão corrigiu.

O script **para sem mexer em nada** se:
- não achar o commit de referência;
- o commit de referência não gravar todos os shards atuais;
- houver alteração não commitada.

## Prova (medida em 27/11/2026 com `seguranca/verificar_historico.py`, que só lê)

Varre todas as versões de todos os arquivos em `git rev-list --all`, em `docs/` e `dados/`, mais CPF formatado em
qualquer arquivo:

| | Histórico hoje | Depois da limpeza (simulação `--simular`) |
|---|---|---|
| CPF formatado (qualquer arquivo) | 41 | **0** |
| CPF | 41 | **0** |
| CNH | 28 | **0** |
| Telefone | 423 | **0** |
| Placa | 17.827 | **0** |
| Listas de pessoas | 108 | **0** |

**A versão atual não muda:** as 11 expressões dão 0 ocorrências em todos os arquivos versionados da versão
atual, e os shards atuais vêm do commit de referência ou de commits posteriores, que não são tocados. O script
imprime o hash da árvore do último commit antes e depois e sai com erro se forem diferentes.

## Ordem (definida pelo dono)

1. 🔒 **Merge** da branch `seguranca/correcoes-auditoria` na `main` por PR. Use "Create a merge commit" ou
   "Rebase and merge". Squash também funciona: o script confere o commit de referência e para se algo não bater.
2. **Desligar a tarefa agendada** (PowerShell como você mesmo, não precisa de admin):
   ```powershell
   Disable-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria'
   ```
   E no GitHub: Actions → cada workflow (Atualizar, Prefeitura, Vigia) → "…" → **Disable workflow**.
3. 🔒 **Limpeza**, num clone novo:
   ```powershell
   pip install git-filter-repo==2.47.0
   ```
   ```powershell
   cd $env:USERPROFILE\Documents; git clone https://github.com/guilhermechimilouski/quem-paga-indaial.git qpi-limpeza; cd qpi-limpeza
   ```
   ```powershell
   python seguranca/verificar_historico.py --simular
   ```
   (tem que dar tudo 0 antes de seguir)
   ```powershell
   git rev-parse "HEAD^{tree}" | Out-File -Encoding ascii ..\arvore_antes.txt; python seguranca/limpar_historico.py
   ```
   Verificação depois da reescrita (tudo tem que bater):
   ```powershell
   python seguranca/verificar_historico.py
   ```
   (CPF, CNH, telefone, placa e listas = 0 em `git rev-list --all`)
   ```powershell
   git rev-parse "HEAD^{tree}"; Get-Content ..\arvore_antes.txt
   ```
   (os dois hashes têm que ser iguais)
   ```powershell
   python -m testes.test_coletor
   ```
   🔒 Push (o filter-repo remove o `origin` de propósito):
   ```powershell
   git remote add origin https://github.com/guilhermechimilouski/quem-paga-indaial.git; git push --force --all origin
   ```
4. **Reclonar no PC.** Todos os hashes mudam, e a pasta atual fica incompatível. **Não** rode `git pull` nela.
   ```powershell
   cd $env:USERPROFILE\Documents; Rename-Item quem-paga-indaial quem-paga-indaial-ANTIGO
   ```
   ```powershell
   git clone https://github.com/guilhermechimilouski/quem-paga-indaial.git quem-paga-indaial
   ```
   Copie o que o Git não guarda (CSVs de entrada, `.env`, banco local):
   ```powershell
   Copy-Item -Recurse quem-paga-indaial-ANTIGO\entrada quem-paga-indaial\; Copy-Item quem-paga-indaial-ANTIGO\.env quem-paga-indaial\; Copy-Item quem-paga-indaial-ANTIGO\dados\radar.db quem-paga-indaial\dados\
   ```
   A tarefa agendada aponta para o caminho da pasta, que continua o mesmo, então não precisa recriá-la.
5. **Religar a tarefa** depois de rodar o `ATUALIZAR_DIARIO.bat` uma vez à mão e conferir o log:
   ```powershell
   Enable-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria'
   ```
   Reative também os workflows no GitHub (Actions → workflow → **Enable workflow**).

## Checklist pós-limpeza

- [ ] `main` no GitHub mostra os novos hashes, e o site abre normalmente.
- [ ] Apagar a branch remota `seguranca/correcoes-auditoria`, se ainda existir: ela guarda os commits antigos.
- [ ] **GitHub Support** (https://support.github.com/contact): pedir "remove cached views and dangling commits after
      a history rewrite (sensitive personal data)". Informe que o histórico foi reescrito com git filter-repo e cite
      os números dos PRs fechados: o GitHub mantém `refs/pull/*` e commits antigos acessíveis pelo hash, e só o suporte remove.
- [ ] **Forks**: https://github.com/guilhermechimilouski/quem-paga-indaial/forks. Se houver algum, ele guarda o histórico
      antigo. Peça ao dono do fork para apagar e cite o fork no chamado.
- [ ] Actions: apagar os artefatos de execuções antigas, se houver (execução → Artifacts → lixeira).
- [ ] Apagar `quem-paga-indaial-ANTIGO` e `qpi-limpeza`: as duas pastas têm o histórico antigo.
- [ ] Adicionar a entrada abaixo em `dados/correcoes.json` (aparece na página "Quem faz").

## Entrada para `dados/correcoes.json`

```json
[
  {
    "data": "AAAA-MM-DD (dia do force-push)",
    "texto": "Removemos dados pessoais (CPF, CNH, RG, telefone, placa, nº de BO, e-mail e listas de nomes) que vinham no texto do histórico dos empenhos da Prefeitura, inclusive das versões antigas do repositório. Valores, datas, categorias e empresas não mudaram. Pessoas físicas aparecem só como totais, sem nome nem histórico."
  }
]
```

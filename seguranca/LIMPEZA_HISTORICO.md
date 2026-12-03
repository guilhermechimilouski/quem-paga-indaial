# Limpeza do histórico do Git (dados pessoais nos empenhos)

> **Status: Executado em 01/12/2026 (filter-repo + force-push); pedido de remoção de cache e de refs/pull/1/head enviado ao GitHub Support em 01/12/2026; aguardando resposta.**
> O restante deste arquivo fica como registro de como a limpeza foi planejada e feita. Cada etapa marcada com 🔒 só
> aconteceu depois de um "APROVADO" do dono para aquela etapa.
> Nenhum arquivo desta pasta contém dado real: só expressões regulares e scripts. O dicionário de nomes é montado na
> hora, a partir dos CSVs locais (pasta `entrada\`, que nunca vai para o GitHub), e não é gravado.

## Por que

As versões antigas de `docs/prefeitura/dd/<ano>/s<N>.json` têm, no campo "histórico" dos empenhos:
- CPF, CNH, RG, telefone, placa, número de BO e e-mail pessoal;
- listas de nomes (atletas, alunos, proprietários) e nomes de credores pessoa física.

Isso vale para as versões anteriores à Fase 1 e também para as da própria branch do PR, que ainda tinham nomes.
Corrigir os arquivos atuais não basta, porque qualquer pessoa consegue abrir um commit antigo no GitHub.

## Como a limpeza funciona (`seguranca/limpar_historico.py`)

É uma única reescrita com `git filter-repo`:

1. **Commit de referência:** o **commit de merge (ou squash) do PR na main**. É o único que grava de uma vez os 30
   shards já redigidos; nenhum commit da branch grava todos. O script acha esse commit sozinho: é o mais recente da
   linha principal cujo diff grava todos os shards atuais. Também dá para informar com `--ref`.
   Antes de reescrever, o script **confere que os shards dele estão limpos**: zero CPF, CNH, telefone, placa e
   listas, e zero nome de credor pessoa física (com `--csv-dir`). Se não estiverem, para sem mexer em nada.
2. **Remoção dos shards antigos:** em todo commit que **não descende** da referência, os shards
   `docs/prefeitura/dd/<ano>/s<N>.json` são apagados. Isso inclui os anteriores, os paralelos (bot) e os próprios
   commits da branch do PR. Nenhuma versão antiga desses shards sobra.
   - Também foram varridos, em todos os commits: `dd/*/index.json`, `dd/*/sl.json`, `docs/prefeitura/*.json`,
     `dados/brutos/*.json` e o resto de `docs/` e `dados/`. **Deu zero em tudo**, então nenhum outro caminho precisa
     sair (`EXTRA = []` no script). `index.json` e `sl.json` ficam porque não são regravados no merge: apagá-los dos
     commits antigos faria o site atual perdê-los.
3. **Expressões em todos os blobs:** `--replace-text seguranca/expressoes_filter_repo.txt`, 11 expressões (CPF, CNH,
   RG, BO, telefones e placas) como segunda camada.
4. **Prova de que o site atual não muda:** o script imprime o hash da árvore do último commit antes e depois, e sai
   com erro se forem diferentes. As 11 expressões dão 0 ocorrências na versão atual.

**Modo escolhido: "Squash and merge" e apagar a branch depois.** Testado em 27/11/2026 num cenário local igual
(squash de `seguranca/correcoes-auditoria` sobre a main mais um commit de bot depois):
- o squash grava os 30 de 30 shards e tem a mesma árvore da branch;
- o script detectou sozinho o commit do squash como referência e conferiu que os shards dele estão limpos;
- `verificar_historico.py --simular` deu 0 em todos os grupos e colunas.

"Create a merge commit" também funcionaria; **"Rebase and merge" não** (o script para e avisa).
O `git filter-repo` em si não foi executado nesse teste.

Apagar a branch no GitHub **não** apaga os commits dela: o PR guarda uma cópia em `refs/pull/<número>/head`, que só
o GitHub Support remove (está no checklist). Um clone novo não baixa essa ref, então a limpeza local não depende dela.

## Prova (27/11/2026, `seguranca/verificar_historico.py`, que só lê)

Todas as versões de todos os arquivos em `git rev-list --all`. Nomes de agentes públicos que o site publica de propósito
(folha da Câmara, vereadores, assessores) não contam como nome de credor. Nos shards, nome de credor só conta no
histórico: razão social de empresa é pública.

| Shards (`dd/*/s*.json`) | Histórico hoje | Depois da limpeza (`--simular --como-merge`) |
|---|---|---|
| CPF | 41 | **0** |
| CNH | 28 | **0** |
| Telefone | 423 | **0** |
| Placa | 17.827 | **0** |
| Listas de pessoas | 108 | **0** |
| Nome de credor pessoa física | 1.219 | **0** |

Todos os outros grupos (`index.json`, `sl.json`, `docs/prefeitura/*.json`, `dados/brutos/*.json`, resto de
`docs/` e `dados/`): **0 em todas as colunas, hoje e depois**. CPF formatado em qualquer arquivo, inclusive código:
41 hoje, **0** depois.

Limitação: o dicionário de nomes só tem os credores pessoa física dos CSVs que estão no PC (hoje, só 2026). No
histórico isso não importa, porque os shards antigos saem inteiros. No site atual, um credor que só aparece em 2024 ou 2025
só é pego depois que os CSVs desses anos forem salvos em `entrada\empenhos\processados\` e você rodar
`python -m prefeitura.privacidade --aplicar 2024 2025`.

## Ordem (definida pelo dono)

1. 🔒 **Merge** do PR `seguranca/correcoes-auditoria` na `main` com **"Squash and merge"**, e apagar a branch.
2. **Desligar a tarefa agendada** (já feito em 27/11/2026) e, no GitHub, Actions → cada workflow → "…" → **Disable workflow**.
3. 🔒 **Limpeza**, num clone novo:
   ```powershell
   pip install git-filter-repo==2.47.0
   ```
   ```powershell
   cd $env:USERPROFILE\Documents; git clone https://github.com/guilhermechimilouski/quem-paga-indaial.git qpi-limpeza; cd qpi-limpeza
   ```
   Simulação (tem que dar tudo 0 antes de seguir):
   ```powershell
   python seguranca/verificar_historico.py --simular --csv-dir $env:USERPROFILE\Documents\quem-paga-indaial\entrada\empenhos
   ```
   Reescrita:
   ```powershell
   git rev-parse "HEAD^{tree}" | Out-File -Encoding ascii ..\arvore_antes.txt; python seguranca/limpar_historico.py --csv-dir $env:USERPROFILE\Documents\quem-paga-indaial\entrada\empenhos
   ```
   Verificação depois da reescrita (CPF, CNH, telefone, placa, listas e nomes = 0 em `git rev-list --all`):
   ```powershell
   python seguranca/verificar_historico.py --csv-dir $env:USERPROFILE\Documents\quem-paga-indaial\entrada\empenhos
   ```
   Os dois hashes têm que ser iguais:
   ```powershell
   git rev-parse "HEAD^{tree}"; Get-Content ..\arvore_antes.txt
   ```
   ```powershell
   python -m testes.test_coletor
   ```
   🔒 **Push.** Antes, desative o ruleset: Settings → Rules → `proteger-main` → Enforcement status → **Disabled**.
   O filter-repo remove o `origin` de propósito.
   ```powershell
   git remote add origin https://github.com/guilhermechimilouski/quem-paga-indaial.git; git push --force --all origin
   ```
   Depois, volte o ruleset para **Active**.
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
   Refaça o passo A2 do `SEGURANCA_PASSOS_MANUAIS.md` (credencial só deste repositório) na pasta nova.
5. **Religar a tarefa** depois de rodar o `ATUALIZAR_DIARIO.bat` uma vez à mão e conferir o log:
   ```powershell
   Enable-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria'
   ```
   Reative os workflows no GitHub (Actions → workflow → **Enable workflow**).

## Checklist pós-limpeza

- [ ] `main` no GitHub mostra os novos hashes, e o site abre normalmente.
- [ ] Ruleset `proteger-main` de volta em **Active**.
- [ ] Apagar a branch remota `seguranca/correcoes-auditoria`, se ainda existir: ela guarda os commits antigos.
- [ ] **GitHub Support** (https://support.github.com/contact): pedir "remove cached views and dangling commits after
      a history rewrite (sensitive personal data)". Informe que o histórico foi reescrito com git filter-repo e cite
      o número do PR. Com squash, os commits da branch continuam acessíveis por `refs/pull/<número>/head` e pelo
      hash, e só o suporte remove. **Este item é obrigatório neste caso.**
- [ ] **Forks**: https://github.com/guilhermechimilouski/quem-paga-indaial/forks. Se houver algum, ele guarda o histórico antigo.
- [ ] Actions: apagar os artefatos de execuções antigas, se houver (execução → Artifacts → lixeira).
- [ ] Apagar `quem-paga-indaial-ANTIGO` e `qpi-limpeza`: as duas pastas têm o histórico antigo.
- [ ] Adicionar a entrada abaixo em `dados/correcoes.json` (aparece na página "Quem faz").

## Entrada para `dados/correcoes.json`

```json
[
  {
    "data": "AAAA-MM-DD (dia do force-push)",
    "texto": "Removemos dados pessoais (CPF, CNH, RG, telefone, placa, nº de BO, e-mail, listas de nomes e nomes de pessoas físicas que receberam pagamento) que vinham no texto do histórico dos empenhos da Prefeitura, inclusive das versões antigas do repositório. Valores, datas, categorias e empresas não mudaram. Pessoas físicas aparecem só como totais, sem nome nem histórico."
  }
]
```

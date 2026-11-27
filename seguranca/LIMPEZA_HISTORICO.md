# Limpeza do histórico do Git (dados pessoais nos empenhos)

> **Status: NÃO EXECUTADO.** Só rode depois de responder "APROVADO" para esta ação.
> Este arquivo não contém nenhum dado real, só expressões regulares.

## Por que

Versões antigas de `docs/prefeitura/dd/*/s*.json` (antes da Fase 1) têm, no campo "histórico" dos empenhos,
CPF, CNH, RG, telefone, placa, número de BO, e-mail e listas de pessoas. Corrigir os arquivos atuais não basta:
qualquer pessoa consegue abrir um commit antigo no GitHub.

Medição feita com `seguranca/expressoes_filter_repo.txt` em todos os blobs de `main` (399 blobs, 25 commits):

| Expressão (linha) | O que remove | Ocorrências no histórico | Na versão atual |
|---|---|---|---|
| 1 | CPF com rótulo | 36 | 0 |
| 2 | CPF formatado | 41 | 0 |
| 3 | CNH / habilitação | 28 | 0 |
| 4 | RG / identidade | 2 | 0 |
| 5 | Boletim de ocorrência | 168 | 0 |
| 6 | Telefone com rótulo | 610 | 0 |
| 7 | Telefone com DDD | 712 | 0 |
| 8 | Celular 9dddd-dddd | 92 | 0 |
| 9 | Placa com a palavra "placa" | 11.950 | 0 |
| 10 | Placa Mercosul | 11.665 | 0 |
| 11 | Placa padrão antigo | 3.639 | 0 |

**Zero na versão atual** significa que a reescrita não altera nenhum arquivo do último commit (o site fica idêntico).
A verificação 4 abaixo confirma isso pelo hash da árvore.

Limitação: e-mails pessoais e listas de pessoas ("ATLETAS: …") não têm expressão segura para o histórico inteiro
(pegariam e-mails legítimos no código e no site). Eles continuam nas versões antigas. Se quiser remover também,
a alternativa é uma 2ª passada só nos shards com `--file-info-callback` usando `prefeitura.privacidade.redigir`.
Me peça e eu preparo.

## Ordem

1. Fazer merge da branch `seguranca/correcoes-auditoria` na `main` (por PR), para o último commit já estar limpo.
2. Pausar o coletor: Agendador de Tarefas do Windows → desativar a tarefa do `ATUALIZAR_DIARIO.bat`;
   no GitHub, em Actions → cada workflow → "…" → **Disable workflow** (atualizar, prefeitura, vigia).
3. Rodar a limpeza (abaixo) num clone novo.
4. Verificar.
5. Force-push (precisa de "APROVADO").
6. Pós-limpeza (checklist).

## Comandos (PowerShell, no seu PC)

```powershell
pip install git-filter-repo==2.47.0
```

```powershell
cd $env:USERPROFILE\Documents; git clone https://github.com/guilhermechimilouski/quem-paga-indaial.git qpi-limpeza; cd qpi-limpeza
```

```powershell
git rev-parse "HEAD^{tree}" | Out-File -Encoding ascii ..\arvore_antes.txt
```

```powershell
git filter-repo --replace-text seguranca\expressoes_filter_repo.txt --force
```

O filter-repo remove o `origin` de propósito. Então:

```powershell
git remote add origin https://github.com/guilhermechimilouski/quem-paga-indaial.git
```

## Verificação (antes do push)

1. CPF formatado em todo o histórico (tem que dar 0):
   ```powershell
   (git log --all -p | Select-String -Pattern '\b\d{3}\.\d{3}\.\d{3}-\d{2}\b').Count
   ```
2. CNH com número (tem que dar 0):
   ```powershell
   (git log --all -p | Select-String -Pattern 'CNH\D{0,15}\d{5,}').Count
   ```
3. Varredura do site atual (tem que mostrar tudo 0):
   ```powershell
   python -m prefeitura.privacidade --varrer
   ```
4. Último commit inalterado (os dois hashes têm que ser iguais):
   ```powershell
   git rev-parse "HEAD^{tree}"; Get-Content ..\arvore_antes.txt
   ```
5. Testes: `python -m testes.test_coletor`

## Push (só depois de "APROVADO")

```powershell
git push --force --all origin
```

```powershell
git push --force --tags origin
```

## O que muda para você

- **Todos os hashes de commit mudam.** Links para commits antigos deixam de funcionar.
- A pasta atual `Documents\quem-paga-indaial` fica incompatível. **Não** rode `git pull` nela (ia misturar o histórico velho de volta).
- Antes de apagar a pasta antiga, copie o que o Git não guarda: `entrada\` (CSVs), `.env`, `dados\radar.db`, logs.

Reclonar:

```powershell
cd $env:USERPROFILE\Documents; Rename-Item quem-paga-indaial quem-paga-indaial-ANTIGO
```

```powershell
git clone https://github.com/guilhermechimilouski/quem-paga-indaial.git quem-paga-indaial
```

```powershell
Copy-Item -Recurse quem-paga-indaial-ANTIGO\entrada quem-paga-indaial\; Copy-Item quem-paga-indaial-ANTIGO\.env quem-paga-indaial\; Copy-Item quem-paga-indaial-ANTIGO\dados\radar.db quem-paga-indaial\dados\
```

Depois de testar o `ATUALIZAR_DIARIO.bat` uma vez manualmente, apague `quem-paga-indaial-ANTIGO` **e** `qpi-limpeza`
(as duas pastas têm o histórico antigo).

## Checklist pós-limpeza

- [ ] Force-push feito e `main` no GitHub mostra os novos hashes.
- [ ] Reativar os workflows (Actions → workflow → **Enable workflow**) e a tarefa agendada.
- [ ] **GitHub Support**: abrir https://support.github.com/contact, escolher o repositório e pedir
      "remove cached views and references to old commits after a history rewrite (sensitive personal data)".
      Informe que o histórico foi reescrito com git filter-repo. O GitHub mantém commits antigos acessíveis pelo hash
      até fazer o garbage collection. Só o suporte remove isso.
- [ ] **Forks**: abrir https://github.com/guilhermechimilouski/quem-paga-indaial/forks. Se existir algum, ele guarda
      o histórico antigo. Peça ao dono para apagar ou reclonar e informe ao suporte no mesmo chamado.
- [ ] Pull requests antigos fechados também seguram commits antigos. Cite-os no chamado do suporte.
- [ ] Actions: em cada execução antiga com artefatos, apagar os artefatos (Actions → execução → Artifacts → lixeira).
- [ ] Apagar as pastas locais com o histórico antigo (acima).
- [ ] Adicionar a entrada abaixo em `dados/correcoes.json` (aparece na página "Quem faz").

## Entrada para `dados/correcoes.json`

```json
[
  {
    "data": "AAAA-MM-DD (dia do force-push)",
    "texto": "Removemos dados pessoais (CPF, CNH, RG, telefone, placa, nº de BO, e-mail e listas de nomes) que vinham no texto do histórico dos empenhos da Prefeitura. Os valores, datas, categorias e empresas não mudaram. Pessoas físicas aparecem só como totais, sem nome nem histórico. O histórico do repositório também foi limpo."
  }
]
```

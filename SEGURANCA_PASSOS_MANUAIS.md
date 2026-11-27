# Passos manuais de segurança (só você consegue fazer)

> Este arquivo pode sair do repositório depois que você terminar. Não tem nenhum segredo.
> Faça na ordem: **C** (configurações rápidas), depois **A** (token), depois **B** (proteção da main).
> Os nomes dos menus podem variar um pouco porque o GitHub muda a interface. Se algo não bater, me mande um print.

---

## C) Proteções da conta e do repositório (5 minutos)

### C1. Secret scanning, push protection e Dependabot
1. Abra https://github.com/guilhermechimilouski/quem-paga-indaial/settings/security_analysis
   (Settings → no menu da esquerda, **Code security** / "Advanced Security").
2. Ative, clicando em **Enable** em cada linha:
   - **Dependency graph** (pré-requisito do Dependabot);
   - **Dependabot alerts**;
   - **Dependabot security updates**;
   - **Secret scanning** (ou "Secret Protection");
   - **Push protection** (fica dentro de Secret scanning): bloqueia um push que contenha token ou senha;
   - **Private vulnerability reporting**: deixa alguém reportar falha em particular (usado no SECURITY.md da Fase 5).
3. Em repositório público, alguns já vêm ligados. Confira que todos aparecem como "Enabled" / "Disable" (botão de desligar).

### C2. E-mail privado
1. Abra https://github.com/settings/emails
2. Marque **Keep my email addresses private**. Os commits feitos pelo site passam a usar `…@users.noreply.github.com`.
3. **Cuidado com "Block command line pushes that expose my email".** Se o e-mail do bot (`quempagaindaial@gmail.com`)
   estiver cadastrado nessa mesma lista de e-mails da sua conta, essa opção vai **recusar todos os pushes do
   ATUALIZAR_DIARIO.bat**, que commita com esse e-mail. Então:
   - se `quempagaindaial@gmail.com` **não** está na lista: pode marcar a opção;
   - se **está**: deixe a opção desmarcada, ou me peça para trocar o e-mail do bot pelo endereço noreply.
4. No PC, seus commits manuais já usam o endereço noreply (`git config --global user.email`). Nada a fazer.

---

## A) Token só para este repositório (no lugar da sua conta inteira)

Hoje o Git do PC empurra com a credencial da sua conta inteira: ela abre **todos** os seus repositórios e
configurações. A ideia é que o `ATUALIZAR_DIARIO.bat` use um token que só escreve neste repositório e expira.

### A1. Criar o token (fine-grained)
1. Abra https://github.com/settings/personal-access-tokens/new
   (foto de perfil → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → **Generate new token**).
2. **Token name:** `quem-paga-indaial PC`.
3. **Expiration:** 90 dias. O GitHub avisa por e-mail antes de expirar. Anote no calendário para renovar.
4. **Resource owner:** sua conta.
5. **Repository access:** **Only select repositories** → escolha `guilhermechimilouski/quem-paga-indaial`.
6. **Permissions** → **Repository permissions** → **Contents: Read and write**.
   ("Metadata: Read-only" entra sozinho e é obrigatório.) Não marque mais nada, principalmente **não** marque
   *Workflows* nem *Administration*.
7. **Generate token** e copie o valor (`github_pat_…`). Ele só aparece uma vez. Não cole em chat, arquivo ou e-mail.

### A2. Fazer o Git deste projeto usar o token (Git Credential Manager do Windows)
Abra o PowerShell **na pasta do projeto**:

```powershell
cd $env:USERPROFILE\Documents\quem-paga-indaial
```

Faça o Git guardar uma credencial **só para este repositório** (separada da sua conta). Isso vale só para esta pasta:

```powershell
git config --local credential.https://github.com.useHttpPath true
```

Force o pedido de credencial agora, com você na frente do computador:

```powershell
git fetch origin
```

Na janela do **Git Credential Manager** que abrir, escolha a aba/opção **Token** (não "Browser" ou "Sign in with
your browser") e cole o token. Se aparecer um campo de usuário e senha: usuário `guilhermechimilouski` e senha = token.

Confira se ficou salvo (tem que listar sem pedir nada):

```powershell
git ls-remote origin HEAD
```

Confira que o push também funciona sem pedir nada (`--dry-run` não envia nada):

```powershell
git push --dry-run origin HEAD:refs/heads/teste-token
```

Como o token não tem a permissão *Workflows*, qualquer push real que altere `.github/workflows/` feito com ele
vai ser recusado pelo GitHub. É o esperado: mudanças em workflow você faz pelo site ou por PR.

Onde fica: Painel de Controle → **Gerenciador de Credenciais** → **Credenciais do Windows** → item
`git:https://github.com/guilhermechimilouski/quem-paga-indaial.git`. Os outros itens `git:https://github.com` são
da sua conta para os outros repositórios. Pode deixá-los.

Quando o token expirar: o log do `.bat` mostra erro de autenticação no `git push`. Gere outro (A1), apague o
item acima no Gerenciador de Credenciais e rode `git fetch origin` de novo para colar o novo.

> Importante: a tarefa agendada roda escondida e **não consegue mostrar** a janela de credencial. Por isso o
> `git fetch origin` acima tem que ser feito à mão uma vez.

---

## B) Ruleset na main

### O que proteger sempre (sem trade-off)
1. Abra https://github.com/guilhermechimilouski/quem-paga-indaial/settings/rules → **New ruleset** → **New branch ruleset**.
2. **Ruleset name:** `proteger-main`. **Enforcement status:** **Active**.
3. **Target branches** → **Add target** → **Include default branch**.
4. Marque:
   - **Restrict deletions**;
   - **Block force pushes**;
   - **Require status checks to pass** → **Add checks** → digite `guarda` e escolha o check.
     Ele só aparece depois que o workflow `guarda` rodar uma vez, ou seja, depois do primeiro PR ou push com ele.
     Marque também **Require branches to be up to date before merging**.
5. **Create**.

> A limpeza do histórico precisa de **force push**. Na hora dela, mude o ruleset para **Disabled**, faça o push e
> volte para **Active**. Isso está no checklist do `seguranca/LIMPEZA_HISTORICO.md`.

### "PR obrigatório com 1 aprovação" e o bypass: o trade-off
Marcar **Require a pull request before merging** com **Required approvals: 1** tem três consequências que você
precisa decidir:

1. **O GitHub não deixa você aprovar o próprio PR.** Sozinho no projeto, com 1 aprovação obrigatória, nenhum PR seu
   entra, a não ser que você esteja na lista de bypass ou convide outra pessoa como revisora.
2. **O `ATUALIZAR_DIARIO.bat` empurra direto na main.** Com PR obrigatório, esse push é recusado e o site para
   de atualizar. A mesma coisa acontece com os workflows `atualizar.yml` e `prefeitura.yml`, que também fazem `git push` na main.
3. **Bypass para o coletor = bypass para você.** O token do PC age como a sua conta. Se você puser
   "Repository admin" no bypass para o `.bat` funcionar, o token também passa por cima de tudo, inclusive para
   empurrar código. A proteção fica só no papel. O check `guarda` continua avisando depois do push, mas não impede.
   O GitHub Actions também pode não aparecer como opção de bypass em repositório pessoal. Se não aparecer, os dois
   workflows citados no item 2 param.

**Opção 1 (simples, recomendada agora):** PR obrigatório com **0 aprovações**, check `guarda` obrigatório,
bypass **só** para "Repository admin" no modo **"For pull requests only"** (se a interface oferecer). O coletor
continua funcionando e o `guarda` acusa qualquer commit do bot fora de `docs/` e `dados/`.
Trade-off: a proteção contra um token roubado é limitada: o check detecta, mas não impede.

**Opção 2 (mais forte, dá mais trabalho, faço se você pedir):** o coletor deixa de publicar na main.
- O `.bat` e os workflows empurram numa branch **`dados`**, que não é protegida.
- Um workflow novo, disparado por push na `dados`, roda o mesmo `guarda` (só `docs/` e `dados/`, testes,
  sanidade) e, se passar, faz o merge na main usando um **GitHub App** seu (com Contents: write, chave guardada
  como segredo do repositório).
- **Só esse App** fica no bypass do ruleset. Você e o token do PC **não**.
- A main passa a aceitar só PR (com 1 aprovação, se houver revisor) ou o App depois da validação.
- Assim, um token do PC roubado só consegue escrever na branch `dados`, e o que chega à main passou pelo `guarda` antes.

---

## Depois de fazer
Me diga quais passos fez (A, B opção 1 ou 2, C). Eu atualizo o README (Fase 5) só com o que de fato está ligado.

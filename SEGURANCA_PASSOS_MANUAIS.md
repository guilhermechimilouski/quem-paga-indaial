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
3. Na mesma página, logo abaixo de "Keep my email addresses private", o GitHub mostra o seu endereço noreply:
   *"…we will use `ID+guilhermechimilouski@users.noreply.github.com` when performing web-based Git operations…"*.
   O número antes do `+` é o seu **ID** de usuário. Também dá para ver o ID em
   https://api.github.com/users/guilhermechimilouski (campo `"id"`).
4. Os commits automáticos (`ATUALIZAR_DIARIO.bat` e `AGENDAR.bat`) passam a usar **esse mesmo endereço noreply**, com o
   nome "Quem paga, Indaial? (atualização automática)". Confira se o endereço nos dois `.bat` é igual ao da página:
   ```powershell
   Select-String -Path ATUALIZAR_DIARIO.bat, AGENDAR.bat -Pattern 'users.noreply.github.com'
   ```
   ```powershell
   git config --global user.email
   ```
5. Agora pode marcar também **Block command line pushes that expose my email**: nenhum commit automático usa mais o
   Gmail do projeto.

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

## B) Ruleset na main (você trabalha sozinho: sem aprovação obrigatória)

Escolha: proteger a main contra **reescrita e apagamento**, sem exigir PR nem aprovação, sem bypass para ninguém. O
workflow `guarda` roda em todo push como **alarme**: se falhar, o GitHub manda e-mail.

### B1. Criar o ruleset
1. Abra https://github.com/guilhermechimilouski/quem-paga-indaial/settings/rules → **New ruleset** → **New branch ruleset**.
2. **Ruleset name:** `proteger-main`. **Enforcement status:** **Active**.
3. **Bypass list:** deixe **vazia** (não adicione ninguém, nem "Repository admin").
4. **Target branches** → **Add target** → **Include default branch**.
5. Em **Rules**, marque só:
   - **Restrict deletions**;
   - **Block force pushes**.

   **Não** marque "Require a pull request before merging" nem "Require status checks to pass". Com eles, os pushes
   diretos do `ATUALIZAR_DIARIO.bat` e dos workflows `atualizar.yml` e `prefeitura.yml` seriam recusados, e o site
   pararia de atualizar.
6. **Create**.

> A limpeza do histórico precisa de **force push**. Na hora dela, mude o ruleset para **Disabled**, faça o push e
> volte para **Active** (Settings → Rules → `proteger-main` → Enforcement status). Isso está no checklist do
> `seguranca/LIMPEZA_HISTORICO.md`.

### B2. Receber o alarme por e-mail
1. Abra https://github.com/settings/notifications → seção **System** → **Actions**.
2. Marque **Email** e **Only notify for failed workflows**.
3. O e-mail chega quando falha uma execução **disparada por você**. Isso inclui os pushes do `.bat`, que usa o seu token.

### O que essa opção NÃO protege
1. O `guarda` só **avisa depois**: um push com código malicioso, ou com dado pessoal, já entra na main e no site antes do e-mail chegar.
2. Quem tiver o seu token ou a sua conta pode empurrar qualquer coisa, inclusive código e workflows (o token do item A não tem permissão de workflow), e apagar o próprio alarme no mesmo push.
3. Pushes feitos pelos workflows com o token interno do GitHub (`atualizar.yml`, `prefeitura.yml`) não disparam o `guarda`, porque o GitHub não roda workflows a partir deles. Esses dois ficam sem alarme.

A alternativa mais forte, se um dia quiser: o coletor publica numa branch `dados`, um workflow valida e faz o merge
usando um GitHub App, e só esse App fica no bypass de uma main com PR obrigatório.

---

## Depois de fazer
Me diga quais passos fez (A, B, C). Eu atualizo o README (Fase 5) só com o que de fato está ligado.

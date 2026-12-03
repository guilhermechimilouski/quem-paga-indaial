# Passos manuais de segurança (só você consegue fazer)

> Sem segredos neste arquivo. Atualizado em 03/12/2026.
> Os nomes dos menus podem variar um pouco porque o GitHub muda a interface.

## Estado atual

| Item | Estado |
|---|---|
| Token do PC (`quem-paga-indaial PC`, fine-grained) | **Em uso.** Só este repositório; Contents: Read and write; sem Workflows nem Administration |
| Criado em / vence em | **02/12/2026 / 02/03/2027** (90 dias). Confira a data exata em https://github.com/settings/personal-access-tokens |
| Credencial geral `git:https://github.com` no Windows | **Removida** em 03/12/2026 |
| Teste do token | Feito em 03/12/2026: push que altera `.github/workflows/` é **recusado**; push de conteúdo é **aceito** |
| Ruleset `proteger-main` | **Ativo**: impede apagar a `main` e force push; sem bypass; não exige PR |
| Workflow `guarda` | Roda em todo push e PR para a `main` (bot só em `docs/` e `dados/`, testes, XSS no Chrome, sanidade) |

---

## ⏰ Renovar o token (até 02/03/2027)

Coloque um lembrete no calendário para **23/02/2027** (uma semana antes). O GitHub também avisa por e-mail.
Se vencer, o `atualizacao_log.txt` mostra erro de autenticação no `git push` e o site para de atualizar (o
`vigia.yml` manda e-mail depois de 2 dias).

1. Abra https://github.com/settings/personal-access-tokens → `quem-paga-indaial PC` → **Regenerate token**
   (ou crie outro igual: Only select repositories → `quem-paga-indaial`; Contents: Read and write; nada mais).
   Expiração: 90 dias. Copie o valor (`github_pat_…`); não cole em chat, arquivo ou e-mail.
2. Painel de Controle → **Gerenciador de Credenciais** → **Credenciais do Windows** → apague
   `git:https://github.com/guilhermechimilouski/quem-paga-indaial.git`.
3. Na pasta do projeto, com você na frente do PC:
   ```powershell
   git -C $env:USERPROFILE\Documents\quem-paga-indaial fetch origin
   ```
   Na janela do Git Credential Manager escolha **Token** (não "Browser") e cole o token novo.
4. Confira que não pede nada:
   ```powershell
   git -C $env:USERPROFILE\Documents\quem-paga-indaial push --dry-run origin HEAD:refs/heads/teste-token
   ```
5. Atualize as datas da tabela acima e o lembrete do próximo vencimento.

> A tarefa agendada roda escondida e não consegue mostrar a janela de credencial: o passo 3 tem que ser à mão.

## Mudanças em workflows

O token do PC não pode alterar `.github/workflows/`, e a credencial geral não existe mais. Para mudar um workflow:
edite pelo site do GitHub numa branch nova e abra um PR (o `guarda` roda no PR). **Não** use
`git -c credential.useHttpPath=false push`: o Git Credential Manager pediria login e gravaria de novo a credencial
geral no Windows. Se fizer isso por engano, apague `git:https://github.com` no Gerenciador de Credenciais.

## Ruleset `proteger-main`

Settings → Rules → `proteger-main`. Regras: **Restrict deletions** e **Block force pushes**, alvo = branch padrão,
bypass vazio. Não marque "Require a pull request" nem "Require status checks": os pushes diretos do
`ATUALIZAR_DIARIO.bat` e dos workflows `atualizar.yml` e `prefeitura.yml` seriam recusados.

Só desative (Enforcement status → **Disabled**) para uma nova limpeza de histórico, e volte para **Active** logo
depois do push (checklist em `seguranca/LIMPEZA_HISTORICO.md`).

## Conferir de vez em quando

- https://github.com/guilhermechimilouski/quem-paga-indaial/settings/security_analysis: Dependency graph,
  Dependabot alerts e security updates, Secret scanning com Push protection e Private vulnerability reporting
  aparecem como ligados.
- https://github.com/settings/emails: **Keep my email addresses private** e **Block command line pushes that
  expose my email** marcados. Os `.bat` usam o endereço noreply com o nome "Quem paga, Indaial? (atualização automática)".
- https://github.com/settings/notifications → System → Actions: **Email** e **Only notify for failed workflows**.

## O que essas proteções NÃO cobrem

1. O `guarda` só **avisa depois**: um push ruim já entra na `main` e no site antes do e-mail chegar.
2. Quem tiver o token do PC consegue publicar conteúdo e código fora de `.github/workflows/` (o `guarda` acusa, mas
   depois). Quem tiver a sua conta consegue tudo: use autenticação em dois fatores.
3. Pushes feitos pelos workflows com o token interno do GitHub (`atualizar.yml`, `prefeitura.yml`) não disparam o
   `guarda`. Esses dois ficam sem alarme.

Alternativa mais forte, se um dia quiser: o coletor publica numa branch `dados`, um workflow valida e faz o merge
usando um GitHub App, e só esse App fica no bypass de uma `main` com PR obrigatório.

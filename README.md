# Quem paga, Indaial?

**https://quempagaindaial.com.br**

Monitor independente dos 13 vereadores de Indaial (SC), legislatura 2025–2028: quanto cada um custa (salário, assessores, diárias, encargos), presença, como vota, o que propõe e quais pedidos se repetem. Uma seção à parte mostra os gastos da Prefeitura: empenhos, contratações e servidores por vínculo.

Tudo vem de fontes oficiais e públicas:

- API de dados abertos da Câmara Municipal de Indaial (proposições, sessões)
- Relatórios do painel eletrônico de votação (PDF por sessão)
- Atas das sessões publicadas no site da Câmara
- Portal da Transparência da Câmara (folha de pagamento, diárias, despesas)
- Portal da Transparência da Prefeitura (empenhos e quadro de pessoal)
- PNCP, Portal Nacional de Contratações Públicas (contratações da Prefeitura)
- SICONFI, do Tesouro Nacional (despesa por função de Indaial e de cidades parecidas)

O site não dá nota, não apoia partido nem candidato e não recebe dinheiro de ninguém. Encontrou um erro? Escreva para **contato@quempagaindaial.com.br**.

## Como funciona

```
docs/                 site (GitHub Pages): index.html lê data.json
  data.json           todos os números do site, gerado automaticamente
coletor/              programa que coleta e calcula
  coletar.py          baixa API, PDFs de votação e atas
  agregar.py          transforma o que foi coletado em números
  importar.py         lê as planilhas de folha e diárias do Portal da Transparência
  manual_camara.py    lê os PDFs de votação e as atas baixados à mão
  manifesto.py        registra fonte, data e SHA-256 de cada exportação manual (dados/fontes.json)
  sanidade.py         checagem antes de publicar (formato, 13 vereadores, variações, zero dado pessoal)
  paginas.py          gera as páginas dos vereadores e o sitemap
  montar.py           gera docs/data.json
prefeitura/           coleta da Prefeitura (PNCP, SICONFI, empenhos, pessoal) e redação de dados pessoais
testes/               testes sem internet e teste de XSS no navegador
dados/
  vereadores.json     lista oficial, partidos e links
  gabinetes.json      qual assessor trabalha com qual vereador (fonte: perfis oficiais)
  correcoes.json      registro público de correções
  fontes.json         manifesto das exportações manuais
  brutos/             dados intermediários
entrada/              caixa de entrada das exportações manuais (só no computador; nunca vai para o Git)
seguranca/            scripts e checklist da limpeza do histórico
.github/workflows/    guarda (checagens em todo push), vigia, Prefeitura (PNCP e SICONFI) e atualização de reserva
```

## Atualização

- **Todo dia (automática):** uma tarefa agendada no computador do responsável (`ATUALIZAR_DIARIO.bat`) coleta sessões, votações, atas e proposições novas, importa o que estiver na caixa de entrada, roda os testes e a sanidade e só então envia ao GitHub. A coleta da Câmara roda num computador e não no GitHub porque o site da Câmara bloqueia os servidores do GitHub Actions.
- **Prefeitura (automática, no GitHub):** o workflow `prefeitura.yml` coleta PNCP e SICONFI todo dia.
- **Exportações manuais:** o Portal da Transparência pede a verificação "Confirme que é humano", então folha, diárias, empenhos e pessoal são exportados à mão em CSV e salvos na pasta `entrada/` do computador (`entrada/camara/novo/`, `entrada/empenhos/novo/`, `entrada/pessoal/AAAA-MM/`). Quando o site da Câmara bloqueia o coletor, os PDFs de votação e as atas que faltam também são baixados à mão (lista em `PENDENTES_CAMARA.html`). A pasta Downloads nunca é lida: o arquivo precisa ser movido para a caixa de entrada. Depois de importado, ele vai para `processados/`, e só os totais são publicados.
- **Vigia:** o workflow `vigia.yml` confere todo dia se os dados foram atualizados. Se passar de 2 dias sem atualização, ele falha e o GitHub avisa por e-mail.
- **Páginas para o Google:** a cada atualização, `coletor/paginas.py` gera uma página estática por vereador (`/vereador/<nome>/`), o `sitemap.xml` e as marcações para buscadores.

Para rodar no computador:

```bash
pip install --require-hashes -r requirements.txt   # versões travadas, com hash
cp .env.example .env          # cole o token da API em RADAR_TOKEN
python -m coletor.coletar atualizar
python -m testes.test_coletor # testes sem internet
python -m coletor.sanidade    # checagem antes de publicar
python -m testes.xss_navegador  # teste de XSS (precisa do Chrome ou do Edge)
```

Para mudar uma dependência, edite `requirements.in` e gere o lock de novo com `pip-compile --allow-unsafe --generate-hashes --no-emit-index-url --strip-extras requirements.in`.

## Segurança, privacidade e confiabilidade dos dados

O que está implementado hoje (detalhes em [SECURITY.md](SECURITY.md)):

- **Privacidade por padrão.** Os textos livres que vão para o site (como o histórico dos empenhos) passam por uma redação automática que remove CPF, CNH, RG, telefone, placa e nomes de credores pessoa física. CNPJ e dados de empresas continuam, porque são públicos. Essa redação tem testes próprios, e uma trava antes de publicar procura CPF, CNH, telefone, placa e nomes de credores pessoa física em `docs/`: se achar qualquer um, nada é publicado. As planilhas originais, que têm nomes, ficam só no computador (pasta `entrada/`, fora do Git).
- **Histórico limpo.** Versões antigas que tinham dados pessoais foram removidas do histórico do Git, e a remoção das cópias em cache foi pedida ao GitHub.
- **Rastreabilidade.** Cada bloco do site mostra a fonte oficial, a data da coleta, quando registrada, e até quando vão os dados. Cada planilha exportada à mão fica registrada em `dados/fontes.json` (portal, data e SHA-256 do arquivo, nunca o conteúdo), o que permite conferir se o arquivo usado é o mesmo do portal. Valores calculados pelo site aparecem com o selo "estimado", e categorias atribuídas por regra, com o selo "classificação automática".
- **Publicação protegida.** Antes de cada publicação rodam os testes e uma checagem de sanidade (formato dos dados, 13 vereadores, variações fora do normal, zero dado pessoal). O workflow `guarda.yml` repete tudo isso no GitHub em todo push e confere que os commits automáticos só mexem em `docs/` e `dados/`. Um ruleset impede apagar a `main` ou reescrever o histórico dela. O computador que publica usa um token que só escreve neste repositório, expira e não pode alterar workflows.
- **Dependências travadas.** `requirements.txt` fixa cada versão com hash (`pip install --require-hashes`), e o Dependabot propõe as atualizações.
- **GitHub Actions** fixadas por SHA do commit, com permissão mínima por job (nenhuma por padrão).
- **Site.** Content Security Policy estrita nas páginas com dados (início, Prefeitura e vereadores) e um teste de XSS que abre o site num Chrome sem janela com dados maliciosos, com e sem a CSP, em todo push.

Limites conhecidos: o `guarda` avisa depois do push, não antes; e a redação automática procura padrões, então um dado pessoal escrito de forma incomum pode passar. Se encontrar um, escreva para o contato abaixo.

## Correções

Pedidos de correção são respondidos em até 2 dias úteis. Cada correção entra em `dados/correcoes.json` com data e aparece na página "Quem faz" do site.

## Responsável

Guilherme Patrick Chimilouski Glatz · contato@quempagaindaial.com.br

Código sob licença MIT. Os dados são públicos e podem ser reutilizados citando a fonte original.

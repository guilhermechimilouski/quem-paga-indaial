# Arquivos baixados à mão (no computador, nunca no GitHub)

O Portal da Transparência e o site da Câmara bloqueiam robôs, então alguns arquivos são baixados à mão.
**Nenhum desses arquivos vai para o GitHub.** Eles têm nomes (e às vezes documentos) de pessoas. Ficam na pasta
`entrada\` do projeto, que está no `.gitignore`. Só o resultado agregado é publicado.

**A pasta Downloads não é lida.** Depois de baixar, mova o arquivo para a caixa de entrada certa:

| O quê | Caixa de entrada (dentro da pasta do projeto) | Nome do arquivo |
|---|---|---|
| Folha da Câmara (1 mês) | `entrada\camara\novo\` | `AAAA-MM.csv` (ex.: `2026-11.csv`) |
| Diárias da Câmara (ano inteiro) | `entrada\camara\novo\` | `AAAA.csv` (ex.: `2026.csv`) |
| PDF de votação da Câmara | `entrada\camara\novo\` | o nome que vier |
| Ata da Câmara (Ctrl+S, "Página da Web, somente HTML") | `entrada\camara\novo\` | o nome que vier |
| Empenhos da Prefeitura (Atende.net, "Empenho Emitido") | `entrada\empenhos\novo\` | o nome que vier (`Relatorio….csv`) |

Caminho completo, com a pasta do projeto no lugar de sempre:
`%USERPROFILE%\Documents\quem-paga-indaial\entrada\camara\novo\` e
`%USERPROFILE%\Documents\quem-paga-indaial\entrada\empenhos\novo\`
(cole no endereço do Explorador de Arquivos). O `ATUALIZAR_DIARIO.bat` cria as pastas se não existirem.

Na próxima execução do `ATUALIZAR_DIARIO.bat` (todo dia às 8h, ou rodando à mão), cada arquivo é importado e
**movido** para a pasta `processados\` ao lado de cada `novo\`. Se um arquivo continuar em `novo\`, ele não foi
importado: o motivo está em `atualizacao_log.txt` (Câmara) ou `prefeitura_log.txt` (empenhos).

## Folha de pagamento da Câmara
1. Portal da Transparência da Câmara → Pessoal → Folha de pagamento → escolha o mês.
2. Exporte em CSV (ou copie a tabela para o Excel e salve como CSV).
3. Precisa ter as colunas **Nome**, **Cargo**, **Proventos** e, se houver, **13º**.
4. Salve como `AAAA-MM.csv` em `entrada\camara\novo\`.

## Diárias da Câmara
1. Portal → Diárias → filtre o ano.
2. Precisa ter as colunas **Nome** e **Valor**.
3. Salve como `AAAA.csv` (o ano inteiro) em `entrada\camara\novo\`. Importar de novo o mesmo ano substitui o anterior.

## Votações e atas da Câmara
O arquivo `PENDENTES_CAMARA.html`, gerado a cada rodada, lista o que falta e os links. O navegador baixa para
Downloads; mova o arquivo para `entrada\camara\novo\`. Votação de uma sessão que ainda não apareceu no banco fica
em `novo\` e é tentada de novo na rodada seguinte.

## Empenhos da Prefeitura
1. Exporte do Atende.net o relatório **Empenho Emitido** em CSV, como sempre.
2. Mova para `entrada\empenhos\novo\`.
3. Só o ano corrente é atualizado automaticamente. Para refazer um ano antigo de propósito:
   `python -m prefeitura.empenhos entrada\empenhos\processados\<arquivo>.csv --permitir-ano-antigo`
4. No site só aparecem os dados já redigidos (sem CPF, telefone, placa e afins).

## Manifesto das fontes (dados/fontes.json)
Cada arquivo importado fica registrado em `dados/fontes.json`, que é publicado: tipo, mês ou ano de referência, portal
e URL de onde veio, quando o arquivo foi salvo e quando foi importado, tamanho e **SHA-256**. Quem exportar o mesmo
relatório do portal pode calcular o SHA-256 (`Get-FileHash arquivo.csv` no PowerShell) e conferir se é o mesmo
arquivo. O conteúdo dos CSVs **nunca** vai para o manifesto. O nome do arquivo só aparece se tiver apenas palavras
previsíveis (relatório, votação, datas...): salve com nomes assim, nunca com o nome de uma pessoa.
Para registrar o que já está em `processados\` (uma vez): `python -m coletor.manifesto --processados`.

## Antes de publicar
O `ATUALIZAR_DIARIO.bat` roda os testes e a checagem `python -m coletor.sanidade` antes de qualquer commit.
Se algum falhar, nada é enviado e o `atualizacao_log.txt` mostra **PUBLICACAO BLOQUEADA** e o motivo.
Se a variação for real e você conferiu (ex.: reajuste), rode à mão `python -m coletor.sanidade --aceitar-variacao`
para ver o detalhe e depois publique manualmente.

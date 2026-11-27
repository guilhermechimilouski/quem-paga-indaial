# Planilhas manuais (uma vez por mês)

O Portal da Transparência da Câmara bloqueia robôs, então folha e diárias entram por aqui.

## Folha de pagamento
1. Portal da Transparência da Câmara → Pessoal → Folha de pagamento → escolha o mês.
2. Exporte em CSV (ou copie a tabela para o Excel e salve como CSV).
3. Precisa ter as colunas **Nome**, **Cargo**, **Proventos** e, se houver, **13º**.
4. Salve como `folha/AAAA-MM.csv` (ex.: `folha/2026-11.csv`) e envie pelo GitHub (Add file → Upload files).

## Diárias
1. Portal → Diárias → filtre o ano.
2. Precisa ter as colunas **Nome** e **Valor**.
3. Salve como `diarias/AAAA.csv` (o ano inteiro, substituindo o arquivo anterior).

Ao enviar, o site se atualiza sozinho em poucos minutos.

## Empenhos da Prefeitura (no computador, não no GitHub)
1. Exporte do Atende.net o mesmo relatório de sempre, **Empenho Emitido**, em CSV (o arquivo vem como `Relatorio….csv`).
2. Salve ou mova o arquivo para a pasta do projeto: `entrada\empenhos\novo\`
   (ex.: `C:\Users\<você>\Documents\quem-paga-indaial\entrada\empenhos\novo\Relatorio.csv`).
   **A pasta Downloads não é mais lida.**
3. Na próxima execução do `ATUALIZAR_DIARIO.bat` (todo dia às 8h, ou rodando à mão), o arquivo é importado e
   **movido** para `entrada\empenhos\processados\`. Se ele continuar em `novo\`, a importação foi parada:
   veja o motivo em `prefeitura_log.txt` (exportação incompleta, ano antigo ou dado pessoal que a redação não tirou).
4. A pasta `entrada\` nunca vai para o GitHub (está no `.gitignore`): o CSV tem nomes e documentos de pessoas.
   No site só aparecem os dados já redigidos.
5. Só o ano corrente é atualizado automaticamente. Para refazer um ano antigo de propósito:
   `python -m prefeitura.empenhos entrada\empenhos\processados\<arquivo>.csv --permitir-ano-antigo`

## Antes de publicar
O `ATUALIZAR_DIARIO.bat` roda os testes e a checagem `python -m coletor.sanidade` antes de qualquer commit.
Se algum falhar, nada é enviado e o `atualizacao_log.txt` mostra **PUBLICACAO BLOQUEADA** e o motivo.
Se a variação for real e você conferiu (ex.: reajuste), rode à mão `python -m coletor.sanidade --aceitar-variacao`
para ver o detalhe e depois publique manualmente.

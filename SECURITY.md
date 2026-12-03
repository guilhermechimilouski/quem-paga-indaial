# Segurança e dados pessoais

## Como reportar

Use um destes dois canais privados:

- e-mail para **contato@quempagaindaial.com.br**, com o assunto "Segurança" ou "Dado pessoal";
- no GitHub, aba **Security** → **Report a vulnerability** (relato privado, só o responsável vê):
  https://github.com/guilhermechimilouski/quem-paga-indaial/security/advisories/new

Em qualquer um:

- Diga onde está o problema (endereço da página, arquivo ou commit) e como reproduzir.
- **Não copie o dado pessoal no relato** (CPF, telefone etc.): basta dizer onde ele aparece.
- Não abra issue pública para falha de segurança ou dado pessoal exposto.

## Prazos

- **Resposta:** em até 2 dias úteis, confirmando o recebimento.
- **Dado pessoal exposto no site:** sai do ar assim que confirmado, normalmente no mesmo dia da resposta. Se o dado
  estiver em commits antigos, o histórico é limpo e a remoção das cópias em cache é pedida ao GitHub.
- **Falha de segurança:** a correção depende da gravidade; quem reportou recebe notícias até ela ser publicada.

Este é um projeto independente mantido por uma pessoa: não há programa de recompensa. Quem reportar pode ser citado
no registro de correções, se quiser.

## Escopo

Dentro:
- o site https://quempagaindaial.com.br (páginas, `data.json` e demais arquivos em `docs/`);
- este repositório: código do coletor (`coletor/`, `prefeitura/`), scripts e workflows do GitHub Actions;
- qualquer dado pessoal publicado pelo site ou presente no histórico do Git (CPF, CNH, RG, telefone, placa, e-mail
  pessoal, nome de pessoa física fora do contexto público dos cargos e da folha);
- XSS, injeção de conteúdo, links maliciosos e falhas na Content Security Policy.

Fora:
- os sistemas de origem (site e API da Câmara, Portal da Transparência, PNCP, SICONFI): reporte ao órgão responsável;
- a infraestrutura do GitHub e do GitHub Pages: reporte ao GitHub;
- dados que os órgãos publicam oficialmente sobre agentes públicos (nome, cargo e remuneração de vereadores e
  servidores): são públicos por lei. Erro nesses números é pedido de **correção**, não de segurança (ver README);
- testes que derrubem o site, gerem tráfego excessivo ou usem engenharia social contra o responsável;
- relatórios automáticos sem prova de impacto (cabeçalhos ausentes, versões de bibliotecas sem falha explorável).

## O que já existe

As proteções implementadas estão resumidas no [README](README.md#segurança-privacidade-e-confiabilidade-dos-dados).

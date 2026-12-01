@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===== %date% %time% ===== >> atualizacao_log.txt
git pull --rebase --autostash >> atualizacao_log.txt 2>&1
rem Caixas de entrada (a pasta entrada\ nunca vai para o GitHub; a pasta Downloads NAO e lida):
rem   %~dp0entrada\camara\novo\    folha (AAAA-MM.csv), diarias (AAAA.csv), PDFs de votacao e atas da Camara
rem   %~dp0entrada\empenhos\novo\  exportacao Empenho Emitido do Atende.net
rem Depois de importados, os arquivos vao para a pasta processados\ ao lado de cada novo\.
if not exist "entrada\camara\novo" mkdir "entrada\camara\novo"
if not exist "entrada\empenhos\novo" mkdir "entrada\empenhos\novo"
python -m coletor.coletar atualizar >> atualizacao_log.txt 2>&1
echo Coleta terminou com codigo %errorlevel% >> atualizacao_log.txt
echo ----- Prefeitura (PNCP e SICONFI rodam no GitHub, workflow prefeitura.yml) ----- >> atualizacao_log.txt
python -m prefeitura.pessoal_vinculos >> prefeitura_log.txt 2>&1
python -m prefeitura.empenhos >> prefeitura_log.txt 2>&1
echo Empenhos terminou com codigo %errorlevel% >> atualizacao_log.txt
rem ---- Antes de publicar: testes e checagem de sanidade. Se qualquer um falhar, NADA e commitado. ----
python -m testes.test_coletor >> atualizacao_log.txt 2>&1
if errorlevel 1 goto bloqueado_testes
python -m coletor.sanidade >> atualizacao_log.txt 2>&1
if errorlevel 1 goto bloqueado_sanidade
rem So dados: nunca codigo, .github, .bat, .vbs, README ou requirements.
git add docs dados >> atualizacao_log.txt 2>&1
rem Autor dos commits automaticos: o nome identifica o bot (o workflow guarda usa o nome); o e-mail e o noreply do dono.
git diff --cached --quiet && (echo Nada novo para enviar. >> atualizacao_log.txt) || (git -c user.name="Quem paga, Indaial? (atualização automática)" -c user.email="356694867+guilhermechimilouski@users.noreply.github.com" commit -m "Atualização automática dos dados (%date%)" >> atualizacao_log.txt 2>&1 && git push >> atualizacao_log.txt 2>&1)
goto fim
:bloqueado_testes
echo PUBLICACAO BLOQUEADA: os testes falharam. Nada foi commitado nem enviado. Veja as linhas acima. >> atualizacao_log.txt
goto fim
:bloqueado_sanidade
echo PUBLICACAO BLOQUEADA: a checagem de sanidade falhou. Nada foi commitado nem enviado. Veja as linhas acima. >> atualizacao_log.txt
:fim
echo Fim: %time% >> atualizacao_log.txt

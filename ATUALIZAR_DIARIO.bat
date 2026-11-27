@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===== %date% %time% ===== >> atualizacao_log.txt
git pull --rebase --autostash >> atualizacao_log.txt 2>&1
python -m coletor.coletar atualizar >> atualizacao_log.txt 2>&1
echo Coleta terminou com codigo %errorlevel% >> atualizacao_log.txt
echo ----- Prefeitura (PNCP e SICONFI rodam no GitHub, workflow prefeitura.yml) ----- >> atualizacao_log.txt
python -m prefeitura.pessoal_vinculos >> prefeitura_log.txt 2>&1
rem Empenhos: le SO a pasta entrada\empenhos\novo\ (salve ali a exportacao do Atende.net)
python -m prefeitura.empenhos >> prefeitura_log.txt 2>&1
echo Empenhos terminou com codigo %errorlevel% >> atualizacao_log.txt
rem ---- Antes de publicar: testes e checagem de sanidade. Se qualquer um falhar, NADA e commitado. ----
python -m testes.test_coletor >> atualizacao_log.txt 2>&1
if errorlevel 1 goto bloqueado_testes
python -m coletor.sanidade >> atualizacao_log.txt 2>&1
if errorlevel 1 goto bloqueado_sanidade
rem So dados: nunca codigo, .github, .bat, .vbs, README ou requirements.
git add docs dados >> atualizacao_log.txt 2>&1
git diff --cached --quiet && (echo Nada novo para enviar. >> atualizacao_log.txt) || (git commit -m "Atualização automática dos dados (%date%)" >> atualizacao_log.txt 2>&1 && git push >> atualizacao_log.txt 2>&1)
goto fim
:bloqueado_testes
echo PUBLICACAO BLOQUEADA: os testes falharam. Nada foi commitado nem enviado. Veja as linhas acima. >> atualizacao_log.txt
goto fim
:bloqueado_sanidade
echo PUBLICACAO BLOQUEADA: a checagem de sanidade falhou. Nada foi commitado nem enviado. Veja as linhas acima. >> atualizacao_log.txt
:fim
echo Fim: %time% >> atualizacao_log.txt

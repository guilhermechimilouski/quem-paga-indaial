@echo off
chcp 65001 >nul
title Quem paga, Indaial? - primeira publicacao e agendamento
cd /d "%~dp0"
rem A identidade do bot vai no proprio commit (git -c), sem gravar git config local: um reclone nao perde o nome.
rem O nome identifica o bot para o workflow guarda; o e-mail e o noreply do dono (o mesmo do ATUALIZAR_DIARIO.bat).
git rm --cached -q dados/radar.db
rem So dados: nunca codigo, .github, .bat, .vbs, README ou requirements.
git add docs dados
git -c user.name="Quem paga, Indaial? (atualização automática)" -c user.email="356694867+guilhermechimilouski@users.noreply.github.com" commit -q -m "Coleta completa no computador, páginas dos vereadores para o Google e vigia diário"
echo.
echo Enviando para o GitHub. Se abrir uma janela do GitHub, entre na sua conta e autorize.
echo.
git push
if errorlevel 1 (
  echo.
  echo O envio falhou. Copie a mensagem acima e mande para o Claude.
  pause
  exit /b 1
)
echo.
echo Criando a tarefa diaria das 13h...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$a = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument '/c \"%~dp0ATUALIZAR_DIARIO.bat\"' -WorkingDirectory '%~dp0'; $t = New-ScheduledTaskTrigger -Daily -At 13:00; $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2); Register-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria' -Action $a -Trigger $t -Settings $s -Description 'Coleta os dados da Camara de Indaial e atualiza quempagaindaial.com.br' -Force | Out-Null; Get-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria' | Select-Object TaskName, State"
echo.
echo Pronto. O site foi publicado e a atualizacao diaria das 13h esta agendada. Pode fechar e avisar o Claude.
pause

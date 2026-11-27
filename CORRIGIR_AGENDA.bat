@echo off
chcp 65001 >nul
title Quem paga, Indaial? - ajustar tarefa diaria
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$a = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument ('\"' + (Resolve-Path 'rodar_oculto.vbs').Path + '\"'); $t = New-ScheduledTaskTrigger -Daily -At 08:00; $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 3); Register-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria' -Action $a -Trigger $t -Settings $s -Description 'Coleta os dados da Camara e da Prefeitura de Indaial e atualiza quempagaindaial.com.br' -Force | Out-Null; Start-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria'; Get-ScheduledTask -TaskName 'Quem paga Indaial - atualizacao diaria' | Select-Object TaskName, State"
echo.
echo Pronto. A tarefa agora roda escondida, todo dia as 8h, e ja comecou a rodar agora. Pode fechar esta janela.
pause

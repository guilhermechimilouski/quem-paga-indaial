Set fso = CreateObject("Scripting.FileSystemObject")
pasta = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
CreateObject("WScript.Shell").Run "cmd /c cd /d """ & pasta & """ && python -u -m prefeitura.coletar > prefeitura_log.txt 2>&1", 0, False

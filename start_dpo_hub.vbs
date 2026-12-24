Set fso = CreateObject("Scripting.FileSystemObject")
repoDir = fso.GetParentFolderName(WScript.ScriptFullName)
psScript = fso.BuildPath(repoDir, "start_dpo_hub.ps1")
cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & psScript & """ -Background"
CreateObject("WScript.Shell").Run cmd, 0, False

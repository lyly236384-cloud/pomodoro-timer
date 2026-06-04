' 番茄钟启动器 - 双击即可运行，无命令行黑窗口

Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)

Set objShell = CreateObject("WScript.Shell")
objShell.CurrentDirectory = scriptDir
objShell.Run "pythonw """ & scriptDir & "\pomodoro.py""", 0, False

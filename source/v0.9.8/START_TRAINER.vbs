Option Explicit
Dim fso, shell, base, exe, script, msg
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
base = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = base
exe = base & "\.venv\Scripts\pythonw.exe"
script = base & "\desktop.py"
If Not fso.FileExists(exe) Or Not fso.FileExists(base & "\ui\dist\index.html") Then
  shell.Run "cmd.exe /c " & Chr(34) & Chr(34) & base & "\SETUP.cmd" & Chr(34) & Chr(34), 1, False
Else
  shell.Run Chr(34) & exe & Chr(34) & " " & Chr(34) & script & Chr(34), 0, False
End If

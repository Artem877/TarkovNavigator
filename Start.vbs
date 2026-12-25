Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = base
python = base & "\.venv\Scripts\pythonw.exe"
If fso.FileExists(python) Then
  shell.Run Chr(34) & python & Chr(34) & " launcher.pyw", 0, False
Else
  shell.Run "cmd.exe /c " & Chr(34) & Chr(34) & base & "\START.bat" & Chr(34) & Chr(34), 1, False
End If

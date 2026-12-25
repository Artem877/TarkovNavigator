Option Explicit
Dim shell, fso, base, shortcut, desktop
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)
desktop = shell.SpecialFolders("Desktop")
Set shortcut = shell.CreateShortcut(desktop & "\Tarkov Navigator.lnk")
shortcut.TargetPath = shell.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\wscript.exe"
shortcut.Arguments = Chr(34) & base & "\Start.vbs" & Chr(34)
shortcut.WorkingDirectory = base
shortcut.IconLocation = base & "\assets\navigator.ico,0"
shortcut.Description = "Tarkov Navigator - maps and quests"
shortcut.Save
MsgBox "Tarkov Navigator shortcut created on the desktop.", vbInformation, "Tarkov Navigator"

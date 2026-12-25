#ifndef MyVersion
  #define MyVersion "0.3.3"
#endif
[Setup]
AppId={{B56EA3B7-91C9-4492-8366-494AA16C3721}
AppName=Tarkov Navigator
AppVersion={#MyVersion}
AppPublisher=Tarkov Navigator
AppPublisherURL=https://github.com/Artem877/TarkovNavigator
DefaultDirName={localappdata}\Programs\Tarkov Navigator
DefaultGroupName=Tarkov Navigator
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release-build
OutputBaseFilename=TarkovNavigator-Setup-v{#MyVersion}
SetupIconFile=..\assets\navigator.ico
UninstallDisplayIcon={app}\TarkovNavigator.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes
[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
[InstallDelete]
; Replace old package-owned Qt runtime to avoid leaving unused modules from earlier releases.
Type: filesandordirs; Name: "{app}\_internal\PySide6"
[Files]
Source: "..\dist\TarkovNavigator\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"
Type: files; Name: "{app}\update-manifest.json"
[Icons]
Name: "{group}\Tarkov Navigator"; Filename: "{app}\TarkovNavigator.exe"
Name: "{userdesktop}\Tarkov Navigator"; Filename: "{app}\TarkovNavigator.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\TarkovNavigator.exe"; Description: "{cm:LaunchProgram,Tarkov Navigator}"; Flags: nowait postinstall skipifsilent
; Do not alter app's opt-in autorun on upgrade; remove registry value at uninstall only if it points to this installation.
[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var Cmd: String;
begin
  if CurUninstallStep = usUninstall then
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'TarkovNavigator', Cmd) then
      if Pos(Lowercase(ExpandConstant('{app}\TarkovNavigator.exe')), Lowercase(Cmd)) > 0 then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'TarkovNavigator');
end;

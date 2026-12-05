#define MyAppName "MyHR"
#define MyAppVersion "1.0.1"

[Setup]
AppId={{BA70EE73-FF29-4F07-934A-3C2E4C24A42D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\MyHR
DefaultGroupName=MyHR
PrivilegesRequired=lowest
OutputDir=..\dist\thesis-1.0.1
OutputBaseFilename=MyHR-setup
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
MinVersion=10.0.17763
Compression=lzma2
SolidCompression=yes
SetupIconFile=..\src\ui\assets\myhr.ico
UninstallDisplayIcon={app}\MyHR.exe

[Files]
Source: "..\dist\thesis-1.0.1\MyHR\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "licenses\qt\*"; DestDir: "{app}\licenses\qt"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\MyHR"; Filename: "{app}\MyHR.exe"
Name: "{autodesktop}\MyHR"; Filename: "{app}\MyHR.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Run]
Filename: "{app}\MyHR.exe"; Description: "Launch MyHR"; Flags: nowait postinstall skipifsilent

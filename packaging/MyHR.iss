#define MyAppName "MyHR"
#define MyAppVersion "1.0.0"

[Setup]
AppId={{BA70EE73-FF29-4F07-934A-3C2E4C24A42D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\MyHR
DefaultGroupName=MyHR
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=MyHR-setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=..\src\ui\assets\myhr.ico
UninstallDisplayIcon={app}\MyHR.exe

[Files]
Source: "..\dist\MyHR\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "licenses\qt\*"; DestDir: "{app}\licenses\qt"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\MyHR"; Filename: "{app}\MyHR.exe"

[Run]
Filename: "{app}\MyHR.exe"; Description: "Launch MyHR"; Flags: nowait postinstall skipifsilent

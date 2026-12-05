#define MyAppName "MyHR"
#define MyAppVersion "1.0.2"

[Setup]
AppId={{BA70EE73-FF29-4F07-934A-3C2E4C24A42D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\MyHR
DefaultGroupName=MyHR
PrivilegesRequired=lowest
OutputDir=..\dist\thesis-1.0.2
OutputBaseFilename=MyHR-setup
WizardStyle=modern windows11
WizardSizePercent=125,120
DisableWelcomePage=no
DisableDirPage=no
WizardImageFile=assets\wizard.png
WizardSmallImageFile=assets\wizard-small.png
WizardImageBackColor=none
WizardSmallImageBackColor=none
WizardImageStretch=yes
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
Source: "..\dist\thesis-1.0.2\MyHR\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "licenses\qt\*"; DestDir: "{app}\licenses\qt"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\MyHR"; Filename: "{app}\MyHR.exe"
Name: "{autodesktop}\MyHR"; Filename: "{app}\MyHR.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Run]
Filename: "{app}\MyHR.exe"; Description: "Launch MyHR"; Flags: nowait postinstall skipifsilent

[Messages]
WelcomeLabel1=Welcome to MyHR
WelcomeLabel2=Your people. One place.%n%nSet up your offline HR workspace in a few simple steps.%n%nChoose an installation folder and shortcuts. On first launch, create passwords for your two local accounts.
WizardSelectDir=Choose your installation folder
SelectDirDesc=A home for MyHR on this computer.
SelectDirLabel3=Application files will be installed in this folder:
SelectDirBrowseLabel=Use the recommended folder or browse for another.%nYour employee data is kept separately.
ReadyLabel1=Your workspace is ready to install.
FinishedHeadingLabel=MyHR is ready
FinishedLabel=Open MyHR to get started. Your workspace and employee data stay on this computer.

[Code]
procedure ChooseInstallFolder(Sender: TObject);
var
  Folder: String;
begin
  Folder := WizardForm.DirEdit.Text;
  { Use Windows' Explorer-style folder picker instead of the legacy tree dialog. }
  if BrowseForFolder('Choose where to install MyHR', Folder, False) then
  begin
    if CompareText(ExtractFileName(RemoveBackslashUnlessRoot(Folder)), 'MyHR') <> 0 then
      Folder := AddBackslash(Folder) + 'MyHR';
    WizardForm.DirEdit.Text := Folder;
  end;
end;

procedure InitializeWizard();
begin
  WizardForm.DirBrowseButton.OnClick := @ChooseInstallFolder;
end;

; KeyMaster - Touch Typing Tutor
; Per-user Inno Setup installer. No administrator rights are requested.
;
; Build with:
;   "C:\Program Files\Inno Setup 7\ISCC.exe" installer\KeyMaster.iss
; or from the repository root:
;   powershell -ExecutionPolicy Bypass -File build_installer.ps1

#define MyAppName "KeyMaster"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "DevUsPK"
#define MyAppURL "https://github.com/DevUs-lab/KeyMaster-Windows"
#define MyAppExeName "KeyMaster.exe"
#define MySourceArchive "KeyMaster-1.0.0-source.zip"

[Setup]
AppId={{5BA7205E-1B1F-4A55-B7F7-6F4AF04512FE}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
AppComments=Free and open-source software. Complete corresponding source is installed in the source folder and available at the project repository.
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableWelcomePage=no
AllowNoIcons=yes
LicenseFile=..\COPYING
InfoBeforeFile=before-install.txt
OutputDir=..\dist\installer
OutputBaseFilename=KeyMaster-{#MyAppVersion}-Setup
SetupIconFile=..\keymaster\assets\keymaster.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
VersionInfoVersion={#MyAppVersion}.0
VersionInfoProductVersion={#MyAppVersion}
VersionInfoTextVersion={#MyAppName} {#MyAppVersion}
VersionInfoDescription={#MyAppName} Touch Typing Tutor Setup
VersionInfoCompany={#MyAppPublisher}
VersionInfoCopyright=Copyright (C) 2026 Umair Saeed / DevUsPK

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\KeyMaster\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\CHANGELOG.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\COPYING"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "..\dist\{#MySourceArchive}"; DestDir: "{app}\source"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"; Comment: "{#MyAppName} - Touch Typing Tutor"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"; Comment: "{#MyAppName} - Touch Typing Tutor"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

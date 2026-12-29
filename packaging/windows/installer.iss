[Setup]
AppId=ZedyKeys.TynX841
AppName=ZedyKeys
AppVersion={#Version}
AppPublisher=TynX841
AppPublisherURL=https://github.com/TynX841/ZedyKeys
DefaultDirName={localappdata}\Programs\ZedyKeys
DefaultGroupName=ZedyKeys
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
MinVersion=10.0
UninstallDisplayIcon={app}\ZedyKeys.exe
OutputBaseFilename=ZedyKeys-{#Version}-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\ZedyKeys"; Filename: "{app}\ZedyKeys.exe"
Name: "{userdesktop}\ZedyKeys"; Filename: "{app}\ZedyKeys.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ZedyKeys.exe"; Description: "{cm:LaunchProgram,ZedyKeys}"; Flags: nowait postinstall skipifsilent

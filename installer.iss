[Setup]
AppId={{8F4C2E91-3B7A-4D12-9E5F-1A2B3C4D5E6F}
AppName=Last Light - Endless Defense
AppVersion=1.0.0
AppPublisher=MuddyOC
DefaultDirName={localappdata}\Programs\Last Light
DefaultGroupName=Last Light - Endless Defense
AllowNoIcons=yes
PrivilegesRequired=lowest
OutputDir=installer_output
OutputBaseFilename=LastLight_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\LastLight\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Last Light - Endless Defense"; Filename: "{app}\LastLight.exe"
Name: "{autodesktop}\Last Light - Endless Defense"; Filename: "{app}\LastLight.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LastLight.exe"; Description: "{cm:LaunchProgram,Last Light - Endless Defense}"; Flags: nowait postinstall skipifsilent

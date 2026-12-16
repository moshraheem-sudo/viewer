; =====================================================================
; OmniView Premium Platform - Official Inno Setup 7 Installer Script
; Lead Architect: Eng. Mohamed Shaheed Al-Aajibi
; =====================================================================

#define MyAppName "OmniView Premium Platform"
#define MyAppVersion "4.0.0"
#define MyAppPublisher "Eng. Mohamed Shaheed Al-Aajibi"
#define MyAppURL "https://github.com/MohamedShaheed"
#define MyAppExeName "OmniView.exe"

[Setup]
AppId={{9F5734A2-B78D-4C92-A361-55F4D3C52E9B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\OmniView
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=installer_output
OutputBaseFilename=OmniView_Setup_v4
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
DisableProgramGroupPage=auto
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "registerassoc"; Description: "Associate OmniView with all supported image formats (PNG, JPG, WebP, RAW, etc.)"; GroupDescription: "Windows Integration:"
Name: "setdefaultviewer"; Description: "Register as Windows Default Photo Viewer"; GroupDescription: "Windows Integration:"

[Files]
Source: "dist\OmniViewApp\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "icons.png"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Registry]
; 1. Main ProgID for OmniView
Root: HKCU; Subkey: "Software\Classes\OmniView.ImageFile"; ValueType: string; ValueName: ""; ValueData: "OmniView Image File"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\OmniView.ImageFile"; ValueType: string; ValueName: "AppUserModelID"; ValueData: "OmniView.Platform.4"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\OmniView.ImageFile\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppExeName},0"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\OmniView.ImageFile\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Flags: uninsdeletekey

; 2. Applications key for Open With list
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".png"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".jpg"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".jpeg"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".webp"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".bmp"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".gif"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".tiff"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".tif"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".heic"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".avif"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".ico"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".cr2"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".nef"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".arw"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#MyAppExeName}\SupportedTypes"; ValueType: string; ValueName: ".dng"; ValueData: ""; Flags: uninsdeletekey

; 3. Windows 10 & 11 Default Apps Capabilities
Root: HKCU; Subkey: "Software\OmniView\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "OmniView"; Flags: uninsdeletekey; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "{#MyAppName} – Fast & Modern Windows Photo Viewer"; Flags: uninsdeletekey; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "OmniView"; ValueData: "Software\OmniView\Capabilities"; Flags: uninsdeletevalue; Tasks: setdefaultviewer

; Capabilities FileAssociations
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".png"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".jpg"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".jpeg"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".webp"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".bmp"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".gif"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".tiff"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".tif"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".heic"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".avif"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".ico"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".cr2"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".nef"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".arw"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer
Root: HKCU; Subkey: "Software\OmniView\Capabilities\FileAssociations"; ValueType: string; ValueName: ".dng"; ValueData: "OmniView.ImageFile"; Tasks: setdefaultviewer

; Explorer OpenWithProgids
Root: HKCU; Subkey: "Software\Classes\.png\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.jpg\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.jpeg\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.webp\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.bmp\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.gif\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.tiff\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.tif\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.heic\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.avif\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.ico\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.cr2\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.nef\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.arw\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc
Root: HKCU; Subkey: "Software\Classes\.dng\OpenWithProgids"; ValueType: none; ValueName: "OmniView.ImageFile"; Tasks: registerassoc

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
Filename: "cmd.exe"; Parameters: "/c start ms-settings:defaultapps"; Description: "Open Windows Default Apps to set OmniView as primary Photo Viewer"; Flags: nowait postinstall skipifsilent unchecked; Tasks: setdefaultviewer


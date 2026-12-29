; Specialists for Windows: the installer recipe (Inno Setup 6).
; GitHub builds Specialists-Setup.exe from this on a Windows computer: see .github/workflows/windows.yml.
; Installs for the current user only (no administrator needed) into %USERPROFILE%\Specialists,
; because Specialists keeps its jobs beside the program. Afterwards windows\setup.ps1 installs
; Python and Ollama if they are missing, picks AI models that fit the computer, and makes the shortcuts.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6F1C2B7E-4D7A-4C35-9E21-5A8C0B3D9F14}
AppName=Specialists
AppVersion={#AppVersion}
AppPublisher=dash3569
DefaultDirName={%USERPROFILE}\Specialists
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\Output
OutputBaseFilename=Specialists-Setup
SetupIconFile=specialists.ico
UninstallDisplayIcon={app}\windows\specialists.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\specialists.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\specialists_window.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\settings_tab.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\chat_tab.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\rpg_tab.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\rulebook.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\songwriter.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\storyteller.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\references\osric\book.json"; DestDir: "{app}\references\osric"; Flags: ignoreversion
Source: "..\story_maker.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\specialists_icon.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\specialists\*.md"; DestDir: "{app}\specialists"; Flags: ignoreversion
Source: "..\recipes\*.txt"; DestDir: "{app}\recipes"; Flags: ignoreversion
; The rules grow as you accept lessons: never overwrite them on an update
Source: "..\rules\*.md"; DestDir: "{app}\rules"; Flags: onlyifdoesntexist
Source: "..\tools\harness.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\codecheck.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\soundkit.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\check_game.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\checker.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\teaching.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\godot_kit.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\online_helper.py"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\tools\godot\*.gd"; DestDir: "{app}\tools\godot"; Flags: ignoreversion
Source: "..\examples\tkinter\*"; DestDir: "{app}\examples\tkinter"; Flags: ignoreversion
Source: "..\jobs\trouble_at_millbrook\world.md"; DestDir: "{app}\jobs\trouble_at_millbrook"; Flags: ignoreversion
Source: "setup.ps1"; DestDir: "{app}\windows"; Flags: ignoreversion
Source: "specialists.ico"; DestDir: "{app}\windows"; Flags: ignoreversion

[Dirs]
Name: "{app}\jobs"
Name: "{app}\requests"
Name: "{app}\logs"
Name: "{app}\training"

[Icons]
Name: "{userprograms}\Specialists setup (Python, Ollama, models)"; Filename: "powershell.exe"; \
  Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\windows\setup.ps1"""; \
  WorkingDir: "{app}"; IconFilename: "{app}\windows\specialists.ico"

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\windows\setup.ps1"""; \
  WorkingDir: "{app}"; Description: "Set up Python, Ollama and the AI models now (recommended)"; \
  Flags: postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{userdesktop}\Specialists.lnk"
Type: files; Name: "{userprograms}\Specialists.lnk"
Type: files; Name: "{app}\specialists.cmd"

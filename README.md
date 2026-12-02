# AudioSwitcher

AudioSwitcher is a Windows desktop utility for switching between saved audio
device profiles. Profiles can include playback and microphone devices and can
be activated from the main window, a keyboard shortcut, or the system tray.

## Requirements

- Windows (the application uses Windows audio endpoints and the registry)
- Python 3.12 for running from source

## Run from source

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The app stores user settings in
`%APPDATA%\HeadphoneAudioSwitcher\config.json`; settings are not stored in the
project folder.

## Build

Run this from PowerShell in the project directory:

```powershell
.\build.ps1
```

The script builds `dist\AudioSwitcher.exe` with PyInstaller and increments
`build_number.txt`. To create the Windows installer, first build the executable,
then compile `installer\AudioSwitcher.iss` with Inno Setup 6.

## Project map

See [PROJECT_MAP.md](PROJECT_MAP.md) for the source tree, module responsibilities,
and application startup flow.


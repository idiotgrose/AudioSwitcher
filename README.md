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

## Download

Download the latest finished installer from the
[GitHub Releases](https://github.com/idiotgrose/AudioSwitcher/releases) page
when a release is available. The repository contains the application source
and runtime dependencies; maintainer build and installer files are kept out of
the public source listing.

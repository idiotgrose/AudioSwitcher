# AudioSwitcher

AudioSwitcher is a Windows desktop utility for switching between saved audio
device profiles. Profiles can include playback and microphone devices and can
be activated from the main window, a keyboard shortcut, or the system tray.

- Save multiple audio-device profiles and quickly switch between playback outputs.
- Optionally pair a microphone with each profile, or keep the current microphone.
- Assign hotkeys to individual profiles and a separate hotkey to cycle through devices.
- See the active profile immediately—the In Use indicator is detected at startup.
- Switch devices from the system tray, hide the window to the tray, and optionally start with Windows or minimized.
- Refresh the device list, scroll through profiles, and hover over long device names to see their full names.
- See an on-screen notification after switching and review activity or errors in the built-in console.
- Dark interface with rounded controls.

  THIS SHIT IS VIBE CODED BRO I DO NOT KNOW HOW TO CODE BUT SHIT WORKS SO WE CANT COMPLAIN RIGHT

![The AudioSwitcher desktop utility window, displaying two saved audio device profiles.  Visible text includes AudioSwitcher, Audio Output Switcher, Refresh, Add Device, Cycle Devices Hotkey, Start with Windows, Start minimized to tray. The layout is practical and organized, with a calm technical tone.](screenshots/main-window.png)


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

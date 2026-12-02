# Project map

## Source tree

```text
AudioSwitcher/
|-- app.py                     Main Tkinter application and startup
|-- audio_win.py               Windows audio endpoint discovery and switching
|-- config_store.py            User settings, resources, and Windows autostart
|-- logger.py                  Shared in-memory activity/error logging
|-- tray_ipc.py                System tray icon and single-instance signaling
|-- ui/
|   |-- __init__.py
|   |-- rounded_button.py      Custom rounded Tkinter button
|   |-- theme.py               Shared dark theme colors
|   |-- tooltip.py             Delayed device-name tooltips
|   |-- ui_console.py          Activity/error console and dark title bar
|   `-- ui_osd.py              On-screen switch notification
|-- installer/
|   `-- AudioSwitcher.iss      Inno Setup installer definition
|-- .vscode/
|   `-- launch.json            VS Code launch configuration
|-- AudioSwitcher.spec          PyInstaller build configuration
|-- build.ps1                  Executable build script
|-- build_number.txt            Build number incremented by build.ps1
|-- headphones.ico             Windows application/tray icon
|-- headphones.png             Installer wizard image
|-- requirements.txt           Python runtime and build dependencies
|-- README.md                  Setup and build instructions
`-- .gitignore                 Excludes local environments/build outputs
```

Generated `build/`, `dist/`, and installer executable files are local build
outputs; they are not source modules and should not be committed by default.

## Responsibilities

- **`app.py`** owns the application lifecycle and main UI. It loads saved
  profiles, detects the current default playback device, builds the window,
  registers hotkeys, and coordinates profile changes, tray actions, and
  notifications.
- **`audio_win.py`** uses pycaw and COM to enumerate Windows playback and
  recording endpoints, find the current default playback endpoint, and change
  the default endpoint.
- **`config_store.py`** loads and saves profile settings under the current
  user's AppData directory, resolves bundled resources, and manages the
  per-user startup registry entry.
- **`tray_ipc.py`** runs the tray icon and listens on loopback for the
  single-instance "show window" signal.
- **`logger.py`** keeps a bounded in-memory log and forwards entries to the
  console window when it is open.
- **`ui/`** contains reusable widgets and the dark theme, device-name tooltip,
  activity console, and switch notification.
- **`AudioSwitcher.spec`** and **`build.ps1`** package the app with PyInstaller;
  **`installer/AudioSwitcher.iss`** creates the Inno Setup installer.

## Startup and switching flow

1. `app.py` installs exception hooks and uses a Windows mutex to enforce one
   running instance. A second launch sends a loopback signal to reveal the
   existing window.
2. `AudioSwitcherApp` creates the Tk root, enumerates audio devices, loads
   profiles, detects which profile matches the current Windows default output,
   and then builds the UI.
3. Hotkeys, the main window, and tray menu actions call the profile-switching
   path in `app.py`.
4. `audio_win.py` sets the selected endpoint as the Windows default. On success,
   the UI updates the active-profile state and can show an on-screen
   notification.
5. Profile names, endpoint IDs, microphone selections, and preferences are
   persisted by `config_store.py` outside the repository.

## Repository notes

- The application is Windows-specific; it depends on Windows audio COM APIs
  and `winreg`.
- There is currently no checked-in automated test suite.
- Choose and add a license before publishing if you want to grant others
  permissions to reuse or modify the project.


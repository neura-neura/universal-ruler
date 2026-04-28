<p align="center">
  <img src="assets/img/icon.png" alt="Universal Ruler logo" width="220">
</p>

# Universal Ruler

Universal Ruler is a lightweight Windows desktop overlay for measuring and framing content on screen. It runs from the system tray, can be dragged anywhere, and includes configurable appearance, focus mode, global shortcuts, startup behavior, background images, and configuration import/export.

## Features

- Movable always-on-top ruler overlay.
- Two visual modes: filled ruler bar and border-only box.
- Adjustable opacity, color, width, height, border thickness, and soft shadow.
- Focus mode that dims the screen outside the selected ruler area.
- Optional background image inside the ruler area.
- System tray controls for show/hide, focus mode, settings, and exit.
- Global Windows shortcuts for show/hide and focus mode.
- Optional "Start with system" support through the Windows Startup folder.
- Settings UI available in English, Spanish, and Chinese.
- Export and import of configuration files, including embedded background images.
- Single-file PyInstaller build wrapped in a Windows installer.

## Requirements

### To use the app

- Windows 10 or later.
- No Python installation is required when using the installer from the Releases page.

### To build from source

- Windows 10 or later.
- Python 3.12 recommended.
- Inno Setup 6, required only for building the installer.
- Python dependencies listed in `requirements.txt`.

## Install

1. Open the latest GitHub Release.
2. Download `Universal.Ruler.Setup.v0.1-beta.exe`.
3. Run the installer.
4. Launch Universal Ruler from the Start Menu or the optional desktop shortcut.

The installer creates a normal installed application entry in Windows. It is not the portable PyInstaller executable.

## Basic Usage

1. Launch Universal Ruler.
2. On first run, the settings window opens automatically.
3. Drag the ruler overlay to position it.
4. Use the system tray icon to open settings, toggle focus mode, show or hide the ruler, or exit.
5. Change visual settings from the settings window. Changes are saved automatically.

## Default Shortcuts

- Toggle focus mode: `Ctrl+Alt+F`
- Show or hide ruler: `Ctrl+Alt+R`

Global shortcuts are Windows-only and must include at least one modifier key such as Ctrl, Alt, Shift, or Win.

## Settings

Universal Ruler stores settings with `QSettings` under the application name `UniversalRuler`. The app saves:

- Overlay position and dimensions.
- Opacity, color, shadow, focus mode, and visual mode.
- Border thickness.
- Global shortcuts.
- UI language.
- Startup preference.
- Background image preference.

## Configuration Export and Import

Use the settings window to export or import configuration files.

When exporting, the app writes a zip-based configuration package. If a background image is enabled, the image is embedded in the exported package instead of saving a private absolute file path. On import, the background image is extracted into the app data location for the current user.

## Run From Source

Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run the app:

```powershell
python script.py
```

## Build the PyInstaller Executable

Install dependencies first, then run:

```powershell
pyinstaller --noconfirm script.spec
```

The portable PyInstaller executable is created in `dist/Universal.Ruler.v0.1beta.exe`.

## Build the Windows Installer

Install Inno Setup 6 and make sure `ISCC.exe` is available. Then build the installer:

```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\UniversalRuler.iss
```

If Inno Setup is installed system-wide, the compiler may also be available at:

```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\UniversalRuler.iss
```

The installer output is:

```text
installer/Output/Universal.Ruler.Setup.v0.1-beta.exe
```

## Release Checklist

Before publishing a release:

1. Confirm no virtual environments, build intermediates, or local secrets are tracked.
2. Run a secret scan across tracked files.
3. Build the PyInstaller executable.
4. Build the Inno Setup installer.
5. Upload only the installer to the GitHub Release.

## Repository Contents

- `script.py`: main PyQt6 application.
- `script.spec`: PyInstaller build specification.
- `assets/img/icon.png`: README logo and source image.
- `assets/img/icon.ico`: Windows app and installer icon.
- `installer/UniversalRuler.iss`: Inno Setup installer script.
- `requirements.txt`: Python dependencies for development and packaging.

## Privacy

This repository does not require API keys, tokens, service credentials, or network credentials. Do not commit `.env` files, private keys, certificates, local virtual environments, or generated build directories.

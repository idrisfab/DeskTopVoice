# Desktop Voice

A modern Windows text-to-speech application using Microsoft Edge TTS with full playback controls and global hotkey support.

## Features

- **High-quality voices** - 11 natural-sounding Microsoft Edge neural voices
- **Playback controls** - Play, pause, stop, rewind with speed adjustment (0.5x - 2x)
- **Global hotkey** - Speak clipboard contents from anywhere in Windows (default: Ctrl+Alt+S)
- **System tray** - Minimize to tray, runs in background
- **Persistent settings** - Voice, speed, volume, and hotkey preferences saved automatically
- **Modern UI** - Dark theme with clean, intuitive interface

## Installation

### From Source

1. **Clone or download** this repository

2. **Create virtual environment** (recommended):
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```cmd
   pip install -r requirements.txt
   ```

4. **Generate app icons** (optional, for window/tray icons):
   ```cmd
   python generate_icons.py
   ```

5. **Run the application**:
   ```cmd
   python app.py
   ```

### Build Standalone Executable

To create a standalone `.exe` file:

```cmd
python build.py
```

The executable will be created at `dist/DesktopVoice.exe`

## Usage

### Basic Usage
1. Enter or paste text in the text area
2. Select a voice from the dropdown
3. Choose playback speed
4. Click **Play** to generate and play speech

### Global Hotkey (Clipboard Reading)
1. Copy any text to clipboard (Ctrl+C)
2. Press **Ctrl+Alt+S** (or your custom hotkey) from anywhere
3. The app will speak the clipboard contents

### Customizing the Hotkey
1. Click the hotkey button in the status bar (shows current hotkey)
2. Press your desired key combination
3. Click **Save**

### System Tray
- Closing the window minimizes to system tray
- Right-click tray icon for menu (Show, Speak Clipboard, Quit)
- Double-click tray icon to restore window

## Requirements

- Windows 10/11
- Python 3.10+ (for development)
- Internet connection (for Edge TTS API)

## Dependencies

- `edge-tts` - Microsoft Edge Text-to-Speech
- `customtkinter` - Modern UI framework
- `pygame` - Audio playback
- `keyboard` - Global hotkey support
- `pyperclip` - Clipboard access
- `pystray` - System tray icon
- `Pillow` - Icon generation

## Microsoft Store Publication

To publish on the Microsoft Store:

1. **Build the executable**:
   ```cmd
   python build.py
   ```

2. **Create MSIX package** using:
   - [MSIX Packaging Tool](https://docs.microsoft.com/en-us/windows/msix/packaging-tool/tool-overview)
   - Or [PyMSIX](https://github.com/nicholasbishop/pymsix)

3. **Requirements for Store submission**:
   - Privacy policy URL
   - App icons (provided in `assets/` folder)
   - Screenshots of the application
   - Microsoft Partner Center account

4. **Store listing assets needed**:
   - 150x150 app tile
   - 310x310 large tile
   - 1240x600 hero image
   - Screenshots (1366x768 recommended)

## Project Structure

```
DeskTopVoice/
├── app.py              # Main application
├── audio_player.py     # Pygame audio wrapper
├── icon.py             # Icon generation utilities
├── generate_icons.py   # Quick icon generator
├── settings.py         # Settings persistence
├── tray.py             # System tray functionality
├── winvoice.py         # TTSManager class
├── build.py            # Build script for exe
├── requirements.txt    # Python dependencies
├── assets/             # Generated icons
│   ├── app.ico
│   ├── icon_256.png
│   └── ...
└── dist/               # Built executable
    └── DesktopVoice.exe
```

## Version History

- **1.0.0** - Initial release
  - Text-to-speech with Edge TTS
  - Playback controls
  - Global hotkey support
  - System tray integration
  - Persistent settings

## License

MIT License - Feel free to use and modify.

## Credits

- Microsoft Edge TTS for high-quality neural voices
- CustomTkinter for the modern UI framework

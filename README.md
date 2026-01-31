# Sileti

A premium Windows text-to-speech application with a sleek glassmorphism interface. Powered by Microsoft Edge neural voices.

## Features

- **Premium UI** - Cyberpunk-inspired dark mode with glassmorphism design
- **High-quality voices** - 10 natural-sounding Microsoft Edge neural voices
- **Floating control pill** - Elegant playback controls with speed toggle
- **Global hotkey** - Speak clipboard from anywhere (default: Ctrl+Alt+S)
- **Background playback** - Play audio without stealing window focus
- **System tray** - Minimize to tray, runs in background
- **Skip controls** - Jump forward/back 5 seconds
- **Toast notifications** - Elegant status updates in bottom-right corner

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
   python sileti_app.py
   ```

### Build Standalone Executable

To create a standalone `.exe` file:

```cmd
python build.py
```

The executable will be created at `dist/Sileti.exe`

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
Sileti/
├── sileti_app.py       # Main application (premium UI)
├── audio_player.py     # Pygame audio wrapper
├── icon.py             # Icon generation utilities
├── settings.py         # Settings persistence
├── tray.py             # System tray functionality
├── winvoice.py         # TTSManager class
├── build.py            # Build script for exe
├── requirements.txt    # Python dependencies
├── assets/             # Generated icons
│   ├── app.ico
│   └── icon_*.png
└── dist/               # Built executable
    └── Sileti.exe
```

## Version History

- **2.0.0** - Sileti Release
  - Premium glassmorphism UI redesign
  - Floating control pill interface
  - Background playback mode
  - Toast notifications
  - Skip forward/back 5 seconds
  - Electric purple/cyan accent theme

- **1.0.0** - Desktop Voice
  - Initial text-to-speech with Edge TTS
  - Basic playback controls
  - Global hotkey support

## License

MIT License - Feel free to use and modify.

## Credits

- Microsoft Edge TTS for high-quality neural voices
- CustomTkinter for the modern UI framework

---

**Sileti** - *Voice synthesis, refined.*

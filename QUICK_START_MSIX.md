# Quick Start: Create MSIX Package for Microsoft Store

## The Absolute Simplest Way (3 Steps)

### Step 1: Build Everything in One Command

```cmd
cd c:\OnyxDev\DeskTopVoice
python build_and_package.py
```

**That's it!** This single command will:
- ✅ Build your EXE with PyInstaller
- ✅ Create the MSIX package
- ✅ Make it ready for Microsoft Store

**Output:** `Sileti_2_2_2_0.msix` in your project folder

---

### Step 2: Test It Locally

Double-click `Sileti_2_2_2_0.msix` to install it on your computer.

Test that everything works:
- Launch from Start Menu
- Try the text-to-speech
- Test the hotkey (Ctrl+Alt+S)
- Check system tray icon

---

### Step 3: Upload to Microsoft Store

1. Go to https://partner.microsoft.com/dashboard
2. Create a new app submission
3. Upload your `Sileti_2_2_2_0.msix` file
4. Fill out the store listing
5. Submit for certification

**Done!** 🎉

---

## If You Don't Have Windows SDK

If the script says "Windows SDK not found", you have 2 options:

### Option A: Install Windows SDK (5 minutes)

1. Download: https://developer.microsoft.com/windows/downloads/windows-sdk/
2. Run installer
3. Select only "App Certification Kit" (uncheck everything else)
4. Install
5. Run `python build_and_package.py` again

### Option B: Use MSIX Packaging Tool (GUI, easier)

1. Install from Microsoft Store: https://www.microsoft.com/store/productId/9N5LW3JBCXKF
2. Follow the GUI instructions in `MSIX_PACKAGING_GUIDE.md`

---

## Important: Publisher ID

Before submitting to the Store, you **MUST** update the Publisher ID in the manifest:

1. Go to Partner Center → Your App → Product Identity
2. Copy your Publisher ID (looks like `CN=12345678-1234-1234-1234-123456789012`)
3. Edit `build_and_package.py` line 15:
   ```python
   PUBLISHER_CN = "CN=YOUR-ACTUAL-ID-HERE"
   ```
4. Run `python build_and_package.py` again

---

## Files You Need

All created for you:

- ✅ `build_and_package.py` - One-command build script
- ✅ `create_msix.py` - MSIX-only creation script
- ✅ `MSIX_PACKAGING_GUIDE.md` - Detailed instructions (if you need them)
- ✅ `STORE_SUBMISSION.md` - Store listing content

---

## Troubleshooting

### "PyInstaller not found"
```cmd
pip install pyinstaller
```

### "Assets not found"
Your assets should be in `dist\RELEASE 2\Assets\` or `assets\` folder. The script will find them automatically.

### "Package validation failed"
Make sure you updated the Publisher ID (see "Important: Publisher ID" above).

### Still stuck?
Read the detailed guide: `MSIX_PACKAGING_GUIDE.md`

---

## Version Updates

To create a new version:

1. Edit `build_and_package.py` line 14:
   ```python
   APP_VERSION = "2.2.3.0"  # Change this
   ```
2. Run `python build_and_package.py`
3. New MSIX will be created with the new version number

**Note:** Version must be in format `X.X.X.X` (four numbers)

---

## Summary

**To build and package:**
```cmd
python build_and_package.py
```

**To test:**
- Double-click the `.msix` file

**To submit:**
- Upload to Partner Center

**That's literally it.** Everything else is handled automatically.

For more details, see `MSIX_PACKAGING_GUIDE.md`.

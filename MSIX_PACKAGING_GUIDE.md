# Complete MSIX Packaging Guide for Sileti
## Microsoft Store Submission - Step-by-Step Instructions

This guide provides **foolproof, detailed instructions** for creating an MSIX package and submitting it to the Microsoft Store.

---

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Method 1: Automated Script (Easiest)](#method-1-automated-script-easiest)
3. [Method 2: MSIX Packaging Tool (GUI)](#method-2-msix-packaging-tool-gui)
4. [Method 3: Manual Command Line](#method-3-manual-command-line)
5. [Testing Your MSIX Package](#testing-your-msix-package)
6. [Submitting to Microsoft Store](#submitting-to-microsoft-store)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

1. **Windows 10/11** (version 1809 or later)
2. **Your working Sileti.exe** (already built)
3. **One of the following:**
   - **Windows SDK** (for command-line tools)
     - Download: https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/
     - Only need to install "App Certification Kit" component
   - **MSIX Packaging Tool** (easier, GUI-based)
     - Download: https://www.microsoft.com/store/productId/9N5LW3JBCXKF
     - Free from Microsoft Store

### Required Accounts

1. **Microsoft Partner Center Account** (for Store submission)
   - Sign up: https://partner.microsoft.com/dashboard
   - Cost: $19 one-time registration fee (individual) or $99 (company)
   - Approval takes 1-3 business days

---

## Method 1: Automated Script (Easiest)

This is the **fastest and easiest method** if you have Windows SDK installed.

### Step 1: Build Your EXE (if not already done)

```cmd
cd c:\OnyxDev\DeskTopVoice
python build.py
```

**Expected output:** `dist\Sileti.exe` (approximately 125 MB)

### Step 2: Run the MSIX Creation Script

```cmd
python create_msix.py
```

**What it does:**
- ✅ Checks for Windows SDK tools
- ✅ Creates proper directory structure
- ✅ Copies your EXE and all assets
- ✅ Generates a valid AppxManifest.xml
- ✅ Packages everything into an MSIX file

**Expected output:** `Sileti_2_2_2_0.msix` in your project root

### Step 3: Done!

Your MSIX package is ready. Skip to [Testing Your MSIX Package](#testing-your-msix-package).

---

## Method 2: MSIX Packaging Tool (GUI)

Use this method if you **don't have Windows SDK** or prefer a graphical interface.

### Step 1: Install MSIX Packaging Tool

1. Open Microsoft Store
2. Search for "MSIX Packaging Tool"
3. Click "Get" to install (it's free)
4. Launch the app

### Step 2: Create New Package

1. In MSIX Packaging Tool, click **"Application package"**
2. Select **"Create package on this computer"**
3. Click **"Next"**

### Step 3: Select Package Information

1. **Package name:** `Sileti`
2. **Package display name:** `Sileti`
3. **Publisher name:** `CN=d478cd4b-4ed8-49dd-95d5-abd6e58081ac`
   - ⚠️ **IMPORTANT:** This MUST match your Partner Center publisher ID
   - Find yours at: Partner Center → Account Settings → Organization Profile
4. **Version:** `2.2.2.0` (or your current version)
5. **Install location:** Leave default
6. Click **"Next"**

### Step 4: Prepare Computer

1. The tool will check for running applications
2. Close any unnecessary apps
3. Click **"Next"**

### Step 5: Installation

1. **Installer selection:** Browse to `c:\OnyxDev\DeskTopVoice\dist\Sileti.exe`
2. **Installation arguments:** Leave blank (it's not an installer, just an EXE)
3. Click **"Next"**
4. The tool will monitor the "installation"
5. **Run the application once** to let the tool capture it
6. Close Sileti
7. Click **"Next"**

### Step 6: First Launch Tasks

1. **Do you want to perform first launch tasks?** Select "No"
2. Click **"Next"**

### Step 7: Create Package

1. **Save location:** Choose where to save (e.g., `c:\OnyxDev\DeskTopVoice\`)
2. **Package name:** `Sileti_2.2.2.0.msix`
3. Click **"Create"**
4. Wait for packaging to complete (may take 1-2 minutes)

### Step 8: Add Assets (CRITICAL!)

After package creation, you need to add the proper assets:

1. Click **"Package editor"** in MSIX Packaging Tool
2. Open your newly created `Sileti_2.2.2.0.msix`
3. Navigate to **"Package files"**
4. Add the following folders:
   - **Assets/** (with Store logos)
     - Square44x44Logo.png
     - Square150x150Logo.png
     - Wide310x150Logo.png
     - StoreLogo.png
   - **assets/** (lowercase - with runtime icons)
     - icon_64.png
     - app.ico
     - icon_16.png, icon_32.png, etc.

5. Copy these from: `c:\OnyxDev\DeskTopVoice\dist\RELEASE 2\Assets\`

### Step 9: Edit Manifest

1. Still in Package Editor, click **"Open manifest file"**
2. Replace the entire content with the corrected manifest:

```xml
<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  
  <Identity Name="FabsoftX.Sileti"
            Publisher="CN=d478cd4b-4ed8-49dd-95d5-abd6e58081ac"
            Version="2.2.2.0"
            ProcessorArchitecture="x64" />
  
  <Properties>
    <DisplayName>Sileti</DisplayName>
    <PublisherDisplayName>Fabsoft X</PublisherDisplayName>
    <Logo>Assets\StoreLogo.png</Logo>
    <Description>Transform text to speech instantly with natural neural voices. Sileti is a premium text-to-speech utility featuring a sleek interface, global hotkeys, and background playback.</Description>
  </Properties>
  
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.22621.0" />
  </Dependencies>
  
  <Resources>
    <Resource Language="en-us" />
  </Resources>
  
  <Applications>
    <Application Id="Sileti" Executable="Sileti.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="Sileti"
                          Description="Transform text to speech instantly"
                          BackgroundColor="transparent"
                          Square150x150Logo="Assets\Square150x150Logo.png"
                          Square44x44Logo="Assets\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\Wide310x150Logo.png" ShortName="Sileti">
          <uap:ShowNameOnTiles>
            <uap:ShowOn Tile="square150x150Logo"/>
            <uap:ShowOn Tile="wide310x150Logo"/>
          </uap:ShowNameOnTiles>
        </uap:DefaultTile>
      </uap:VisualElements>
    </Application>
  </Applications>
  
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
  
</Package>
```

3. **Save** the manifest
4. **Save** the package

### Step 10: Done!

Your MSIX package is ready. Continue to [Testing Your MSIX Package](#testing-your-msix-package).

---

## Method 3: Manual Command Line

For advanced users who want full control.

### Step 1: Create Package Directory Structure

```cmd
cd c:\OnyxDev\DeskTopVoice
mkdir msix_package
mkdir msix_package\Assets
mkdir msix_package\assets
```

### Step 2: Copy Files

```cmd
REM Copy the EXE
copy "dist\RELEASE 2\Sileti.exe" "msix_package\Sileti.exe"

REM Copy Store assets (uppercase Assets)
copy "dist\RELEASE 2\Assets\Square44x44Logo.png" "msix_package\Assets\"
copy "dist\RELEASE 2\Assets\Square150x150Logo.png" "msix_package\Assets\"
copy "dist\RELEASE 2\Assets\Wide310x150Logo.png" "msix_package\Assets\"
copy "dist\RELEASE 2\Assets\StoreLogo.png" "msix_package\Assets\"

REM Copy runtime assets (lowercase assets)
copy "dist\RELEASE 2\Assets\icon_64.png" "msix_package\assets\"
copy "dist\RELEASE 2\Assets\app.ico" "msix_package\assets\"
copy "dist\RELEASE 2\Assets\icon_*.png" "msix_package\assets\"
```

### Step 3: Create AppxManifest.xml

Create a file `msix_package\AppxManifest.xml` with the content from Method 2, Step 9.

### Step 4: Package with makeappx

```cmd
"C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\makeappx.exe" pack /d msix_package /p Sileti_2.2.2.0.msix /nv
```

**Note:** Adjust the SDK version path (`10.0.22621.0`) to match your installed version.

### Step 5: Done!

Your MSIX package is ready.

---

## Testing Your MSIX Package

### Local Installation Test

1. **Double-click** your `Sileti_2.2.2.0.msix` file
2. Windows will show an installation dialog
3. Click **"Install"**
4. Wait for installation to complete
5. Launch Sileti from Start Menu
6. **Test all features:**
   - ✅ Text-to-speech works
   - ✅ Voice selection works
   - ✅ Global hotkey (Ctrl+Alt+S) works
   - ✅ System tray icon appears
   - ✅ Window icon displays correctly
   - ✅ Audio playback controls work

### Uninstall After Testing

```cmd
REM Find the package name
powershell Get-AppxPackage | findstr Sileti

REM Uninstall (replace with actual package name)
powershell Remove-AppxPackage -Package "FabsoftX.Sileti_2.2.2.0_x64__92stb5ehtsc6y"
```

### Windows App Certification Kit (Optional but Recommended)

This validates your package meets Microsoft Store requirements.

```cmd
"C:\Program Files (x86)\Windows Kits\10\App Certification Kit\appcert.exe" test /appxpackagepath:"Sileti_2.2.2.0.msix" /reportoutputpath:"certification_report.xml"
```

**Review the report** for any warnings or errors. Fix them before submission.

---

## Submitting to Microsoft Store

### Step 1: Create App in Partner Center

1. Go to https://partner.microsoft.com/dashboard
2. Click **"Apps and games"** → **"New product"** → **"MSIX or PWA app"**
3. **Reserve a name:** `Sileti` (or your preferred name)
4. Click **"Reserve product name"**

### Step 2: Fill Out Product Identity

1. In your app's dashboard, go to **"Product management"** → **"Product identity"**
2. **Copy your Publisher ID** (e.g., `CN=12345678-1234-1234-1234-123456789012`)
3. **CRITICAL:** Update your `AppxManifest.xml` with this Publisher ID
4. **Rebuild your MSIX** with the correct Publisher ID

### Step 3: Upload Package

1. Go to **"Submissions"** → **"Start submission"**
2. Navigate to **"Packages"**
3. Click **"Browse files"** and select your `Sileti_2.2.2.0.msix`
4. Wait for upload and validation
5. Fix any validation errors if they appear

### Step 4: Fill Out Store Listing

#### Properties
- **Category:** Productivity
- **Subcategory:** Office tools
- **Privacy policy URL:** (You need to host one - see template below)

#### Store listings (English)
- **Description:** Use the content from `STORE_SUBMISSION.md`
- **Keywords:** Text to Speech, TTS, Voice Reader, Clipboard Reader, Neural Voice, Accessibility, Audio Reader
- **Screenshots:** Upload 3-5 screenshots (1366x768 recommended)
  - Capture the main window
  - Show different features
  - Show settings/preferences

#### Store logos
- **App tile icon (300x300):** Use `Square150x150Logo.png` (upscaled)
- **Promotional images (optional):** Create marketing images

### Step 5: Age Ratings

1. Complete the age rating questionnaire
2. Sileti should be rated **Everyone** (no mature content)

### Step 6: Notes for Certification

Copy the content from `STORE_SUBMISSION.md` section 1 into the "Notes for certification" field.

**Key points to mention:**
- Requires internet connection for TTS service
- Global hotkey is Ctrl+Alt+S (customizable)
- Minimizes to system tray by default
- No user accounts required

### Step 7: Submit for Certification

1. Review all sections (green checkmarks)
2. Click **"Submit to the Store"**
3. Wait for certification (typically 24-48 hours)

### Step 8: Monitor Certification Status

1. Check your Partner Center dashboard regularly
2. Respond to any certification notes within 7 days
3. Once approved, your app goes live automatically

---

## Troubleshooting

### Error: "Package validation failed"

**Cause:** AppxManifest.xml has errors

**Solution:**
1. Open your MSIX with MSIX Packaging Tool
2. Check the manifest for:
   - Correct Publisher ID (must match Partner Center)
   - Valid version number (format: X.X.X.X)
   - All asset files exist
   - No XML syntax errors

### Error: "Publisher does not match"

**Cause:** Publisher ID in manifest doesn't match Partner Center

**Solution:**
1. Get your Publisher ID from Partner Center → Product Identity
2. Update `AppxManifest.xml` → `<Identity Publisher="CN=..."/>`
3. Rebuild the MSIX package

### Error: "Missing required assets"

**Cause:** Store logo files are missing or incorrectly named

**Solution:**
1. Ensure these files exist in `Assets/` folder:
   - Square44x44Logo.png
   - Square150x150Logo.png
   - Wide310x150Logo.png
   - StoreLogo.png
2. Check file names match exactly (case-sensitive)

### Error: "App crashes on launch"

**Cause:** Runtime assets not found

**Solution:**
1. Ensure `assets/` folder (lowercase) exists in MSIX
2. Copy icon files: `icon_64.png`, `app.ico`, etc.
3. Test locally before resubmitting

### Error: "MinVersion not supported"

**Cause:** Target Windows version too old

**Solution:**
1. Update `AppxManifest.xml`:
   ```xml
   <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.22621.0" />
   ```
2. This targets Windows 10 version 1809 (October 2018 Update) and later

### Windows SDK Not Found

**Solution:**
1. Download Windows SDK: https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/
2. During installation, select **"App Certification Kit"** component
3. OR use MSIX Packaging Tool instead (no SDK required)

### "makeappx.exe not found"

**Solution:**
1. Find your SDK version:
   ```cmd
   dir "C:\Program Files (x86)\Windows Kits\10\bin\"
   ```
2. Update the path in commands to match your version
3. Common paths:
   - `10.0.22621.0` (Windows 11 SDK)
   - `10.0.19041.0` (Windows 10 SDK)

---

## Privacy Policy Template

You **must** host a privacy policy online. Here's a template:

```markdown
# Privacy Policy for Sileti

**Last Updated:** [Current Date]

## Data Collection
Sileti does not collect, store, or share any personal user data, account information, or usage analytics.

## Clipboard Usage
The application accesses your system clipboard only when explicitly triggered by the user via the "Speak Clipboard" hotkey or button. Text data is processed temporarily in memory to generate audio and is not permanently stored or transmitted to third parties, except for the necessary request to Microsoft's Edge TTS API for audio generation.

## Online Services
The application requires an internet connection to use Microsoft's Text-to-Speech services. Text is sent securely to these APIs solely for audio generation.

## Data Storage
No user data is stored on our servers. All settings are saved locally on your device.

## Contact
For questions about this Privacy Policy, contact: [your-email@example.com]
```

**Host this on:**
- Your personal website
- GitHub Pages (free)
- Blogger/WordPress (free)
- Any web hosting service

---

## Quick Reference Commands

### Build EXE
```cmd
python build.py
```

### Create MSIX (Automated)
```cmd
python create_msix.py
```

### Test Install MSIX
```cmd
REM Double-click the .msix file, or:
powershell Add-AppxPackage -Path "Sileti_2.2.2.0.msix"
```

### Uninstall MSIX
```cmd
powershell Get-AppxPackage | findstr Sileti
powershell Remove-AppxPackage -Package "[PackageFullName]"
```

### Run Certification Kit
```cmd
"C:\Program Files (x86)\Windows Kits\10\App Certification Kit\appcert.exe" test /appxpackagepath:"Sileti_2.2.2.0.msix"
```

---

## Summary Checklist

Before submitting to Microsoft Store:

- [ ] EXE is built and tested
- [ ] MSIX package created successfully
- [ ] MSIX installs locally without errors
- [ ] All app features work when installed from MSIX
- [ ] AppxManifest.xml has correct Publisher ID
- [ ] All assets (logos, icons) are included
- [ ] Privacy policy is hosted online
- [ ] Partner Center account is set up
- [ ] App name is reserved in Partner Center
- [ ] Store listing is complete (description, screenshots, etc.)
- [ ] Age rating questionnaire completed
- [ ] Notes for certification are filled out
- [ ] Windows App Certification Kit passed (optional but recommended)

---

## Need Help?

If you encounter issues not covered in this guide:

1. **Check the error message carefully** - it usually tells you what's wrong
2. **Review the Troubleshooting section** above
3. **Test locally first** - don't submit until it works on your machine
4. **Microsoft documentation:** https://docs.microsoft.com/en-us/windows/msix/
5. **Partner Center support:** Available in your dashboard

---

**Good luck with your submission! 🚀**

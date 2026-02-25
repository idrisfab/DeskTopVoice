"""
Complete Build and Package Script for Sileti
This script does EVERYTHING in one command:
1. Builds the EXE with PyInstaller
2. Creates the MSIX package
3. Ready for Microsoft Store submission

Usage: python build_and_package.py
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

APP_VERSION = "2.2.2.0"

REQUIRED_PACKAGES = [
    "customtkinter",
    "edge_tts",
    "pygame",
    "keyboard",
    "pyperclip",
    "pystray",
    "PIL",
]


def ensure_dependencies(base_dir):
    """Ensure runtime dependencies are installed before PyInstaller analysis."""
    missing = []
    for package in REQUIRED_PACKAGES:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)

    if missing:
        print(f"  Installing missing dependencies: {', '.join(missing)}")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], cwd=base_dir, check=True)

def print_header(text):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_step(step_num, total_steps, text):
    print(f"\n[{step_num}/{total_steps}] {text}")

def build_exe(base_dir):
    """Build the EXE using PyInstaller."""
    print_step(1, 3, "Building Sileti.exe with PyInstaller...")

    # Ensure runtime deps are installed so PyInstaller can bundle them
    ensure_dependencies(base_dir)
    
    # Ensure assets exist
    assets_dir = os.path.join(base_dir, 'assets')
    if not os.path.exists(assets_dir):
        print("  ⚠ Assets folder not found, creating it...")
        os.makedirs(assets_dir)
    
    # Check for icon
    icon_path = os.path.join(assets_dir, 'app.ico')
    if not os.path.exists(icon_path):
        print(f"  ⚠ Warning: app.ico not found at {icon_path}")
        print("  Building without icon...")
        icon_arg = ""
    else:
        icon_arg = f"--icon={icon_path}"
    
    # Clean old build
    build_dir = os.path.join(base_dir, 'build')
    dist_dir = os.path.join(base_dir, 'dist')
    
    if os.path.exists(build_dir):
        print("  Cleaning old build directory...")
        shutil.rmtree(build_dir)
    
    # Keep dist but remove old Sileti.exe
    old_exe = os.path.join(dist_dir, 'Sileti.exe')
    if os.path.exists(old_exe):
        print("  Removing old Sileti.exe...")
        os.remove(old_exe)
    
    # Build command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=Sileti",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--add-data=assets;assets",
        "--collect-all=customtkinter",
        "--hidden-import=customtkinter",
        "--hidden-import=darkdetect",
        "--hidden-import=pystray._win32",
        "--hidden-import=PIL._tkinter_finder",
    ]
    
    if icon_arg:
        cmd.append(icon_arg)
    
    cmd.append("sileti_app.py")
    
    print(f"  Running PyInstaller...")
    result = subprocess.run(cmd, cwd=base_dir, capture_output=True, text=True)
    
    if result.returncode != 0:
        print("  ✗ Build failed!")
        print(result.stderr)
        return False
    
    exe_path = os.path.join(dist_dir, 'Sileti.exe')
    if os.path.exists(exe_path):
        size_mb = os.path.getsize(exe_path) / (1024 * 1024)
        print(f"  ✓ Sileti.exe built successfully ({size_mb:.1f} MB)")
        return True
    else:
        print("  ✗ EXE file was not created")
        return False

def create_msix_package(base_dir):
    """Create MSIX package."""
    print_step(2, 3, "Creating MSIX package...")
    
    # Check for Windows SDK
    sdk_paths = [
        r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\makeappx.exe",
        r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\makeappx.exe",
        r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.22000.0\x64\makeappx.exe",
        r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.19041.0\x64\makeappx.exe",
    ]
    
    makeappx = None
    for path in sdk_paths:
        if os.path.exists(path):
            makeappx = path
            break
    
    if not makeappx:
        result = subprocess.run(["where", "makeappx"], capture_output=True, text=True)
        if result.returncode == 0:
            makeappx = result.stdout.strip().split('\n')[0]
    
    if not makeappx:
        print("  ⚠ Windows SDK not found!")
        print("\n  MSIX package cannot be created automatically.")
        print("  Please use one of these options:")
        print("  1. Install Windows SDK: https://developer.microsoft.com/windows/downloads/windows-sdk/")
        print("  2. Use MSIX Packaging Tool (GUI): https://www.microsoft.com/store/productId/9N5LW3JBCXKF")
        print("\n  See MSIX_PACKAGING_GUIDE.md for detailed instructions.")
        return False
    
    print(f"  ✓ Found makeappx: {makeappx}")
    
    # Prepare package directory
    package_dir = os.path.join(base_dir, "msix_package")
    if os.path.exists(package_dir):
        shutil.rmtree(package_dir)
    
    os.makedirs(package_dir, exist_ok=True)
    os.makedirs(os.path.join(package_dir, "Assets"), exist_ok=True)
    os.makedirs(os.path.join(package_dir, "assets"), exist_ok=True)
    
    # Copy EXE
    exe_src = os.path.join(base_dir, "dist", "Sileti.exe")
    exe_dst = os.path.join(package_dir, "Sileti.exe")
    shutil.copy2(exe_src, exe_dst)
    print(f"  ✓ Copied Sileti.exe")
    
    # Copy assets
    assets_src = os.path.join(base_dir, "assets")
    if not os.path.exists(assets_src):
        assets_src = os.path.join(base_dir, "dist", "RELEASE 2", "Assets")
    
    # Store logos (Assets/)
    store_logos = ["Square44x44Logo.png", "Square150x150Logo.png", "Wide310x150Logo.png", "StoreLogo.png"]
    for logo in store_logos:
        src = os.path.join(assets_src, logo)
        if os.path.exists(src):
            dst = os.path.join(package_dir, "Assets", logo)
            shutil.copy2(src, dst)
    
    # Runtime assets (assets/)
    runtime_assets = ["icon_64.png", "app.ico", "icon_16.png", "icon_32.png", "icon_48.png", "icon_128.png", "icon_256.png"]
    for asset in runtime_assets:
        src = os.path.join(assets_src, asset)
        if os.path.exists(src):
            dst = os.path.join(package_dir, "assets", asset)
            shutil.copy2(src, dst)
    
    print(f"  ✓ Copied assets")
    
    # Create manifest
    manifest_content = f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  
  <Identity Name="FabsoftX.Sileti"
            Publisher="CN=201E40AB-CF5A-4123-8009-8648BC3A3484"
            Version="{APP_VERSION}"
            ProcessorArchitecture="x64" />
  
  <Properties>
    <DisplayName>Sileti</DisplayName>
    <PublisherDisplayName>Fabsoft X</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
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
                          Square150x150Logo="Assets\\Square150x150Logo.png"
                          Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" ShortName="Sileti">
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
'''
    
    manifest_path = os.path.join(package_dir, "AppxManifest.xml")
    with open(manifest_path, 'w', encoding='utf-8') as f:
        f.write(manifest_content)
    print(f"  ✓ Created AppxManifest.xml")
    
    # Package with makeappx
    output_msix = os.path.join(base_dir, f"Sileti_{APP_VERSION.replace('.', '_')}.msix")
    if os.path.exists(output_msix):
        os.remove(output_msix)
    
    cmd = [makeappx, "pack", "/d", package_dir, "/p", output_msix, "/nv"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"  ✗ Failed to create MSIX")
        print(result.stderr)
        return False
    
    if os.path.exists(output_msix):
        size_mb = os.path.getsize(output_msix) / (1024 * 1024)
        print(f"  ✓ MSIX created successfully ({size_mb:.1f} MB)")
        print(f"    Location: {output_msix}")
        return True
    
    return False

def main():
    print_header("Sileti - Complete Build & Package Script")
    print("\nThis will build the EXE and create an MSIX package in one go.")
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Step 1: Build EXE
    if not build_exe(base_dir):
        print("\n✗ Build failed. Please fix the errors and try again.")
        return 1
    
    # Step 2: Create MSIX
    msix_created = create_msix_package(base_dir)
    
    # Step 3: Summary
    print_step(3, 3, "Summary")
    
    exe_path = os.path.join(base_dir, "dist", "Sileti.exe")
    print(f"\n  ✓ EXE: {exe_path}")
    
    if msix_created:
        msix_path = os.path.join(base_dir, f"Sileti_{APP_VERSION.replace('.', '_')}.msix")
        print(f"  ✓ MSIX: {msix_path}")
        
        print_header("SUCCESS! 🎉")
        print("\n  Your application is ready for Microsoft Store submission!")
        print("\n  Next steps:")
        print("  1. Test the MSIX by double-clicking it")
        print("  2. Upload to Microsoft Partner Center")
        print("  3. Submit for certification")
        print("\n  For detailed submission instructions:")
        print("  → See MSIX_PACKAGING_GUIDE.md")
    else:
        print(f"  ⚠ MSIX: Not created (Windows SDK required)")
        
        print_header("EXE BUILD COMPLETE")
        print("\n  Your EXE is ready, but MSIX creation requires Windows SDK.")
        print("\n  To create MSIX package:")
        print("  → Option 1: Install Windows SDK and run this script again")
        print("  → Option 2: Run 'python create_msix.py'")
        print("  → Option 3: Use MSIX Packaging Tool (GUI)")
        print("\n  For detailed instructions:")
        print("  → See MSIX_PACKAGING_GUIDE.md")
    
    print("\n" + "=" * 70 + "\n")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

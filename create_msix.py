"""
Automated MSIX Package Creator for Sileti
This script creates a Microsoft Store-ready MSIX package from your EXE.

Usage: python create_msix.py
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

# Configuration
APP_NAME = "Sileti"
APP_VERSION = "2.2.2.0"
PUBLISHER_CN = "CN=201E40AB-CF5A-4123-8009-8648BC3A3484"
PUBLISHER_DISPLAY_NAME = "Fabsoft X"

def print_header(text):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_step(step_num, total_steps, text):
    """Print a formatted step."""
    print(f"\n[{step_num}/{total_steps}] {text}")

def check_prerequisites():
    """Check if required tools are available."""
    print_step(1, 6, "Checking prerequisites...")
    
    # Check for Windows SDK (makeappx.exe)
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
        # Try to find it in PATH
        result = subprocess.run(["where", "makeappx"], capture_output=True, text=True)
        if result.returncode == 0:
            makeappx = result.stdout.strip().split('\n')[0]
    
    if not makeappx:
        print("  ✗ ERROR: Windows SDK not found!")
        print("\n  You need to install Windows SDK to create MSIX packages.")
        print("  Download from: https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/")
        print("\n  OR use the MSIX Packaging Tool (easier option):")
        print("  https://www.microsoft.com/store/productId/9N5LW3JBCXKF")
        return None
    
    print(f"  ✓ Found makeappx.exe: {makeappx}")
    return makeappx

def prepare_package_directory(base_dir):
    """Prepare the package directory structure."""
    print_step(2, 6, "Preparing package directory...")
    
    package_dir = os.path.join(base_dir, "msix_package")
    
    # Clean and create package directory
    if os.path.exists(package_dir):
        print(f"  Removing old package directory...")
        shutil.rmtree(package_dir)
    
    os.makedirs(package_dir)
    print(f"  ✓ Created: {package_dir}")
    
    # Create Assets subdirectory
    assets_dir = os.path.join(package_dir, "Assets")
    os.makedirs(assets_dir, exist_ok=True)
    if not os.path.isdir(assets_dir):
        raise NotADirectoryError(f"Expected directory but found file: {assets_dir}")
    print(f"  ✓ Created: {assets_dir}")
    
    # Create assets subdirectory (lowercase - for runtime assets)
    runtime_assets_dir = os.path.join(package_dir, "assets")
    os.makedirs(runtime_assets_dir, exist_ok=True)
    if not os.path.isdir(runtime_assets_dir):
        raise NotADirectoryError(f"Expected directory but found file: {runtime_assets_dir}")
    print(f"  ✓ Created: {runtime_assets_dir}")
    
    return package_dir

def copy_executable(base_dir, package_dir):
    """Copy the EXE to package directory."""
    print_step(3, 6, "Copying executable...")
    
    # Look for the EXE in common locations
    exe_locations = [
        os.path.join(base_dir, "dist", "Sileti.exe"),
        os.path.join(base_dir, "dist", "RELEASE 2", "Sileti.exe"),
        os.path.join(base_dir, "dist", "RELEASE 2_2_2", "Sileti.exe"),
    ]
    
    exe_path = None
    for location in exe_locations:
        if os.path.exists(location):
            exe_path = location
            break
    
    if not exe_path:
        print("  ✗ ERROR: Sileti.exe not found!")
        print(f"  Searched in:")
        for loc in exe_locations:
            print(f"    - {loc}")
        return False
    
    dest_exe = os.path.join(package_dir, "Sileti.exe")
    shutil.copy2(exe_path, dest_exe)
    size_mb = os.path.getsize(dest_exe) / (1024 * 1024)
    print(f"  ✓ Copied Sileti.exe ({size_mb:.1f} MB)")
    print(f"    From: {exe_path}")
    return True

def copy_assets(base_dir, package_dir):
    """Copy all required assets."""
    print_step(4, 6, "Copying assets...")
    
    # Source assets directory
    source_assets = os.path.join(base_dir, "dist", "RELEASE 2", "Assets")
    if not os.path.exists(source_assets):
        source_assets = os.path.join(base_dir, "assets")
    
    # MSIX Store logos (go to Assets/)
    store_logos = [
        "Square44x44Logo.png",
        "Square150x150Logo.png",
        "Wide310x150Logo.png",
        "StoreLogo.png"
    ]
    
    assets_dir = os.path.join(package_dir, "Assets")
    copied_count = 0
    
    for logo in store_logos:
        src = os.path.join(source_assets, logo)
        if os.path.exists(src):
            dst = os.path.join(assets_dir, logo)
            shutil.copy2(src, dst)
            print(f"  ✓ {logo}")
            copied_count += 1
        else:
            print(f"  ⚠ Missing: {logo}")
    
    # Runtime assets (go to assets/ - lowercase)
    runtime_assets = ["icon_64.png", "app.ico", "icon_16.png", "icon_32.png", 
                      "icon_48.png", "icon_128.png", "icon_256.png"]
    
    runtime_assets_dir = os.path.join(package_dir, "assets")
    
    for asset in runtime_assets:
        src = os.path.join(source_assets, asset)
        if os.path.exists(src):
            dst = os.path.join(runtime_assets_dir, asset)
            shutil.copy2(src, dst)
            copied_count += 1
    
    print(f"  ✓ Copied {copied_count} asset files")
    return True

def create_manifest(package_dir):
    """Create the AppxManifest.xml file."""
    print_step(5, 6, "Creating AppxManifest.xml...")
    
    manifest_content = f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  
  <Identity Name="FabsoftX.Sileti"
            Publisher="{PUBLISHER_CN}"
            Version="{APP_VERSION}"
            ProcessorArchitecture="x64" />
  
  <Properties>
    <DisplayName>Sileti</DisplayName>
    <PublisherDisplayName>{PUBLISHER_DISPLAY_NAME}</PublisherDisplayName>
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
    print(f"    Version: {APP_VERSION}")
    print(f"    Publisher: {PUBLISHER_DISPLAY_NAME}")
    return True

def create_msix_package(makeappx, base_dir, package_dir):
    """Create the MSIX package using makeappx."""
    print_step(6, 6, "Creating MSIX package...")
    
    output_msix = os.path.join(base_dir, f"Sileti_{APP_VERSION.replace('.', '_')}.msix")
    
    # Remove old MSIX if exists
    if os.path.exists(output_msix):
        os.remove(output_msix)
    
    # Build the package
    cmd = [
        makeappx,
        "pack",
        "/d", package_dir,
        "/p", output_msix,
        "/nv"  # No version validation
    ]
    
    print(f"  Running makeappx...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"  ✗ ERROR: Failed to create MSIX package")
        print(f"\n  Error output:")
        print(result.stderr)
        return None
    
    if os.path.exists(output_msix):
        size_mb = os.path.getsize(output_msix) / (1024 * 1024)
        print(f"  ✓ MSIX package created successfully!")
        print(f"    Location: {output_msix}")
        print(f"    Size: {size_mb:.1f} MB")
        return output_msix
    else:
        print(f"  ✗ ERROR: MSIX file was not created")
        return None

def main():
    """Main execution function."""
    print_header("Sileti MSIX Package Creator")
    print("\nThis script will create a Microsoft Store-ready MSIX package.")
    print("Make sure you have built Sileti.exe before running this script.")
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Step 1: Check prerequisites
    makeappx = check_prerequisites()
    if not makeappx:
        print("\n" + "=" * 70)
        print("  ALTERNATIVE: Use MSIX Packaging Tool (GUI)")
        print("=" * 70)
        print("\n  If you don't have Windows SDK, you can use the MSIX Packaging Tool:")
        print("  1. Install from Microsoft Store: https://www.microsoft.com/store/productId/9N5LW3JBCXKF")
        print("  2. Follow the instructions in MSIX_PACKAGING_GUIDE.md")
        return 1
    
    # Step 2: Prepare package directory
    package_dir = prepare_package_directory(base_dir)
    
    # Step 3: Copy executable
    if not copy_executable(base_dir, package_dir):
        return 1
    
    # Step 4: Copy assets
    if not copy_assets(base_dir, package_dir):
        return 1
    
    # Step 5: Create manifest
    if not create_manifest(package_dir):
        return 1
    
    # Step 6: Create MSIX package
    output_msix = create_msix_package(makeappx, base_dir, package_dir)
    if not output_msix:
        return 1
    
    # Success!
    print_header("SUCCESS!")
    print(f"\n  Your MSIX package is ready: {output_msix}")
    print("\n  Next steps:")
    print("  1. Test the package locally by double-clicking it")
    print("  2. Run Windows App Certification Kit (optional but recommended)")
    print("  3. Upload to Microsoft Partner Center")
    print("  4. Submit for certification")
    print("\n  For detailed submission instructions, see MSIX_PACKAGING_GUIDE.md")
    print("\n" + "=" * 70)
    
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

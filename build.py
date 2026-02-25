"""
Build script for Sileti application.
Generates icons and creates Windows executable using PyInstaller.
"""
import os
import sys
import subprocess
import shutil


REQUIRED_PACKAGES = [
    "customtkinter",
    "edge_tts",
    "pygame",
    "keyboard",
    "pyperclip",
    "pystray",
    "PIL",
]


def ensure_dependencies() -> None:
    """Ensure runtime dependencies used by the packaged EXE are installed."""
    missing = []
    for package in REQUIRED_PACKAGES:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)

    if missing:
        print(f"  Installing missing dependencies: {', '.join(missing)}")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("=" * 50)
    print("Sileti Build Script")
    print("=" * 50)
    
    # Step 1: Copy icons from RELEASE 2\Assets (the source of truth)
    print("\n[1/3] Copying app icons from RELEASE 2\\Assets...")
    source_assets = os.path.join(base_dir, 'dist', 'RELEASE 2', 'Assets')
    target_assets = os.path.join(base_dir, 'assets')
    
    if os.path.exists(source_assets):
        os.makedirs(target_assets, exist_ok=True)
        icon_files = [
            'app.ico', 'icon_16.png', 'icon_32.png', 'icon_48.png', 
            'icon_64.png', 'icon_128.png', 'icon_256.png',
            'Square44x44Logo.png', 'Square150x150Logo.png', 
            'StoreLogo.png', 'Wide310x150Logo.png'
        ]
        copied = 0
        for filename in icon_files:
            src = os.path.join(source_assets, filename)
            dst = os.path.join(target_assets, filename)
            if os.path.exists(src):
                shutil.copy2(src, dst)
                print(f"  ✓ Copied {filename} ({os.path.getsize(dst)} bytes)")
                copied += 1
            else:
                print(f"  ⚠ Source not found: {filename}")
        print(f"  ✓ Copied {copied} icon files from RELEASE 2\\Assets")
    else:
        print(f"  ⚠ Source folder not found: {source_assets}")
        print("  Using existing icons in assets folder")
    
    # Step 2: Install PyInstaller if needed
    print("\n[2/3] Checking PyInstaller...")
    try:
        import PyInstaller
        print(f"  ✓ PyInstaller {PyInstaller.__version__} found")
    except ImportError:
        print("  Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
        print("  ✓ PyInstaller installed")

    # Ensure all runtime dependencies are available to PyInstaller analysis
    print("\n[2.5/3] Checking runtime dependencies...")
    ensure_dependencies()
    print("  ✓ Runtime dependencies available")
    
    # Step 3: Build executable
    print("\n[3/3] Building executable...")
    
    # PyInstaller command
    icon_path = os.path.join(base_dir, 'assets', 'app.ico')
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=Sileti",
        "--onefile",
        "--windowed",
        "--noconfirm",
        f"--icon={icon_path}",
        f"--add-data=assets;assets",
        "--collect-all=customtkinter",
        "--hidden-import=customtkinter",
        "--hidden-import=darkdetect",
        "--hidden-import=pystray._win32",
        "--hidden-import=PIL._tkinter_finder",
        "sileti_app.py"
    ]
    
    print(f"  Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=base_dir)
    
    if result.returncode == 0:
        exe_path = os.path.join(base_dir, 'dist', 'Sileti.exe')
        print(f"\n{'=' * 50}")
        print("BUILD SUCCESSFUL!")
        print(f"{'=' * 50}")
        print(f"\nExecutable location:")
        print(f"  {exe_path}")
        print(f"\nFile size: {os.path.getsize(exe_path) / (1024*1024):.1f} MB")
        print("\nYou can now distribute Sileti.exe")
    else:
        print(f"\n✗ Build failed with return code {result.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    main()

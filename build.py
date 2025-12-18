"""
Build script for Desktop Voice application.
Generates icons and creates Windows executable using PyInstaller.
"""
import os
import sys
import subprocess
import shutil

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("=" * 50)
    print("Desktop Voice Build Script")
    print("=" * 50)
    
    # Step 1: Generate icons
    print("\n[1/3] Generating app icons...")
    try:
        from icon import save_icons
        paths = save_icons(base_dir)
        print(f"  ✓ Icons generated: {len(paths)} files")
        for key, path in paths.items():
            print(f"    - {key}: {os.path.basename(path)}")
    except Exception as e:
        print(f"  ✗ Failed to generate icons: {e}")
        print("  Installing Pillow and retrying...")
        subprocess.run([sys.executable, "-m", "pip", "install", "Pillow"], check=True)
        from icon import save_icons
        paths = save_icons(base_dir)
        print(f"  ✓ Icons generated: {len(paths)} files")
    
    # Step 2: Install PyInstaller if needed
    print("\n[2/3] Checking PyInstaller...")
    try:
        import PyInstaller
        print(f"  ✓ PyInstaller {PyInstaller.__version__} found")
    except ImportError:
        print("  Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
        print("  ✓ PyInstaller installed")
    
    # Step 3: Build executable
    print("\n[3/3] Building executable...")
    
    # PyInstaller command
    icon_path = os.path.join(base_dir, 'assets', 'app.ico')
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=DesktopVoice",
        "--onefile",
        "--windowed",
        "--noconfirm",
        f"--icon={icon_path}",
        f"--add-data=assets;assets",
        "--hidden-import=pystray._win32",
        "--hidden-import=PIL._tkinter_finder",
        "app.py"
    ]
    
    print(f"  Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=base_dir)
    
    if result.returncode == 0:
        exe_path = os.path.join(base_dir, 'dist', 'DesktopVoice.exe')
        print(f"\n{'=' * 50}")
        print("BUILD SUCCESSFUL!")
        print(f"{'=' * 50}")
        print(f"\nExecutable location:")
        print(f"  {exe_path}")
        print(f"\nFile size: {os.path.getsize(exe_path) / (1024*1024):.1f} MB")
        print("\nYou can now distribute DesktopVoice.exe")
    else:
        print(f"\n✗ Build failed with return code {result.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    main()

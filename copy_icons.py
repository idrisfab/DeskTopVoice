"""Force copy icons from RELEASE 2\Assets to source assets folder."""
import shutil
import os

src = r'c:\OnyxDev\DeskTopVoice\dist\RELEASE 2\Assets'
dst = r'c:\OnyxDev\DeskTopVoice\assets'

print(f"Source: {src}")
print(f"Destination: {dst}")
print(f"Source exists: {os.path.exists(src)}")

if os.path.exists(src):
    for f in os.listdir(src):
        src_file = os.path.join(src, f)
        dst_file = os.path.join(dst, f)
        print(f"Copying {f}...")
        shutil.copy2(src_file, dst_file)
        print(f"  -> {dst_file} ({os.path.getsize(dst_file)} bytes)")
    print("Done!")
else:
    print("ERROR: Source folder not found!")

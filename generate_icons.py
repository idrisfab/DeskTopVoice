"""Quick script to generate app icons."""
from PIL import Image, ImageDraw
import os

def create_icon(size):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    p = size // 16
    draw.ellipse([p, p, size-p, size-p], fill=(31, 106, 165, 255))
    mw, mh = size//4, int(size/2.5)
    mx, my = (size-mw)//2, size//4
    draw.rounded_rectangle([mx, my, mx+mw, my+mh], radius=mw//2, fill=(255,255,255,255))
    return img

if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    assets = os.path.join(base, 'assets')
    os.makedirs(assets, exist_ok=True)
    
    for s in [256, 128, 64, 48, 32, 16]:
        path = os.path.join(assets, f'icon_{s}.png')
        create_icon(s).save(path)
        print(f"Created {path}")
    
    ico_path = os.path.join(assets, 'app.ico')
    create_icon(256).save(ico_path, format='ICO')
    print(f"Created {ico_path}")
    print("Done!")

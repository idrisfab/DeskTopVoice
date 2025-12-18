"""
Generate Windows Store assets (Tiles, Splash, Logos).
Creates all required image sizes for MSIX packaging and Store listing.
"""
import os
from PIL import Image
from icon import create_app_icon, DARK_BG

def create_store_assets(base_dir):
    assets_dir = os.path.join(base_dir, 'store_assets')
    os.makedirs(assets_dir, exist_ok=True)
    
    print(f"Generating Store assets in: {assets_dir}")
    
    # Store requires specific sizes
    # Format: (Size, Filename, Icon_Padding_Ratio)
    assets = [
        (71, "SmallTile.scale-100.png", 0.15),
        (150, "Square150x150Logo.scale-100.png", 0.2),
        (310, "Square310x310Logo.scale-100.png", 0.25),
        (44, "Square44x44Logo.scale-100.png", 0.1),
        (50, "StoreLogo.scale-100.png", 0.0),
        (300, "StoreLogo.scale-200.png", 0.1),  # High-res for listing
    ]
    
    # Generate square assets
    for size, name, padding in assets:
        # Create solid background
        img = Image.new('RGBA', (size, size), DARK_BG)
        
        # Calculate icon size
        icon_size = int(size * (1 - padding * 2))
        if icon_size < 1: icon_size = 1
        
        icon = create_app_icon(icon_size)
        
        # Paste centered
        x = (size - icon_size) // 2
        y = (size - icon_size) // 2
        img.paste(icon, (x, y), icon)
        
        save_path = os.path.join(assets_dir, name)
        img.save(save_path)
        print(f"  ✓ {name}")

    # Generate Wide Tile (310x150)
    wide_img = Image.new('RGBA', (310, 150), DARK_BG)
    icon = create_app_icon(110)
    x = (310 - 110) // 2
    y = (150 - 110) // 2
    wide_img.paste(icon, (x, y), icon)
    wide_img.save(os.path.join(assets_dir, "Wide310x150Logo.scale-100.png"))
    print("  ✓ Wide310x150Logo.scale-100.png")
    
    # Generate Splash Screen (620x300)
    splash_img = Image.new('RGBA', (620, 300), DARK_BG)
    icon = create_app_icon(180)
    x = (620 - 180) // 2
    y = (300 - 180) // 2
    splash_img.paste(icon, (x, y), icon)
    splash_img.save(os.path.join(assets_dir, "SplashScreen.scale-100.png"))
    print("  ✓ SplashScreen.scale-100.png")
    
    print("\nAll Store assets generated successfully.")

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    create_store_assets(base_dir)

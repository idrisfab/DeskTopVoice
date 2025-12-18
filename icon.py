"""
Generate app icon programmatically using Pillow.
Creates a simple microphone icon for the Desktop Voice app.
"""
from PIL import Image, ImageDraw, ImageFont
import os


def create_app_icon(size: int = 256) -> Image.Image:
    """Create a microphone-style app icon."""
    # Create image with transparent background
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Colors
    bg_color = (31, 106, 165, 255)  # Blue background
    mic_color = (255, 255, 255, 255)  # White microphone
    
    # Draw circular background
    padding = size // 16
    draw.ellipse(
        [padding, padding, size - padding, size - padding],
        fill=bg_color
    )
    
    # Draw microphone body (rounded rectangle)
    mic_width = size // 4
    mic_height = size // 2.5
    mic_x = (size - mic_width) // 2
    mic_y = size // 4
    
    # Microphone head (rounded top)
    draw.rounded_rectangle(
        [mic_x, mic_y, mic_x + mic_width, mic_y + mic_height],
        radius=mic_width // 2,
        fill=mic_color
    )
    
    # Microphone stand (arc)
    stand_width = mic_width * 1.5
    stand_x = (size - stand_width) // 2
    stand_y = mic_y + mic_height * 0.6
    stand_height = mic_height * 0.5
    
    # Draw the U-shaped stand
    draw.arc(
        [stand_x, stand_y, stand_x + stand_width, stand_y + stand_height],
        start=0, end=180,
        fill=mic_color,
        width=size // 20
    )
    
    # Vertical line from stand
    line_x = size // 2
    line_top = stand_y + stand_height // 2
    line_bottom = size - size // 4
    draw.line(
        [line_x, line_top, line_x, line_bottom],
        fill=mic_color,
        width=size // 20
    )
    
    # Base
    base_width = mic_width * 1.2
    base_x = (size - base_width) // 2
    base_y = line_bottom - size // 40
    draw.rounded_rectangle(
        [base_x, base_y, base_x + base_width, base_y + size // 15],
        radius=size // 30,
        fill=mic_color
    )
    
    return img


def save_icons(base_path: str) -> dict:
    """Save icons in multiple sizes for different uses."""
    sizes = {
        'icon_256.png': 256,
        'icon_128.png': 128,
        'icon_64.png': 64,
        'icon_48.png': 48,
        'icon_32.png': 32,
        'icon_16.png': 16,
    }
    
    assets_dir = os.path.join(base_path, 'assets')
    os.makedirs(assets_dir, exist_ok=True)
    
    paths = {}
    for filename, size in sizes.items():
        icon = create_app_icon(size)
        filepath = os.path.join(assets_dir, filename)
        icon.save(filepath, 'PNG')
        paths[size] = filepath
    
    # Also create ICO file for Windows
    icon_256 = create_app_icon(256)
    ico_path = os.path.join(assets_dir, 'app.ico')
    
    # Create multi-size ICO
    icon_sizes = [create_app_icon(s) for s in [256, 128, 64, 48, 32, 16]]
    icon_256.save(ico_path, format='ICO', sizes=[(s.width, s.height) for s in icon_sizes])
    paths['ico'] = ico_path
    
    return paths


if __name__ == "__main__":
    # Generate icons when run directly
    import sys
    base_path = os.path.dirname(os.path.abspath(__file__))
    paths = save_icons(base_path)
    print("Icons generated:")
    for key, path in paths.items():
        print(f"  {key}: {path}")

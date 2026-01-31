"""
Generate app icon programmatically using Pillow.
Creates a premium icon for the Sileti app with gradient-style design.
"""
from PIL import Image, ImageDraw, ImageFont
import os


# Sileti brand colors
PURPLE = (191, 90, 242, 255)      # #BF5AF2 Electric Purple
CYAN = (50, 215, 75, 255)         # #32D74B Cyan/Green
DARK_BG = (18, 18, 18, 255)       # #121212 Dark background
WHITE = (255, 255, 255, 255)


def create_app_icon(size: int = 256, supersample: int = 4) -> Image.Image:
    """Create a premium Sileti app icon with sound wave design.
    
    Args:
        size: Final output size
        supersample: Render at this multiplier then downscale for anti-aliasing
    """
    # Render at higher resolution for better quality
    render_size = size * supersample
    img = Image.new('RGBA', (render_size, render_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Draw circular dark background
    padding = render_size // 32
    draw.ellipse(
        [padding, padding, render_size - padding, render_size - padding],
        fill=DARK_BG
    )
    
    # Draw purple outer ring
    ring_width = render_size // 16
    draw.ellipse(
        [padding, padding, render_size - padding, render_size - padding],
        outline=PURPLE,
        width=ring_width
    )
    
    # Draw stylized "S" made of sound waves
    center_x = render_size // 2
    center_y = render_size // 2
    
    # Sound wave bars (representing voice/audio)
    bar_width = render_size // 14
    bar_gap = render_size // 10
    bar_heights = [0.3, 0.5, 0.7, 0.5, 0.3]  # Relative heights
    
    total_width = len(bar_heights) * bar_width + (len(bar_heights) - 1) * (bar_gap - bar_width)
    start_x = center_x - total_width // 2
    
    for i, rel_height in enumerate(bar_heights):
        bar_height = int(render_size * 0.4 * rel_height)
        x = start_x + i * bar_gap
        y = center_y - bar_height // 2
        
        # Gradient effect: purple to cyan across bars
        if i < 2:
            color = PURPLE
        elif i == 2:
            # Middle bar - blend color
            color = (120, 152, 158, 255)
        else:
            color = CYAN
        
        draw.rounded_rectangle(
            [x, y, x + bar_width, y + bar_height],
            radius=bar_width // 2,
            fill=color
        )
    
    # Downscale with high-quality resampling for anti-aliasing
    if supersample > 1:
        img = img.resize((size, size), Image.Resampling.LANCZOS)
    
    return img


def save_icons(base_path: str) -> dict:
    """Save icons in multiple sizes for different uses."""
    sizes = {
        'icon_512.png': 512,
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
        # Use higher supersample for smaller icons to maintain quality
        supersample = 8 if size <= 64 else 4
        icon = create_app_icon(size, supersample=supersample)
        filepath = os.path.join(assets_dir, filename)
        icon.save(filepath, 'PNG', optimize=False)
        paths[size] = filepath
        print(f"  Generated {filename}")
    
    # Also create ICO file for Windows - include all sizes for best quality
    ico_path = os.path.join(assets_dir, 'app.ico')
    
    # Create multi-size ICO with high quality - Windows uses 256x256 max for ICO
    ico_sizes = [256, 128, 64, 48, 32, 16]
    icon_images = [create_app_icon(s, supersample=8) for s in ico_sizes]
    
    # Save using the largest icon and append smaller sizes
    icon_images[0].save(
        ico_path, 
        format='ICO', 
        append_images=icon_images[1:],
        sizes=[(img.width, img.height) for img in icon_images]
    )
    paths['ico'] = ico_path
    print(f"  Generated app.ico (multi-size: {ico_sizes})")
    
    return paths


if __name__ == "__main__":
    # Generate icons when run directly
    import sys
    base_path = os.path.dirname(os.path.abspath(__file__))
    paths = save_icons(base_path)
    print("Icons generated:")
    for key, path in paths.items():
        print(f"  {key}: {path}")

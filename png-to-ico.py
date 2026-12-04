from pathlib import Path
from PIL import Image

png_path = Path("assets/app_icon.png")
ico_path = Path("assets/app_icon.ico")

img = Image.open(png_path).convert("RGBA")
img.save(
    ico_path,
    format="ICO",
    sizes=[(16, 16), (32, 32), (48, 48), (64, 64)],
)
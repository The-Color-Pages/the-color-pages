"""Turn the rendered ad.png into ad.jpg (full size, for download and print) and ad.1080.webp."""
from pathlib import Path
from PIL import Image
OUT = Path(__file__).resolve().parents[2] / "assets/features/home-for-the-holidays"
im = Image.open(OUT / "ad.png").convert("RGB")
im.save(OUT / "ad.jpg", quality=90, optimize=True, progressive=True)
im.resize((1080, 1350), Image.LANCZOS).save(OUT / "ad.1080.webp", quality=86, method=6)
(OUT / "ad.png").unlink()

"""
Converts every .jpg / .jpeg / .png in public/image to .webp (same file name, new extension).
Logo files (any name containing "log") are skipped and keep their original extension.

Usage (from the project folder):
    pip install pillow
    python convert_images.py            # converts, keeps the originals
    python convert_images.py --delete   # converts, then deletes the original jpg/png files
"""
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow is missing. Run:  pip install pillow")

FOLDER = Path(__file__).resolve().parent / "public" / "image"
DELETE = "--delete" in sys.argv
QUALITY = 82

if not FOLDER.is_dir():
    sys.exit(f"Folder not found: {FOLDER}")

done = skipped = 0
before = after = 0
for f in sorted(FOLDER.rglob("*")):
    if not f.is_file() or f.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        continue
    if "log" in f.stem.lower():
        print(f"skip (logo)  {f.name}")
        skipped += 1
        continue
    out = f.with_suffix(".webp")
    try:
        with Image.open(f) as im:
            im.load()
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "transparency" in im.info or im.mode in ("LA", "P") else "RGB")
            im.save(out, "WEBP", quality=QUALITY, method=6)
    except Exception as e:                      # never stop on one bad file
        print(f"FAILED       {f.name}: {e}")
        continue
    before += f.stat().st_size
    after += out.stat().st_size
    print(f"ok           {f.name} -> {out.name}  ({f.stat().st_size // 1024} KB -> {out.stat().st_size // 1024} KB)")
    if DELETE:
        f.unlink()
    done += 1

print(f"\nConverted {done} image(s), skipped {skipped} logo(s).")
if before:
    print(f"Size: {before // 1024} KB -> {after // 1024} KB  (saved {100 - after * 100 // before}%)")

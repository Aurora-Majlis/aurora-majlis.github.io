"""Prepare photos for the website.

For every input image (JPEG, PNG, WebP; HEIC if pillow-heif is installed):
  - turns it the right way up (camera rotation),
  - removes all metadata (EXIF, GPS position, XMP, camera data),
  - saves it as WebP, at most 2000 px wide,
  - also saves smaller copies the site uses on phones and tablets:
    name-p-500.webp, name-p-800.webp, name-p-1080.webp, name-p-1600.webp
    (only sizes smaller than the photo itself),
  - prints the <img> attributes to use in the page.

Usage:
    python tools/process_images.py photo.jpg [more.png ...] [--name lake-cabin] [--out site/images]

Requires Pillow (pip install pillow).
"""
import argparse
import os
import re
import sys
import unicodedata

from PIL import Image, ImageOps

try:  # optional: iPhone photos
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(ROOT, "site", "images")
MAX_WIDTH = 2000
VARIANTS = [500, 800, 1080, 1600]
QUALITY = 80
MAX_INPUT_BYTES = 20 * 1024 * 1024


def slugify(name):
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower()
    return name or "image"


def save_webp(im, path):
    # Pillow writes no EXIF/XMP unless asked to, so the result carries no metadata.
    im.save(path, "WEBP", quality=QUALITY, method=6)


def process(src, out_dir, name=None):
    if os.path.getsize(src) > MAX_INPUT_BYTES:
        raise ValueError(f"{src}: larger than 20 MB")
    slug = slugify(name or os.path.splitext(os.path.basename(src))[0])
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        im = im.convert("RGBA" if has_alpha else "RGB")
        # Copy only the pixels: drops every bit of metadata.
        clean = Image.new(im.mode, im.size)
        clean.paste(im)
        if clean.width > MAX_WIDTH:
            clean = clean.resize((MAX_WIDTH, round(clean.height * MAX_WIDTH / clean.width)), Image.LANCZOS)

    os.makedirs(out_dir, exist_ok=True)
    main_path = os.path.join(out_dir, f"{slug}.webp")
    if os.path.exists(main_path):
        raise ValueError(f"{main_path} already exists: choose another --name")
    save_webp(clean, main_path)
    written = [(clean.width, main_path)]
    for w in VARIANTS:
        if w < clean.width:
            v = clean.resize((w, round(clean.height * w / clean.width)), Image.LANCZOS)
            p = os.path.join(out_dir, f"{slug}-p-{w}.webp")
            save_webp(v, p)
            written.append((w, p))
    return slug, clean.width, clean.height, sorted(written)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--name", help="file name to use (only with one image)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output folder (default site/images)")
    args = ap.parse_args()
    if args.name and len(args.images) > 1:
        ap.error("--name works with one image at a time")

    for src in args.images:
        try:
            slug, w, h, files = process(src, args.out, args.name)
        except Exception as e:  # report and continue with the next image
            print(f"SKIPPED {src}: {e}", file=sys.stderr)
            continue
        largest = files[-1][1]
        srcset = ", ".join(f"images/{os.path.basename(p)} {fw}w" for fw, p in files)
        print(f"{src} -> {os.path.basename(largest)} ({w}x{h}, {len(files)} files)")
        print(f'  src="images/{os.path.basename(largest)}"')
        print(f'  srcset="{srcset}"')
        print(f'  sizes="(max-width: {w}px) 100vw, {w}px"')
        print('  (in fr/, es/ and ar/ pages, use "../images/...")')


if __name__ == "__main__":
    main()

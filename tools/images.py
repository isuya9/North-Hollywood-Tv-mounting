"""Image pipeline: brand assets (logo, favicons, social image) and gallery photos.

Only rewrites a file when its source is newer, so rebuilds stay fast.
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "brand"
OUT = ROOT / "assets" / "img"
PHOTOS = ROOT / "photos"
GALLERY_OUT = ROOT / "assets" / "gallery"
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
ORANGE = (253, 93, 1)
INK = (11, 11, 12)


def _trim(im, pad=0):
    """Crop the white margin around a logo without resizing or recoloring it."""
    rgb = im.convert("RGB")
    bg = Image.new("RGB", rgb.size, (255, 255, 255))
    mask = ImageChops.difference(rgb, bg).convert("L").point(lambda v: 255 if v > 24 else 0)
    l, t, r, b = mask.getbbox()
    return rgb.crop((max(0, l - pad), max(0, t - pad), min(rgb.width, r + pad), min(rgb.height, b + pad)))


def _fresh(src, dst):
    return dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime


def _square(im, size, margin=0.08, bg=(255, 255, 255)):
    """Fit `im` inside a square canvas, keeping its proportions."""
    canvas = Image.new("RGB", (size, size), bg)
    inner = int(size * (1 - 2 * margin))
    fit = im.copy()
    fit.thumbnail((inner, inner), Image.LANCZOS)
    canvas.paste(fit, ((size - fit.width) // 2, (size - fit.height) // 2))
    return canvas


def brand_assets():
    OUT.mkdir(parents=True, exist_ok=True)
    wide_src = BRAND / "logo-wide-original.png"
    icon_src = BRAND / "logo-icon-original.png"
    logo_png = OUT / "logo.png"
    if not _fresh(wide_src, logo_png):
        wide = _trim(Image.open(wide_src), 6)
        h = 168  # 3x the 56px header height
        w = round(wide.width * h / wide.height)
        small = wide.resize((w, h), Image.LANCZOS)
        small.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(logo_png, optimize=True)
        small.save(OUT / "logo.webp", quality=90, method=6)
    if not _fresh(icon_src, OUT / "favicon-32.png"):
        icon = _trim(Image.open(icon_src), 0)
        _square(icon, 32, 0.02).save(OUT / "favicon-32.png", optimize=True)
        _square(icon, 48, 0.02).save(ROOT / "favicon.ico", sizes=[(48, 48), (32, 32), (16, 16)])
        _square(icon, 180, 0.08).save(OUT / "apple-touch-icon.png", optimize=True)
        _square(icon, 192, 0.08).save(OUT / "icon-192.png", optimize=True)
        _square(icon, 512, 0.08).save(OUT / "icon-512.png", optimize=True)
    og = OUT / "og-image.jpg"
    if not _fresh(wide_src, og):
        _social_image(og)
    return {"logo_w": Image.open(logo_png).width, "logo_h": Image.open(logo_png).height}


def _font(size, bold=True):
    names = ["/usr/share/fonts/opentype/inter/Inter-Bold.otf" if bold else "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in names:
        if Path(n).exists():
            return ImageFont.truetype(n, size)
    return ImageFont.load_default()


def _social_image(dst):
    """1200x630 share image: the supplied logo on white, with an orange band."""
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (255, 255, 255))
    wide = _trim(Image.open(BRAND / "logo-wide-original.png"), 0)
    wide.thumbnail((900, 360), Image.LANCZOS)
    img.paste(wide, ((W - wide.width) // 2, 70))
    d = ImageDraw.Draw(img)
    d.rectangle((0, H - 130, W, H), fill=INK)
    d.rectangle((0, H - 136, W, H - 130), fill=ORANGE)
    text = "TV mounting in North Hollywood & nearby LA"
    f = _font(40)
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, H - 92), text, fill=(255, 255, 255), font=f)
    img.save(dst, quality=88, optimize=True)


def gallery_images():
    """Make web-sized WebP + JPEG copies of every photo in photos/.

    Returns {source_name: {"full": path, "thumb": path, "w":, "h":}}.
    """
    GALLERY_OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    if not PHOTOS.exists():
        return result
    for src in sorted(PHOTOS.iterdir()):
        if src.suffix.lower() not in PHOTO_EXT:
            continue
        stem = src.stem.lower().replace(" ", "-")
        full = GALLERY_OUT / f"{stem}.webp"
        thumb = GALLERY_OUT / f"{stem}-thumb.webp"
        jpg = GALLERY_OUT / f"{stem}.jpg"
        if not (_fresh(src, full) and _fresh(src, thumb) and _fresh(src, jpg)):
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            big = im.copy(); big.thumbnail((1600, 1600), Image.LANCZOS)
            big.save(full, quality=82, method=6)
            big.save(jpg, quality=82, optimize=True, progressive=True)
            sm = ImageOps.fit(im, (640, 480), Image.LANCZOS)
            sm.save(thumb, quality=78, method=6)
        with Image.open(full) as f:
            w, h = f.size
        result[src.name] = {"full": f"assets/gallery/{stem}.webp", "jpg": f"assets/gallery/{stem}.jpg",
                            "thumb": f"assets/gallery/{stem}-thumb.webp", "w": w, "h": h}
    return result

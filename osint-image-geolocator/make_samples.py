"""
make_samples.py - creates demo images in ./samples so the tool can be tried
without real photos. Three files: two with GPS EXIF, one with metadata stripped.

    python make_samples.py
"""
from pathlib import Path

from PIL import Image, ImageDraw
from PIL.TiffImagePlugin import IFDRational

OUT = Path(__file__).resolve().parent / "samples"
OUT.mkdir(exist_ok=True)


def rational(x):
    return IFDRational(int(round(x * 10000)), 10000)


def dms(value):
    value = abs(value)
    deg = int(value)
    minutes = int((value - deg) * 60)
    seconds = (value - deg - minutes / 60) * 3600
    return (rational(deg), rational(minutes), rational(seconds))


def picture(label, colour):
    img = Image.new("RGB", (800, 520), colour)
    draw = ImageDraw.Draw(img)
    draw.rectangle((20, 20, 780, 500), outline="white", width=4)
    draw.text((40, 40), label, fill="white")
    return img


def save_with_gps(name, label, colour, lat, lon, make, model, taken, software=None):
    img = picture(label, colour)
    exif = Image.Exif()
    exif[0x010F] = make
    exif[0x0110] = model
    if software:
        exif[0x0131] = software
    exif.get_ifd(0x8769)[0x9003] = taken  # DateTimeOriginal
    gps = exif.get_ifd(0x8825)
    gps[1] = "N" if lat >= 0 else "S"
    gps[2] = dms(lat)
    gps[3] = "E" if lon >= 0 else "W"
    gps[4] = dms(lon)
    gps[5] = 0
    gps[6] = rational(14.0)
    img.save(OUT / name, "JPEG", exif=exif)


save_with_gps("gateway_of_india.jpg", "Sample 1 - Mumbai", (30, 90, 140),
              18.9220, 72.8347, "Samsung", "Galaxy S23", "2024:03:15 10:42:11")
save_with_gps("eiffel_tower.jpg", "Sample 2 - Paris", (120, 60, 90),
              48.8584, 2.2945, "Apple", "iPhone 14", "2024:05:02 17:08:45",
              software="Adobe Photoshop 25.0")
picture("Sample 3 - no metadata", (70, 110, 70)).save(OUT / "stripped_no_exif.png", "PNG")

print(f"Created 3 sample images in {OUT}")

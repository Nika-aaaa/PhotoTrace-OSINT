"""
analyzer.py - core logic for the OSINT Image Forensics & Geolocation Tool.

Design rule for cross-platform parity: only pure-Python libraries (Pillow +
standard library). No shell commands, no OS-specific paths, so the same image
produces byte-identical JSON on Windows and Linux.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime

from PIL import Image, ImageOps
from PIL.ExifTags import GPSTAGS, TAGS

EXIF_IFD = 0x8769
GPS_IFD = 0x8825

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}

EDITING_SOFTWARE = (
    "photoshop", "lightroom", "gimp", "paint.net", "snapseed", "pixelmator",
    "affinity", "canva", "picsart", "facetune",
)

REVERSE_SEARCH_LINKS = [
    ("Google Lens", "https://lens.google.com/"),
    ("Bing Visual Search", "https://www.bing.com/visualsearch"),
    ("TinEye", "https://tineye.com/"),
    ("Yandex Images", "https://yandex.com/images/"),
]


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _clean(value):
    """Convert EXIF values into plain JSON-safe Python types."""
    if isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return round(value, 6)
    if isinstance(value, bytes):
        if len(value) > 64:
            return f"<{len(value)} bytes>"
        text = value.decode("utf-8", "ignore").strip("\x00 ").strip()
        return text if text else f"<{len(value)} bytes>"
    if isinstance(value, (tuple, list)):
        return [_clean(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    try:  # IFDRational and friends
        return round(float(value), 6)
    except (TypeError, ValueError, ZeroDivisionError):
        return str(value)


def _dms_to_decimal(dms, ref):
    try:
        degrees, minutes, seconds = (float(x) for x in dms)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    decimal = degrees + minutes / 60.0 + seconds / 3600.0
    if str(ref).strip().upper() in ("S", "W"):
        decimal = -decimal
    return round(decimal, 6)


def _parse_exif_datetime(text):
    if not isinstance(text, str):
        return None
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text.strip(), fmt).isoformat(sep=" ")
        except ValueError:
            continue
    return None


def _thumbnail_data_uri(img, size=360):
    try:
        thumb = ImageOps.exif_transpose(img)
    except Exception:
        thumb = img.copy()
    thumb = thumb.convert("RGB")
    thumb.thumbnail((size, size))
    buf = io.BytesIO()
    thumb.save(buf, format="JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


# --------------------------------------------------------------------------
# main analysis
# --------------------------------------------------------------------------
def analyze_image(data: bytes, filename: str, with_thumbnail: bool = True) -> dict:
    result = {
        "filename": filename,
        "size_bytes": len(data),
        "md5": hashlib.md5(data).hexdigest(),
        "sha256": hashlib.sha256(data).hexdigest(),
        "error": None,
    }

    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception as exc:  # corrupt or unsupported file
        result["error"] = f"Could not open image: {exc}"
        return result

    result.update(
        format=img.format,
        width=img.width,
        height=img.height,
        mode=img.mode,
    )

    # ---- read EXIF -------------------------------------------------------
    exif_all = {}
    gps_raw = {}
    try:
        exif = img.getexif()
        for tag_id, value in exif.items():
            exif_all[TAGS.get(tag_id, str(tag_id))] = _clean(value)
        try:
            for tag_id, value in exif.get_ifd(EXIF_IFD).items():
                exif_all[TAGS.get(tag_id, str(tag_id))] = _clean(value)
        except Exception:
            pass
        try:
            for tag_id, value in exif.get_ifd(GPS_IFD).items():
                gps_raw[GPSTAGS.get(tag_id, str(tag_id))] = _clean(value)
        except Exception:
            pass
    except Exception:
        pass

    result["has_exif"] = bool(exif_all or gps_raw)

    # ---- device / software / time ---------------------------------------
    result["device"] = {
        "make": exif_all.get("Make"),
        "model": exif_all.get("Model"),
        "lens": exif_all.get("LensModel"),
        "software": exif_all.get("Software"),
        "body_serial": exif_all.get("BodySerialNumber"),
        "lens_serial": exif_all.get("LensSerialNumber"),
        "owner": exif_all.get("CameraOwnerName") or exif_all.get("Artist"),
        "copyright": exif_all.get("Copyright"),
    }
    taken = exif_all.get("DateTimeOriginal") or exif_all.get("DateTime")
    result["taken_at"] = _parse_exif_datetime(taken)

    # ---- GPS -------------------------------------------------------------
    gps = None
    if gps_raw.get("GPSLatitude") and gps_raw.get("GPSLongitude"):
        lat = _dms_to_decimal(gps_raw["GPSLatitude"], gps_raw.get("GPSLatitudeRef", "N"))
        lon = _dms_to_decimal(gps_raw["GPSLongitude"], gps_raw.get("GPSLongitudeRef", "E"))
        valid = (
            lat is not None and lon is not None
            and -90 <= lat <= 90 and -180 <= lon <= 180
            and not (lat == 0 and lon == 0)
        )
        if valid:
            altitude = gps_raw.get("GPSAltitude")
            if isinstance(altitude, (int, float)) and gps_raw.get("GPSAltitudeRef") in (1, "1"):
                altitude = -altitude
            gps = {
                "latitude": lat,
                "longitude": lon,
                "altitude_m": altitude if isinstance(altitude, (int, float)) else None,
                "direction_deg": gps_raw.get("GPSImgDirection"),
                "gps_date": gps_raw.get("GPSDateStamp"),
                "google_maps": f"https://www.google.com/maps?q={lat},{lon}",
                "openstreetmap": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}",
                "address": None,
            }
    result["gps"] = gps

    # ---- findings + privacy score ---------------------------------------
    findings, score = [], 0
    dev = result["device"]

    if gps:
        score += 50
        findings.append({"level": "high", "text": "Embedded GPS coordinates reveal exactly where the photo was taken."})
    if result["taken_at"]:
        score += 15
        findings.append({"level": "medium", "text": f"Capture time recorded: {result['taken_at']}."})
    if dev["make"] or dev["model"]:
        score += 10
        name = " ".join(str(x) for x in (dev["make"], dev["model"]) if x)
        findings.append({"level": "low", "text": f"Device identified: {name}."})
    if dev["body_serial"] or dev["lens_serial"]:
        score += 15
        findings.append({"level": "high", "text": "Hardware serial number present; it can link photos to one camera."})
    if dev["owner"] or dev["copyright"]:
        score += 10
        findings.append({"level": "medium", "text": "Owner or copyright name is stored in the metadata."})
    software = str(dev["software"] or "")
    if software:
        score += 5
        if any(word in software.lower() for word in EDITING_SOFTWARE):
            findings.append({"level": "medium", "text": f"Software tag shows editing software ({software}); the image may have been modified."})
        else:
            findings.append({"level": "low", "text": f"Software tag: {software}."})
    if not result["has_exif"]:
        findings.append({"level": "info", "text": "No EXIF metadata found. It was probably stripped by a messaging app, social network or screenshot tool, so rely on visual cues instead."})

    score = min(score, 100)
    result["privacy_score"] = score
    result["privacy_level"] = (
        "high" if score >= 60 else "medium" if score >= 30 else "low" if score > 0 else "none"
    )
    result["findings"] = findings
    result["exif"] = dict(sorted(exif_all.items()))

    if with_thumbnail:
        result["thumbnail"] = _thumbnail_data_uri(img)
    return result


# --------------------------------------------------------------------------
# optional online lookup (OpenStreetMap Nominatim, 1 request/second policy)
# --------------------------------------------------------------------------
def reverse_geocode(lat: float, lon: float, timeout: int = 8):
    query = urllib.parse.urlencode(
        {"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 16, "accept-language": "en"}
    )
    request = urllib.request.Request(
        "https://nominatim.openstreetmap.org/reverse?" + query,
        headers={"User-Agent": "OSINT-Image-Geolocator/1.0 (college mini project)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
        return payload.get("display_name")
    except Exception:
        return None


def add_addresses(results: list) -> None:
    """Fill in gps['address'] for every result that has GPS. Polite rate limit."""
    first = True
    for item in results:
        if item.get("gps"):
            if not first:
                time.sleep(1.1)
            first = False
            item["gps"]["address"] = reverse_geocode(
                item["gps"]["latitude"], item["gps"]["longitude"]
            )


# --------------------------------------------------------------------------
# export helpers (identical output on every OS)
# --------------------------------------------------------------------------
CSV_COLUMNS = [
    "filename", "format", "width", "height", "size_bytes", "sha256", "taken_at",
    "make", "model", "software", "latitude", "longitude", "altitude_m",
    "address", "privacy_score", "privacy_level",
]


def export_rows(results: list) -> list:
    rows = []
    for r in results:
        gps = r.get("gps") or {}
        dev = r.get("device") or {}
        rows.append({
            "filename": r["filename"], "format": r.get("format"),
            "width": r.get("width"), "height": r.get("height"),
            "size_bytes": r["size_bytes"], "sha256": r["sha256"],
            "taken_at": r.get("taken_at"), "make": dev.get("make"),
            "model": dev.get("model"), "software": dev.get("software"),
            "latitude": gps.get("latitude"), "longitude": gps.get("longitude"),
            "altitude_m": gps.get("altitude_m"), "address": gps.get("address"),
            "privacy_score": r.get("privacy_score"), "privacy_level": r.get("privacy_level"),
        })
    return rows


def results_to_json(results: list) -> str:
    clean = [{k: v for k, v in r.items() if k != "thumbnail"} for r in results]
    return json.dumps(clean, indent=2, sort_keys=True, ensure_ascii=True)

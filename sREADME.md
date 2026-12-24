# PhotoTrace | OSINT Image Metadata Analyzer

PhotoTrace shows what a photo can reveal about where and when it was taken. It reads embedded EXIF tags, maps GPS coordinates, and explains which details could expose personal information. Use the local Flask interface to inspect individual photos or the Python CLI to review a folder and export findings.

**Location comes from embedded GPS tags.** If those tags are missing, PhotoTrace cannot infer a location from landmarks or scenery.

## Try the sample investigation

The repository includes three synthetic images. After setup, run the following command from the project directory.

```bash
python cli.py samples --json report.json --csv report.csv
```

| Sample | GPS coordinates | Privacy score |
| --- | --- | --- |
| [Gateway of India](samples/gateway_of_india.jpg) | 18.9220, 72.8347 | High · 75/100 |
| [Eiffel Tower](samples/eiffel_tower.jpg) | 48.8584, 2.2945 | High · 80/100 |
| [PNG without EXIF](samples/stripped_no_exif.png) | Unavailable | None · 0/100 |

Compare the two JPEG reports. Both expose GPS coordinates, capture time, and device details. The Eiffel Tower sample also contains an Adobe Photoshop tag. That tag is a clue about processing history, but it cannot prove that someone altered the scene.

## Setup

Use Python 3.9 or newer. Open a terminal in the folder containing `requirements.txt`.

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Web interface

```bash
python app.py
```

Open [localhost](http://127.0.0.1:5000/) if the browser does not open automatically. Select one or more JPEG, PNG, WebP, or TIFF files and run the analysis. The web app accepts up to 200 MiB per request.

- Review camera, timestamp, software, and ownership tags when available.
- Explore GPS points on a Leaflet map or open them in Google Maps or OpenStreetMap.
- Compare SHA-256 and MD5 file hashes. Prefer SHA-256 for integrity checks.
- Follow links to Google Lens, Bing Visual Search, TinEye, or Yandex Images for manual reverse image searches.

## Command line

```bash
# Inspect one file locally
python cli.py samples/gateway_of_india.jpg

# Include an online address lookup for GPS-tagged images
python cli.py samples --geocode
```

Pass one or more files or folders. Use `--json FILE` for detailed findings and `--csv FILE` for a summary table. Both options work together.

## Privacy and interpretation

For offline analysis, use the CLI without `--geocode`. The web report loads Leaflet from a CDN and requests map tiles from OpenStreetMap, which can reveal the area being viewed. Optional address lookup sends coordinates to OpenStreetMap Nominatim. Reverse image search requires you to submit the image separately.

Metadata can be edited or removed. Verify coordinates against independent evidence. A zero score means the tool detected no scored metadata risks. Visible details such as street signs or faces can still reveal private information.

Analyze only images you have permission to inspect. Review exported reports for sensitive details before sharing them.

## Author

Chaitanya Vishe

# Photo Locator - OSINT Image Forensics and Geolocation Tool

Mini-project for the OSINT course (Experiment 4: reverse image analysis and geolocation, with EXIF data from Experiment 5).

Upload photos and the tool will:

- extract EXIF metadata (camera, software, capture time, serial numbers, owner)
- convert embedded GPS data to coordinates and plot them on an interactive map
- optionally look up the street address (OpenStreetMap Nominatim)
- calculate SHA-256 and MD5 hashes for evidence integrity
- score how much private information each photo leaks, with plain-language findings
- flag editing-software tags and photos whose metadata was stripped
- link to reverse image search engines and list visual clues for photos with no GPS
- export JSON and CSV reports

## One codebase, same results on Windows and Linux

The tool uses only Python, Flask and Pillow. It runs no shell commands and uses no OS-specific paths, so the same photo produces identical JSON and CSV on both systems.

## Run on Windows

1. Install Python 3.9 or newer from python.org and tick "Add python.exe to PATH".
2. Double-click `setup_windows.bat` (first time only). It also repairs a broken `.venv` folder.
3. Double-click `run_windows.bat`. The browser opens at http://127.0.0.1:5000.

## Run on Ubuntu / Linux

```bash
sudo apt install python3 python3-venv python3-pip   # first time only
bash setup_linux.sh                                  # first time only
bash run_linux.sh
```

Do not copy a `.venv` folder between Windows and Linux: a virtual environment only works on the system that created it. Delete it and run the setup script again.

## Command-line mode (both systems)

Activate the environment first (`.venv\Scripts\activate` on Windows, `. .venv/bin/activate` on Linux), then:

```
python cli.py samples --json report.json --csv report.csv
python cli.py photo.jpg folder_of_photos --geocode
```

## Proving the results match on both systems

Run the same command on each machine using the shipped `samples` folder, then compare the file hashes:

```
python cli.py samples --json report.json
Windows:  certutil -hashfile report.json SHA256
Linux:    sha256sum report.json
```

The two hashes should be identical. Use the shipped sample images rather than regenerating them with `make_samples.py`, because JPEG encoding can differ slightly between Pillow versions.

## Limits

- Messaging apps and social networks remove metadata, so many shared photos have no GPS.
- EXIF data can be edited or faked. GPS metadata is a lead to verify, not proof.
- The map and the address lookup need an internet connection. Everything else works offline.
- Use the tool only on photos you own or have permission to analyze.

## Files

| File | Purpose |
|---|---|
| `analyzer.py` | EXIF/GPS extraction, hashing, privacy scoring, geocoding |
| `app.py` | Flask web interface |
| `cli.py` | Command-line interface |
| `templates/` | Upload page and report page |
| `make_samples.py` | Creates demo images |
| `samples/` | Three demo images (two with GPS, one without metadata) |

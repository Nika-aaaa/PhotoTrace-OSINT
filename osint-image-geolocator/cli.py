"""
cli.py - command-line version of the OSINT Image Forensics & Geolocation Tool.

Examples
  python cli.py samples                         (analyze a folder)
  python cli.py photo1.jpg photo2.png --json out.json --csv out.csv
  python cli.py samples --geocode               (adds street address, needs internet)

Output is ASCII-only so it prints identically in Windows CMD/PowerShell and
Linux terminals.
"""
import argparse
import csv
import sys
from pathlib import Path

from analyzer import (
    CSV_COLUMNS,
    SUPPORTED_EXTENSIONS,
    add_addresses,
    analyze_image,
    export_rows,
    results_to_json,
)


def collect_files(paths):
    found = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            # sort on plain strings: Path ordering differs between Windows and Linux
            found.extend(
                sorted(
                    (f for f in p.rglob("*") if f.suffix.lower() in SUPPORTED_EXTENSIONS),
                    key=lambda f: (f.name.lower(), f.name),
                )
            )
        elif p.is_file():
            found.append(p)
        else:
            print(f"[!] Not found: {raw}", file=sys.stderr)
    return found


def main():
    parser = argparse.ArgumentParser(description="Extract EXIF/GPS intelligence from images.")
    parser.add_argument("paths", nargs="+", help="image files or folders")
    parser.add_argument("--json", metavar="FILE", help="write full results as JSON")
    parser.add_argument("--csv", metavar="FILE", help="write summary table as CSV")
    parser.add_argument("--geocode", action="store_true", help="look up street address online")
    args = parser.parse_args()

    files = collect_files(args.paths)
    if not files:
        print("No images found.")
        return 1

    results = [analyze_image(f.read_bytes(), f.name, with_thumbnail=False) for f in files]
    if args.geocode:
        add_addresses(results)

    print(f"\nAnalyzed {len(results)} image(s)\n" + "=" * 60)
    for r in results:
        print(f"\n{r['filename']}")
        if r["error"]:
            print(f"  ERROR: {r['error']}")
            continue
        dev = r["device"]
        device = " ".join(str(x) for x in (dev["make"], dev["model"]) if x) or "unknown"
        print(f"  Format/size : {r['format']} {r['width']}x{r['height']}, {r['size_bytes']} bytes")
        print(f"  SHA-256     : {r['sha256']}")
        print(f"  Device      : {device}")
        print(f"  Taken at    : {r['taken_at'] or 'not recorded'}")
        gps = r["gps"]
        if gps:
            print(f"  GPS         : {gps['latitude']}, {gps['longitude']}")
            print(f"  Map         : {gps['google_maps']}")
            if gps["address"]:
                print(f"  Address     : {gps['address']}")
        else:
            print("  GPS         : none")
        print(f"  Privacy risk: {r['privacy_level'].upper()} ({r['privacy_score']}/100)")
        for item in r["findings"]:
            print(f"    - [{item['level']}] {item['text']}")

    if args.json:
        Path(args.json).write_text(results_to_json(results), encoding="utf-8", newline="\n")
        print(f"\nJSON saved: {args.json}")
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(export_rows(results))
        print(f"CSV saved : {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
PARAMETERS = {
    "format": "csv", "starttime": "2025-01-01", "endtime": "2026-01-01",
    "minmagnitude": "4.5", "eventtype": "earthquake", "orderby": "time-asc",
}
URL = "https://earthquake.usgs.gov/fdsnws/event/1/query?" + urlencode(PARAMETERS)


def main():
    request = Request(URL, headers={"User-Agent": "EarthquakeExplorer/1.0"})
    with urlopen(request, timeout=120) as response:
        content = response.read()
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    if not {"time", "mag", "depth"}.issubset(reader.fieldnames or []):
        raise ValueError("USGS did not return the expected CSV columns.")
    row_count = sum(1 for _ in reader)
    if row_count == 0:
        raise ValueError("USGS returned an empty catalog.")
    folder = ROOT / "data"
    folder.mkdir(exist_ok=True)
    # Keep the source information with the exact file used for the results.
    metadata = {
        "source": "USGS Earthquake Catalog", "url": URL,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(content).hexdigest(), "rows": row_count,
        "scope": "Worldwide earthquakes in 2025, magnitude >= 4.5; year filtered again in the analysis.",
    }
    (folder / "usgs_2025_m45.csv").write_bytes(content)
    (folder / "source.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {row_count:,} records to {folder / 'usgs_2025_m45.csv'}")


if __name__ == "__main__":
    main()

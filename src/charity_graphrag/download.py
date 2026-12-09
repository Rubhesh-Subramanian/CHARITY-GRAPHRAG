"""Download the public register extract (Open Government Licence v3.0).

If the URLs change, copy the current JSON links from
https://register-of-charities.charitycommission.gov.uk/en/register/full-register-download
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import requests

BASE_URL = "https://ccewuksprdoneregsadata1.blob.core.windows.net/data/json"
FILES = [
    "publicextract.charity",
    "publicextract.charity_classification",
    "publicextract.charity_area_of_operation",
]


def download(dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    for name in FILES:
        url = f"{BASE_URL}/{name}.zip"
        print(f"Downloading {url} ...")
        resp = requests.get(url, timeout=300)
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            for member in zf.namelist():
                if member.endswith(".json"):
                    target = dest / Path(member).name
                    target.write_bytes(zf.read(member))
                    written.append(target)
    return written

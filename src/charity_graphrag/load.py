"""Load and join the register extract into one record per charity.

Privacy by design: trustee files are never loaded. The graph links charities
to causes, beneficiary groups and places, not to individual people.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

# Classification types used in the register: what the charity does, who it helps, how it operates
CLASS_TYPES = {"What": "causes", "Who": "beneficiaries", "How": "operations"}


@dataclass
class Charity:
    number: int
    name: str
    activities: str
    income: float | None
    causes: list[str] = field(default_factory=list)
    beneficiaries: list[str] = field(default_factory=list)
    operations: list[str] = field(default_factory=list)
    areas: list[str] = field(default_factory=list)

    def document(self) -> str:
        """Text used for retrieval."""
        parts = [self.name, self.activities, " ".join(self.causes), " ".join(self.beneficiaries),
                 " ".join(self.areas)]
        return " ".join(p for p in parts if p)


def _read_json(path: Path) -> list[dict]:
    # The extract files start with a UTF-8 byte-order mark
    with path.open(encoding="utf-8-sig") as f:
        return json.load(f)


def _find(data_dir: Path, stem: str) -> Path:
    matches = sorted(data_dir.glob(f"*{stem}.json"))
    if not matches:
        raise FileNotFoundError(f"No *{stem}.json in {data_dir}. Run `charity-rag download` first.")
    return matches[0]


def load_charities(data_dir: Path, limit: int | None = None) -> list[Charity]:
    """Return registered main charities (not linked subsidiaries) with classifications and areas."""
    rows = _read_json(_find(data_dir, "charity"))
    charities: dict[int, Charity] = {}
    for r in rows:
        if r.get("charity_registration_status") != "Registered":
            continue
        if r.get("linked_charity_number") not in (0, None):
            continue
        num = int(r["registered_charity_number"])
        charities[num] = Charity(
            number=num,
            name=(r.get("charity_name") or "").strip(),
            activities=(r.get("charity_activities") or "").strip(),
            income=r.get("latest_income"),
        )
        if limit and len(charities) >= limit:
            break

    classes: dict[int, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for r in _read_json(_find(data_dir, "charity_classification")):
        num = int(r["registered_charity_number"])
        if num in charities and r.get("linked_charity_number") in (0, None):
            attr = CLASS_TYPES.get(r.get("classification_type"))
            if attr:
                classes[num][attr].append(r["classification_description"].strip())

    areas: dict[int, list[str]] = defaultdict(list)
    for r in _read_json(_find(data_dir, "charity_area_of_operation")):
        num = int(r["registered_charity_number"])
        if num in charities and r.get("linked_charity_number") in (0, None):
            areas[num].append(r["geographic_area_description"].strip())

    for num, c in charities.items():
        for attr, values in classes[num].items():
            setattr(c, attr, sorted(set(values)))
        c.areas = sorted(set(areas[num]))
    return list(charities.values())

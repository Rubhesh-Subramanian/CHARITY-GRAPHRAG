"""Small synthetic register extract in the real file format (fictional charities)."""

import json

import pytest

CHARITIES = [
    (1000001, "Trent Young Carers Trust", "Support, respite breaks and advice for young carers aged 8-18.", 250000),
    (1000002, "Sherwood Food Share", "Redistributes surplus food to families facing food poverty.", 90000),
    (1000003, "Nottingham Carers Network", "Information and peer support groups for unpaid carers of all ages.", 400000),
    (1000004, "Leeds Youth Arts", "Free drama and music workshops for young people.", 60000),
    (1000005, "Castle Respite Care", "Short breaks and respite for families caring for a disabled child.", 120000),
]
CLASSIFICATIONS = {
    1000001: [("What", "The Prevention Or Relief Of Poverty"), ("Who", "Children/young People"),
              ("Who", "Carers"), ("How", "Provides Services")],
    1000002: [("What", "The Prevention Or Relief Of Poverty"), ("Who", "The General Public/mankind"),
              ("How", "Provides Services")],
    1000003: [("What", "Disability"), ("Who", "Carers"), ("How", "Provides Advocacy/advice/information")],
    1000004: [("What", "Arts/culture/heritage/science"), ("Who", "Children/young People")],
    1000005: [("What", "Disability"), ("Who", "Children/young People"), ("Who", "Carers"),
              ("How", "Provides Services")],
}
AREAS = {
    1000001: ["Nottingham City"], 1000002: ["Nottinghamshire"], 1000003: ["Nottingham City"],
    1000004: ["Leeds City"], 1000005: ["Nottingham City"],
}


@pytest.fixture
def data_dir(tmp_path):
    charity = [
        {"registered_charity_number": n, "linked_charity_number": 0, "charity_name": name,
         "charity_registration_status": "Registered", "charity_activities": act, "latest_income": inc}
        for n, name, act, inc in CHARITIES
    ]
    # A removed charity and a linked subsidiary that must be filtered out
    charity.append({"registered_charity_number": 1000009, "linked_charity_number": 0,
                    "charity_name": "Removed Charity", "charity_registration_status": "Removed",
                    "charity_activities": "carers", "latest_income": 1})
    charity.append({"registered_charity_number": 1000001, "linked_charity_number": 1,
                    "charity_name": "Subsidiary", "charity_registration_status": "Registered",
                    "charity_activities": "", "latest_income": None})
    classification = [
        {"registered_charity_number": n, "linked_charity_number": 0,
         "classification_type": t, "classification_description": d}
        for n, rows in CLASSIFICATIONS.items() for t, d in rows
    ]
    areas = [
        {"registered_charity_number": n, "linked_charity_number": 0, "geographic_area_description": a}
        for n, rows in AREAS.items() for a in rows
    ]
    for name, rows in [("charity", charity), ("charity_classification", classification),
                       ("charity_area_of_operation", areas)]:
        # Real files carry a UTF-8 BOM
        (tmp_path / f"publicextract.{name}.json").write_text(json.dumps(rows), encoding="utf-8-sig")
    return tmp_path

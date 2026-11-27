"""Generate a SYNTHETIC sample dataset so the project runs end to end offline.

IMPORTANT: these numbers are random and are NOT official statistics. They only mimic
the *shape* of a quarterly labour-force survey. Replace them with real published data
(see docs/RUN_GUIDE.md, section "Use real data") before drawing any conclusions.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

REGIONS = {
    "Riyadh": 0.28, "Makkah": 0.24, "Eastern Province": 0.15, "Madinah": 0.06,
    "Asir": 0.07, "Qassim": 0.04, "Jazan": 0.04, "Tabuk": 0.03, "Hail": 0.02,
    "Najran": 0.02, "Al-Jouf": 0.02, "Al-Bahah": 0.01, "Northern Borders": 0.01,
}
SECTORS = [
    "Wholesale and Retail Trade", "Construction", "Manufacturing", "Education",
    "Health and Social Work", "Public Administration", "Accommodation and Food Services",
    "Transport and Storage", "Information and Communication", "Financial and Insurance",
    "Professional and Technical Services", "Other Services",
]
# (nationality, gender) -> (base labour force at start, base unemployment rate %, quarterly drift in pp)
GROUPS = {
    ("Saudi", "Male"): (2_900_000, 7.5, -0.05),
    ("Saudi", "Female"): (1_300_000, 20.0, -0.25),
    ("Non-Saudi", "Male"): (8_800_000, 1.6, -0.01),
    ("Non-Saudi", "Female"): (900_000, 4.5, -0.03),
}


def quarters(start_year: int = 2019, end_year: int = 2025):
    return [(y, q) for y in range(start_year, end_year + 1) for q in range(1, 5)]


def generate(out_dir: Path | None = None, seed: int = 42, with_errors: bool = False) -> Path:
    """Write unemployment.csv, employment_by_sector.csv and source.json to out_dir."""
    out_dir = Path(out_dir or config.RAW_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    region_names = list(REGIONS)
    weights = np.array([REGIONS[r] for r in region_names])
    weights = weights / weights.sum()
    region_offset = {r: rng.normal(0, 1.2) for r in region_names}

    rows = []
    for t, (year, quarter) in enumerate(quarters()):
        for (nat, gen), (base_lf, base_rate, drift) in GROUPS.items():
            growth = (1.012) ** (t / 4)
            seasonal = 1 + 0.01 * np.sin(2 * np.pi * quarter / 4)
            for region, w in zip(region_names, weights):
                lf = base_lf * growth * seasonal * w * rng.normal(1, 0.01)
                offset = region_offset[region] if nat == "Saudi" else region_offset[region] * 0.2
                rate = max(0.3, base_rate + drift * t + offset + rng.normal(0, 0.3))
                labor_force = int(round(lf))
                unemployed = int(round(labor_force * rate / 100))
                rows.append((year, quarter, region, nat, gen, labor_force, unemployed))
    unemployment = pd.DataFrame(
        rows, columns=["year", "quarter", "region", "nationality", "gender", "labor_force", "unemployed"]
    )

    base_share = rng.dirichlet(np.ones(len(SECTORS)) * 4)
    srows = []
    for t, (year, quarter) in enumerate(quarters()):
        for nat, total in (("Saudi", 3_300_000), ("Non-Saudi", 9_300_000)):
            growth = (1.015 if nat == "Saudi" else 1.006) ** (t / 4)
            shares = base_share * rng.normal(1, 0.03, len(SECTORS))
            shares = shares / shares.sum()
            if nat == "Non-Saudi":  # different mix, e.g. more construction and trade
                shares = shares[::-1] / shares.sum()
            for sector, s in zip(SECTORS, shares):
                srows.append((year, quarter, sector, nat, int(round(total * growth * s))))
    sector_df = pd.DataFrame(srows, columns=["year", "quarter", "sector", "nationality", "employed"])

    if with_errors:  # deliberately dirty rows to demonstrate the data-quality step
        bad = unemployment.iloc[[0, 1, 2, 3]].copy()
        bad.loc[bad.index[0], "unemployed"] = bad.loc[bad.index[0], "labor_force"] + 500   # unemployed > labor force
        bad.loc[bad.index[1], "labor_force"] = -10                                          # negative value
        bad.loc[bad.index[2], "nationality"] = "Martian"                                    # invalid category
        bad.loc[bad.index[3], "quarter"] = 7                                                # impossible quarter
        dup = unemployment.iloc[[10]].copy()                                                # duplicate key
        unemployment = pd.concat([unemployment, bad, dup], ignore_index=True)

    unemployment.to_csv(out_dir / config.UNEMPLOYMENT_FILE, index=False)
    sector_df.to_csv(out_dir / config.SECTOR_FILE, index=False)
    (out_dir / config.SOURCE_FILE).write_text(
        json.dumps(
            {
                "source": "SYNTHETIC SAMPLE DATA (randomly generated, not official statistics)",
                "is_synthetic": True,
            },
            indent=2,
        )
    )
    return out_dir

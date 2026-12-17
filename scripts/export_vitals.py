#!/usr/bin/env python
"""Write the latest vital per visit and concept to a CSV.

Run on the bridge machine:

    python scripts/export_vitals.py vitals.csv
"""

import csv
import sys
from pathlib import Path

from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import get_vital_signs_concept_ids  # noqa: E402
from app.database import engine  # noqa: E402
from app.sql.vitals_targeted_sql import get_latest_vitals_sql  # noqa: E402

COLUMNS = [
    "visit_uuid",
    "obs_id",
    "obs_datetime",
    "concept_id",
    "value_numeric",
    "value_text",
    "value_coded",
    "value_coded_name",
    "comments",
]


def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/export_vitals.py vitals.csv", flush=True)
        raise SystemExit(1)

    concept_ids = get_vital_signs_concept_ids()
    if not concept_ids:
        print("No vital sign concept ids configured.", flush=True)
        raise SystemExit(1)

    output = Path(sys.argv[1])
    print(f"Exporting this month's latest vitals to {output}.", flush=True)
    count = 0
    with engine.connect().execution_options(stream_results=True) as connection:
        result = connection.execution_options(yield_per=1000).execute(
            text(get_latest_vitals_sql(concept_ids)),
        )
        with output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(COLUMNS)
            for row in result:
                writer.writerow(
                    [
                        row.visit_uuid,
                        row.obs_id,
                        row.obs_datetime,
                        row.concept_id,
                        row.value_numeric,
                        row.value_text,
                        row.value_coded,
                        row.value_coded_name,
                        row.comments,
                    ],
                )
                count += 1
                if count % 5000 == 0:
                    print(f"Wrote {count} rows.", flush=True)
    print(f"Wrote {count} rows to {output}.", flush=True)


if __name__ == "__main__":
    main()

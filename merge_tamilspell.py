
import csv
from pathlib import Path

# --------------------------------
# 1. PATH CONFIGURATION
# --------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = (
    BASE_DIR / "dataset" / "deduplicated" / "tamilspell"
)

OUTPUT_DIR = BASE_DIR / "dataset" / "master"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "tamilspell_master.csv"

# --------------------------------
# 2. INPUT FILES
# --------------------------------

files = [
    "isolated_errors.csv",
    "rwe_nwe.csv",
    "rwe_se.csv",
    "se_nwe.csv",
    "se_rwe_nwe.csv"
]

headers = [
    "incorrect_sentence",
    "correct_sentence",
    "error_category_id",
    "annotation"
]

total_records = 0

# --------------------------------
# 3. MERGE DATASETS
# --------------------------------

with open(
    OUTPUT_FILE,
    "w",
    encoding="utf-8-sig",
    newline=""
) as output:

    writer = csv.writer(output)

    # Write header only once
    writer.writerow(headers)

    for filename in files:

        input_path = INPUT_DIR / filename

        print(f"\nMerging: {filename}", flush=True)

        if not input_path.exists():
            print("File not found:", filename)
            continue

        file_count = 0

        with open(
            input_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as source:

            reader = csv.DictReader(source)

            if reader.fieldnames != headers:
                print("Column mismatch:", reader.fieldnames)
                continue

            for row in reader:

                writer.writerow([
                    row["incorrect_sentence"],
                    row["correct_sentence"],
                    row["error_category_id"],
                    row["annotation"]
                ])

                file_count += 1
                total_records += 1

                if file_count % 100000 == 0:
                    print(
                        f"  Merged {file_count:,} records",
                        flush=True
                    )

        print(
            f"Completed {filename}: {file_count:,} records",
            flush=True
        )

# --------------------------------
# 4. FINAL RESULTS
# --------------------------------

print("\n================================")
print("TAMILSPELL MERGING COMPLETED!")
print("================================")

print("Total records:", f"{total_records:,}")
print("Master dataset:", OUTPUT_FILE)

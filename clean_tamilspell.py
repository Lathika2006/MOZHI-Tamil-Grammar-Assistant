
import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "dataset" / "processed" / "tamilspell"

REPORT_DIR = BASE_DIR / "dataset" / "validation"

OUTPUT_DIR = BASE_DIR / "dataset" / "cleaned" / "tamilspell"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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

summary = []

for filename in files:

    input_path = DATA_DIR / filename

    output_path = OUTPUT_DIR / filename

    incomplete_path = REPORT_DIR / (
        filename.replace(".csv", "_incomplete.csv")
    )

    total = 0
    complete = 0
    incomplete = 0

    with open(
        input_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as source, open(
        output_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as clean_file, open(
        incomplete_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as incomplete_file:

        reader = csv.DictReader(source)

        clean_writer = csv.DictWriter(
            clean_file,
            fieldnames=headers
        )

        incomplete_writer = csv.DictWriter(
            incomplete_file,
            fieldnames=headers
        )

        clean_writer.writeheader()
        incomplete_writer.writeheader()

        for row in reader:

            total += 1

            incorrect = (
                row.get("incorrect_sentence") or ""
            ).strip()

            correct = (
                row.get("correct_sentence") or ""
            ).strip()

            if incorrect and correct:

                clean_writer.writerow(row)
                complete += 1

            else:

                incomplete_writer.writerow(row)
                incomplete += 1

    summary.append({
        "filename": filename,
        "total_records": total,
        "complete_records": complete,
        "incomplete_records": incomplete
    })

    print(f"\n{filename}")
    print("Total:", total)
    print("Complete:", complete)
    print("Incomplete:", incomplete)

# Save cleaning summary

summary_path = REPORT_DIR / "cleaning_summary.csv"

with open(
    summary_path,
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "filename",
            "total_records",
            "complete_records",
            "incomplete_records"
        ]
    )

    writer.writeheader()
    writer.writerows(summary)

print("\nCleaning completed!")
print("Cleaned files:", OUTPUT_DIR)
print("Summary:", summary_path)

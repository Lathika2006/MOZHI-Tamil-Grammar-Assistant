
import csv
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Input and output folders
RAW_DIR = BASE_DIR / "dataset" / "raw" / "tamilspell"
PROCESSED_DIR = BASE_DIR / "dataset" / "processed" / "tamilspell"

# Create output folder if it doesn't exist
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# TXT filename : CSV filename
files = {
    "ISOLATED ERRORS.txt": "isolated_errors.csv",
    "RWE+NWE.txt": "rwe_nwe.csv",
    "RWE+SE.txt": "rwe_se.csv",
    "SE+NWE.txt": "se_nwe.csv",
    "SE+RWE+NWE.txt": "se_rwe_nwe.csv"
}

# CSV column names
headers = [
    "incorrect_sentence",
    "correct_sentence",
    "error_category_id",
    "annotation"
]

for txt_file, csv_file in files.items():

    input_path = RAW_DIR / txt_file
    output_path = PROCESSED_DIR / csv_file

    records = []
    invalid_rows = []

    # Read TXT file
    with open(input_path, "r", encoding="utf-8-sig") as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            # Separate columns using TAB
            row = next(csv.reader([line], delimiter="\t"))

            row = [value.strip() for value in row]

            if len(row) != 4:
                invalid_rows.append((line_number, line.rstrip()))
                continue

            records.append(row)

    # Stop if any rows have an unexpected format
    if invalid_rows:
        print(f"\nERROR in {txt_file}")
        for number, content in invalid_rows[:10]:
            print(f"Line {number}: {content}")
        print(f"Total invalid rows: {len(invalid_rows)}")
        continue

    # Write CSV file
    with open(output_path, "w", newline="", encoding="utf-8-sig") as file:

        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(records)

    print(f"Converted: {txt_file}")
    print(f"Total records: {len(records)}")
    print(f"Saved to: {output_path}\n")

print("TamilSpell preprocessing completed!")

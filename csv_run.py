import csv
import os
import subprocess
import glob
from datetime import datetime

# --- CONFIG ---
FOLDER = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DELIMITER = ";"

# Expected field counts per row type (from working July file)
ROW_FIELDS = {
    "KIR": 34,
    "KPR": 28,
}
HEADER_FIELDS = 13  # Glava / first row
# --------------

def fix_csv(input_path, output_path):
    with open(input_path, newline='', encoding='utf-8-sig') as infile:
        sample = infile.read(2048)
        infile.seek(0)
        if not sample.strip():
            with open(output_path, 'w', newline='', encoding='utf-8') as outfile:
                pass
            return 0

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=',;\t')
        except csv.Error:
            # Short files sometimes fail Sniffer even when the delimiter is obvious.
            delimiter = max((",",";","\t"), key=sample.count)
            dialect = type(
                "FallbackDialect",
                (csv.Dialect,),
                {
                    "delimiter": delimiter,
                    "quotechar": '"',
                    "doublequote": True,
                    "skipinitialspace": False,
                    "lineterminator": "\r\n",
                    "quoting": csv.QUOTE_MINIMAL,
                },
            )
        reader = csv.reader(infile, dialect)

        rows = []
        for i, row in enumerate(reader):
            if i == 0:
                expected = HEADER_FIELDS
            else:
                row_type = row[0].strip().upper() if row else ""
                expected = ROW_FIELDS.get(row_type, len(row))

            trimmed = row[:expected]
            while len(trimmed) < expected:
                trimmed.append("")

            # Normalize TRUE/FALSE → true/false
            # Zero-pad OBDOBJE field (col index 2) to 4 digits
            if len(trimmed) > 2 and trimmed[2].isdigit():
                trimmed[2] = trimmed[2].zfill(4)

            # Fix decimal commas → dots in numeric fields
            trimmed = [v.replace(",", ".") if v.replace(",", "").replace(".", "").replace("-", "").isdigit() else v for v in trimmed]

            trimmed = [
                v.lower() if v.upper() in ("TRUE", "FALSE") else v
                for v in trimmed
            ]
            rows.append(trimmed)

    with open(output_path, 'w', newline='', encoding='utf-8') as outfile:
        writer = csv.writer(outfile, delimiter=OUTPUT_DELIMITER)
        writer.writerows(rows)

    return len(rows)


import sys

def main():
    if len(sys.argv) > 1:
        csv_files = [p for arg in sys.argv[1:] for p in glob.glob(arg)]
    else:
        csv_files = glob.glob(os.path.join(FOLDER, "*.csv"))
        if not csv_files:
            csv_files = glob.glob(os.path.join(FOLDER, "input", "evidence-2026-07-full*.csv")) or glob.glob(os.path.join(FOLDER, "input", "*.csv"))

    timestamp_suffix = datetime.now().strftime("%Y%m%d-%H%M%S")
    output_folder = os.path.join(FOLDER, "output")

    if not csv_files:
        print("❌ No CSV files found.")
        return

    os.makedirs(output_folder, exist_ok=True)

    for input_path in csv_files:
        filename = os.path.basename(input_path)
        name, _ = os.path.splitext(filename)
        fixed_csv_path = os.path.join(FOLDER, f"{name}-fixed.csv")
        zip_path = os.path.join(output_folder, f"{name}-fixed-{timestamp_suffix}.zip")

        try:
            rows = fix_csv(input_path, fixed_csv_path)
            print(f"✅ {filename} → {rows} rows fixed")

            # Use cwd so zip contains only filename, no folder paths
            result = subprocess.run(
                ["zip", "-X", "-j", zip_path, fixed_csv_path],
                cwd=FOLDER, capture_output=True, text=True
            )

            if result.returncode == 0:
                os.remove(fixed_csv_path)
                print(f"📦 Zipped → {os.path.basename(zip_path)}")
            else:
                print(f"❌ Zip failed for {filename}: {result.stderr}")

        except Exception as e:
            print(f"⚠️  Skipped {filename}: {e}")


if __name__ == "__main__":
    main()

# Evidence CSV CLI

`csv_run.py` fixes CSV files produced for eDavki evidence import and packages each fixed CSV into a ZIP file ready for upload.

## Workflow

### 1. Fill in the Excel template

The first step is to fill in the Excel template for your money records:

`https://docs.google.com/spreadsheets/d/1RqBipIN94XhqtrkZsD1KltLwgahpRLjm/edit?usp=sharing&ouid=112377855577126361608&rtpof=true&sd=true`

After you finish editing the Excel file:

1. Download it from Google Sheets.
2. Import it into the eDavki CSV converter:

`https://edavki.durs.si/edavkiportal/OpenPortal/commonPages/documents/New_CSV_Prevajalnik.aspx`

3. The converter will generate a CSV file.

That CSV is then processed by this CLI.

### 2. Process the CSV with this CLI

Place the exported CSV file in the same folder as `csv_run.py`, then run:

```bash
python3 csv_run.py
```

If you have multiple CSV files in the folder, the script will process all of them in one run.

### 3. Import into eDavki

After the script finishes, open eDavki and import the generated ZIP file from the `output/` folder:

`Dokumenti -> Uvoz -> Uvoz evidenc -> Tip datoteke: CSV`

Upload the ZIP file created by the script.

## What the CLI does

For every `*.csv` file in the current script folder, `csv_run.py`:

1. Detects the input delimiter automatically.
2. Trims or pads rows to the expected eDavki field count.
3. Zero-pads the `OBDOBJE` field to 4 digits when possible.
4. Normalizes `TRUE` and `FALSE` to lowercase `true` and `false`.
5. Converts decimal commas to decimal dots in numeric values.
6. Writes a fixed CSV temporarily.
7. Packs the fixed CSV into a timestamped ZIP file inside `output/`.
8. Removes the temporary `-fixed.csv` file after successful ZIP creation.

Example output file:

```text
output/february-2026-evidence-fixed-20260410-093000.zip
```

## CLI output

Successful processing prints lines like:

```text
✅ february-2026-evidence.csv → 123 rows fixed
📦 Zipped → february-2026-evidence-fixed-20260410-093000.zip
```

If no CSV files are found:

```text
❌ No CSV files found.
```

If ZIP creation fails or a file cannot be processed, the script prints an error and continues with the next file.

## Requirements

- Python 3
- `zip` command available in your shell

## Notes

- Input CSV files must be in the same directory as `csv_run.py`.
- ZIP files are written to the `output/` folder.
- The script does not modify the original CSV files.

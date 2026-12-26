# DDV-Evidenci

Prepare monthly Slovenian KIR and KPR registers for an **atipični zavezanec**. The project generates a CSV or an empty XML filing and packages it in a ZIP for manual eDavki import.

## Prepare a month in Codex

Open this project in Codex and enter `$ddv-evidenci Prepare DDV-Evidenci for YYYY-MM`. Paste your invoice details and review the preview. After confirmation, the skill saves the filing and its ZIP in a new run directory under `output/`.

The skill supports ordinary EU B2B service sales, EU reverse-charge service purchases including qualifying Booking.com and Airbnb fees, and empty months. See the [skill instructions](.agents/skills/ddv-evidenci/SKILL.md) and [input contract and FURS field mapping](.agents/skills/ddv-evidenci/references/export.md).

In eDavki, select **Dokumenti → Uvoz → Uvoz evidenc**, choose the period and the matching file type (**XML** for an empty XML filing or **CSV** for a CSV filing), upload the ZIP, and check its processing status. [FURS submission instructions](https://edavki.durs.si/EdavkiPortal/OpenPortal/CommonPages/Opdynp/PageD.aspx?category=kirkpr)

## Process an existing CSV

For a workbook prepared with the [official FURS Excel template](https://edavki.durs.si/EDavkiPortal/OpenPortal/CommonPages/Opdynp/PageD.aspx?category=prevajalnik_evidenci_ddv), run it through the FURS converter first. Put the resulting CSV in the project root and run `python3 csv_run.py` to normalize the CSV and create a ZIP under `output/`. This legacy workflow uses the system `zip` command.

## Development

The skill exporter and tests use Python 3.10+ and the standard library.

```sh
python3 -m unittest discover -s .agents/skills/ddv-evidenci/tests -v
```

Keep invoices, filing inputs, old working notes, and generated submissions in the local `input/`, `archive/`, or `output/` folders. Git ignores those directories. The test data is synthetic and included in the test source.

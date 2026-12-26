import copy
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


EXPORTER = Path(__file__).resolve().parents[1] / "scripts" / "export.py"
SALE = {
    "type": "eu_service_sale", "number": "PR-003/2025", "invoice_date": "2025-07-10",
    "posting_date": "2025-07-10", "name": "TextPlus KG", "address": "Wien",
    "vat_id": "ATU98765432", "net_eur": "700",
}
PURCHASE = {
    "type": "eu_service_purchase", "number": "AD-AT-2025/077", "invoice_date": "2025-07-12",
    "posting_date": "2025-07-12", "receipt_date": "2025-07-12",
    "name": "Medien GmbH", "address": "Wien", "vat_id": "ATU99999999", "net_eur": "200",
    "supplier_vat_eur": "0", "sme_exempt": False, "rate": "22",
}
FILING = {
    "month": "2025-07", "taxpayer_id": "SI12345678", "ordinary_on_time": True,
    "entries": [SALE, PURCHASE],
}


class ExportTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.destination = Path(temporary.name) / "output"

    def run_exporter(self, payload, *args):
        return subprocess.run(
            [sys.executable, str(EXPORTER), "--out-dir", str(self.destination), *args],
            input=json.dumps(payload, ensure_ascii=False), text=True, capture_output=True,
        )

    def preview(self, payload):
        result = self.run_exporter(payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def write(self, payload, preview):
        result = self.run_exporter(payload, "--write", preview["preview_token"])
        self.assertEqual(result.returncode, 0, result.stderr)
        paths = {key: Path(path) for key, path in json.loads(result.stdout).items()}
        csv_bytes = paths["csv"].read_bytes()
        with ZipFile(paths["zip"]) as archive:
            self.assertEqual(archive.namelist(), [paths["csv"].name])
            self.assertEqual(archive.read(paths["csv"].name), csv_bytes)
        self.assertFalse(csv_bytes.startswith(b"\xef\xbb\xbf"))
        self.assertTrue(csv_bytes.endswith(b"\r\n"))
        return paths, list(csv.reader(io.StringIO(csv_bytes.decode(), newline=""), delimiter=";"))

    def test_examples_from_furs_atypical_taxpayer_guidance(self):
        preview = self.preview(FILING)
        self.assertFalse(self.destination.exists())
        self.assertEqual(preview["eu_service_sales_eur"], "700.00")
        self.assertEqual(preview["eu_service_purchases_eur"], "200.00")
        self.assertEqual(preview["self_assessed_vat_eur"], "44.00")
        self.assertEqual((preview["kir_rows"], preview["kpr_rows"]), (2, 1))
        _, rows = self.write(FILING, preview)
        header = "12345678;;;2025-07-01;2025-07-31;true;true;false;false;;false;false;".split(";")
        kir_sale = [
            "KIR", "1", "0707", "2025-07-10", "PR-003/2025", "2025-07-10",
            "TextPlus KG, Wien", "AT", "U98765432", "", "", "", "700.00",
            *([""] * 18), "1", "", "",
        ]
        kir_purchase = [
            "KIR", "2", "0707", "2025-07-12", "AD-AT-2025/077", "2025-07-12",
            "Medien GmbH, Wien", "AT", "U99999999", *([""] * 11), "44.00",
            *([""] * 10), "1", "", "",
        ]
        kpr_purchase = [
            "KPR", "1", "0707", "2025-07-12", "AD-AT-2025/077", "2025-07-12",
            "2025-07-12", "Medien GmbH, Wien", "AT", "U99999999", "", "", "", "200.00",
            "", "", "", "", "", "44.00", "", "", "", "", "", "1", "", "",
        ]
        self.assertEqual(rows, [header, kir_sale, kir_purchase, kpr_purchase])
        self.assertEqual([len(row) for row in rows], [13, 34, 34, 28])

    def test_one_register_and_empty_month(self):
        for entries, confirmed_empty, flags, row_count in (
            ([SALE], False, ["true", "false"], 2),
            ([PURCHASE], False, ["true", "true"], 3),
            ([], True, ["false", "false"], 1),
        ):
            with self.subTest(entries=entries):
                payload = dict(FILING, entries=entries, confirm_empty=confirmed_empty)
                _, rows = self.write(payload, self.preview(payload))
                self.assertEqual(rows[0][5:7], flags)
                self.assertEqual(len(rows), row_count)

    def test_period_padding_leap_year_and_csv_escaping(self):
        jan = dict(FILING, month="2026-01", entries=[
            dict(SALE, number="00007", name='Žiga; "Services"', vat_id="EL123456789",
                 invoice_date="2026-01-03", posting_date="2026-01-04")
        ])
        _, rows = self.write(jan, self.preview(jan))
        self.assertEqual(rows[1][2], "0101")
        self.assertEqual(rows[1][4], "00007")
        self.assertEqual(rows[1][6:9], ['Žiga; "Services", Wien', "EL", "123456789"])
        february = dict(FILING, month="2028-02", entries=[], confirm_empty=True)
        # Import with a fixed date so this check works before and after the fixture's month.
        sys.path.insert(0, str(EXPORTER.parent))
        self.addCleanup(sys.path.remove, str(EXPORTER.parent))
        from datetime import date
        from export import read_filing

        _, start, end, _ = read_filing(february, date(2028, 3, 1))
        self.assertEqual((str(start), str(end)), ("2028-02-01", "2028-02-29"))

    def test_rounding_and_reduced_rate_columns(self):
        purchases = [
            dict(PURCHASE, number="009", rate="9.5", net_eur="1,00"),
            dict(PURCHASE, number="010", rate="5", net_eur="0.10"),
        ]
        payload = dict(FILING, entries=purchases)
        preview = self.preview(payload)
        self.assertEqual(preview["self_assessed_vat_eur"], "0.11")
        _, rows = self.write(payload, preview)
        self.assertEqual((rows[1][22], rows[2][24]), ("0.10", "0.01"))
        self.assertEqual((rows[3][19], rows[4][19]), ("0.10", "0.01"))

    def test_rejects_bad_inputs_without_output(self):
        invalid_entries = (
            (dict(SALE, invoice_date="2025-07-32"), "invoice_date"),
            (dict(SALE, posting_date="2099-01-01"), "future"),
            (dict(SALE, vat_id="DE12X456789"), "vat_id"),
            (dict(SALE, net_eur="1,200.20"), "net_eur"),
            (dict(SALE, type="credit_note"), "type"),
            (dict(SALE, invoice_date="2025-06-30"), "outside the reporting month"),
            (dict(PURCHASE, rate="20"), "rate"),
            (dict(PURCHASE, supplier_vat_eur="22"), "supplier-charged VAT"),
            (dict(PURCHASE, sme_exempt=True), "SME exemption"),
        )
        invalid_filings = [
            *( (dict(FILING, entries=[row]), error) for row, error in invalid_entries ),
            (dict(FILING, entries=[SALE, dict(SALE, vat_id="DE123456789")]), "duplicate"),
            (dict(FILING, ordinary_on_time=False), "on-time"),
            (dict(FILING, entries=[]), "no reportable transactions"),
        ]
        for payload, message in invalid_filings:
            with self.subTest(message=message):
                result = self.run_exporter(payload, "--write", "invalid")
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertFalse(self.destination.exists())

    def test_confirmation_token_and_rerun(self):
        june_document = dict(SALE, invoice_date="2025-06-30", confirm_period=True)
        payload = dict(FILING, entries=[june_document])
        preview = self.preview(payload)
        changed = dict(payload, entries=[dict(june_document, net_eur="701")])
        result = self.run_exporter(changed, "--write", preview["preview_token"])
        self.assertIn("input changed after preview", result.stderr)
        self.assertFalse(self.destination.exists())
        first, _ = self.write(payload, preview)
        second, _ = self.write(payload, preview)
        self.assertNotEqual(first["zip"], second["zip"])
        self.assertTrue(first["zip"].exists())

    def test_empty_xml_filing_and_format_confirmation(self):
        payload = dict(FILING, month="2026-11", entries=[], confirm_empty=True)
        invalid = self.run_exporter(FILING, "--format", "xml")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("only supported for empty filings", invalid.stderr)
        preview = self.run_exporter(payload, "--format", "xml")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        details = json.loads(preview.stdout)
        self.assertEqual(details["format"], "xml")
        mismatched = self.run_exporter(payload, "--write", details["preview_token"])
        self.assertEqual(mismatched.returncode, 2)
        self.assertFalse(self.destination.exists())

        result = self.run_exporter(payload, "--format", "xml", "--write", details["preview_token"])
        self.assertEqual(result.returncode, 0, result.stderr)
        paths = {key: Path(path) for key, path in json.loads(result.stdout).items()}
        data = paths["xml"].read_bytes()
        with ZipFile(paths["zip"]) as archive:
            self.assertEqual(archive.namelist(), [paths["xml"].name])
            self.assertEqual(archive.read(paths["xml"].name), data)
        root = ET.fromstring(data)
        self.assertEqual(root.tag, "{http://edavki.durs.si/Documents/Schemas/DDV_KIR_KPR_1.xsd}DDV_KIR_KPR")
        [header] = root
        self.assertTrue(header.tag.endswith("}Glava"))
        self.assertEqual(
            {element.tag.rsplit("}", 1)[-1]: element.text for element in header},
            {
                "TaxPayerID": "12345678", "OBDOBJE_OD": "2026-11-01", "OBDOBJE_DO": "2026-11-30",
                "KIR": "false", "KPR": "false", "VRACILO": "false", "ODBDELEZ": "false",
                "INSPOS": "false", "PREDLODO": "false",
            },
        )

    def test_different_suppliers_can_share_document_number(self):
        belgian_purchase = dict(PURCHASE, vat_id="BE0123456789")
        payload = dict(FILING, entries=[PURCHASE, belgian_purchase])
        _, rows = self.write(payload, self.preview(payload))
        self.assertEqual(rows[4][8:10], ["BE", "0123456789"])


if __name__ == "__main__":
    unittest.main()

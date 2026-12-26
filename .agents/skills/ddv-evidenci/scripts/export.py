#!/usr/bin/env python3
"""Build a monthly FURS filing and ZIP from confirmed atypical VAT entries."""

import argparse
import calendar
import csv
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile
from zoneinfo import ZoneInfo


SALE = "eu_service_sale"
PURCHASE = "eu_service_purchase"
CENT = Decimal("0.01")
AMOUNT_LIMIT = Decimal("5000000000")
KIR_VAT_FIELDS = {"22": "P18", "9.5": "P20", "5": "P22"}
KIR_FIELDS = (
    "TIP", "ZAPST", "OBDOBJE", "P2", "P3", "P4", "P5", "P6", "P6DS",
    *(f"P{number}" for number in range(7, 28)),
    "OPOMBA", "OBRAVNAVA", "OBDOBJE88", "DAVEK88",
)
KPR_FIELDS = (
    "TIP", "ZAPST", "OBDOBJE", "P2", "P3", "P4", "P5", "P6", "P7", "P7DS",
    *(f"P{number}" for number in range(8, 23)),
    "OBRAVNAVA", "OBDOBJE88", "DAVEK88",
)
VAT_ID_PATTERNS = {
    "AT": r"U[0-9]{8}",
    "BE": r"[01][0-9]{9}",
    "BG": r"[0-9]{9,10}",
    "CY": r"[0-9]{8}[A-Z]",
    "CZ": r"[0-9]{8,10}",
    "DE": r"[0-9]{9}",
    "DK": r"[0-9]{8}",
    "EE": r"[0-9]{9}",
    "EL": r"[0-9]{9}",
    "ES": r"(?:[A-Z][0-9]{7}[0-9A-Z]|[0-9]{8}[A-Z])",
    "FI": r"[0-9]{8}",
    "FR": r"[0-9A-HJ-NP-Z]{2}[0-9]{9}",
    "HR": r"[0-9]{11}",
    "HU": r"[0-9]{8}",
    "IE": r"(?:[0-9]{7}[A-Z]{1,2}|[0-9][A-Z+*][0-9]{5}[A-Z])",
    "IT": r"[0-9]{11}",
    "LT": r"(?:[0-9]{9}|[0-9]{12})",
    "LU": r"[0-9]{8}",
    "LV": r"[0-9]{11}",
    "MT": r"[0-9]{8}",
    "NL": r"[0-9]{9}B[0-9]{2}",
    "PL": r"[0-9]{10}",
    "PT": r"[0-9]{9}",
    "RO": r"[0-9]{2,10}",
    "SE": r"[0-9]{12}",
    "SK": r"[0-9]{10}",
}
ENTRY_FIELDS = {
    "type", "number", "invoice_date", "posting_date", "name", "address",
    "vat_id", "net_eur", "confirm_period",
}
PURCHASE_FIELDS = {"receipt_date", "rate", "supplier_vat_eur", "sme_exempt"}


@dataclass(frozen=True)
class Entry:
    kind: str
    number: str
    invoice_date: date
    posting_date: date
    party: str
    country: str
    vat_number: str
    net: Decimal
    receipt_date: date | None = None
    rate: str | None = None
    vat: Decimal = Decimal("0.00")


def object_with_fields(value, allowed):
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    extra = value.keys() - allowed
    if extra:
        raise ValueError(f"unknown or inapplicable fields: {', '.join(sorted(extra))}")
    return value


def boolean(value, field):
    if type(value) is not bool:
        raise ValueError(f"{field} must be true or false")
    return value


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    value = value.strip()
    if len(value) > 250 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{field} must fit in 250 characters with no control characters")
    return value


def document_date(value, field, today):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            pass
        else:
            if parsed > today:
                raise ValueError(f"{field} cannot be in the future")
            return parsed
    raise ValueError(f"{field} must be a valid YYYY-MM-DD date")


def money(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,10}(?:[.,][0-9]{1,2})?", value):
        raise ValueError(f"{field} must be a non-negative EUR string with up to two decimals")
    amount = Decimal(value.replace(",", "."))
    if amount >= AMOUNT_LIMIT:
        raise ValueError(f"{field} must be below 5000000000 EUR")
    return amount.quantize(CENT)


def parse_vat_id(value):
    vat_id = required_text(value, "vat_id").replace(" ", "").upper()
    country, number = vat_id[:2], vat_id[2:]
    pattern = VAT_ID_PATTERNS.get(country)
    if pattern is None or not re.fullmatch(pattern, number):
        raise ValueError("vat_id must match the format of an EU VAT ID outside Slovenia")
    return country, number


def parse_entry(raw, month, today):
    if not isinstance(raw, dict):
        raise ValueError("expected a JSON object")
    kind = raw.get("type")
    if kind not in (SALE, PURCHASE):
        raise ValueError(f"type must be {SALE} or {PURCHASE}")
    allowed_fields = ENTRY_FIELDS | PURCHASE_FIELDS if kind == PURCHASE else ENTRY_FIELDS
    object_with_fields(raw, allowed_fields)

    number = required_text(raw.get("number"), "number")
    invoice_date = document_date(raw.get("invoice_date"), "invoice_date", today)
    posting_date = document_date(raw.get("posting_date"), "posting_date", today)
    name = required_text(raw.get("name"), "name")
    address = required_text(raw.get("address"), "address")
    party = required_text(f"{name}, {address}", "combined counterparty name and address")
    country, vat_number = parse_vat_id(raw.get("vat_id"))
    net = money(raw.get("net_eur"), "net_eur")
    if net <= 0:
        raise ValueError("net_eur must be positive for a supported invoice")

    receipt_date = None
    rate = None
    vat = Decimal("0.00")
    dates = [invoice_date, posting_date]
    if kind == PURCHASE:
        receipt_date = document_date(raw.get("receipt_date"), "receipt_date", today)
        dates.append(receipt_date)
        if money(raw.get("supplier_vat_eur"), "supplier_vat_eur") != 0:
            raise ValueError("supplier-charged VAT needs review before export")
        if boolean(raw.get("sme_exempt"), "sme_exempt"):
            raise ValueError("a supplier using the cross-border SME exemption needs review")
        rate = raw.get("rate")
        if not isinstance(rate, str) or rate not in KIR_VAT_FIELDS:
            raise ValueError("rate must be the applicable Slovenian rate as a string: 22, 9.5 or 5")
        vat = (net * Decimal(rate) / 100).quantize(CENT, rounding=ROUND_HALF_UP)

    confirm_period = boolean(raw.get("confirm_period", False), "confirm_period")
    if any(value.isoformat()[:7] != month for value in dates) and not confirm_period:
        raise ValueError("a document date is outside the reporting month; confirm the period explicitly")
    return Entry(kind, number, invoice_date, posting_date, party, country, vat_number, net,
                 receipt_date, rate, vat)


def read_filing(payload, today):
    object_with_fields(payload, {"month", "taxpayer_id", "ordinary_on_time", "confirm_empty", "entries"})
    if not boolean(payload.get("ordinary_on_time"), "ordinary_on_time"):
        raise ValueError("only ordinary, on-time submissions are supported")
    month = payload.get("month")
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
        raise ValueError("month must be YYYY-MM")
    start = document_date(f"{month}-01", "reporting month start", today)
    if start < date(2025, 7, 1):
        raise ValueError("the first supported period is July 2025")
    end = start.replace(day=calendar.monthrange(start.year, start.month)[1])

    taxpayer = required_text(payload.get("taxpayer_id"), "taxpayer_id").upper()
    taxpayer = taxpayer.removeprefix("SI")
    if not re.fullmatch(r"[0-9]{8}", taxpayer) or taxpayer == "00000000":
        raise ValueError("taxpayer_id must be an eight-digit Slovenian tax number")
    raw_entries = payload.get("entries")
    if not isinstance(raw_entries, list):
        raise ValueError("entries must be an array")
    confirm_empty = boolean(payload.get("confirm_empty", False), "confirm_empty")
    if not raw_entries and not confirm_empty:
        raise ValueError("confirm explicitly that the month has no reportable transactions")

    entries = []
    seen = set()
    for index, raw in enumerate(raw_entries, 1):
        try:
            entry = parse_entry(raw, month, today)
        except ValueError as error:
            raise ValueError(f"Entry {index}: {error}") from error
        issuer = (entry.country, entry.vat_number) if entry.kind == PURCHASE else ("SI", taxpayer)
        identity = (issuer, entry.number.casefold())
        if identity in seen:
            raise ValueError(f"Entry {index}: duplicate document number for the same issuer")
        seen.add(identity)
        entries.append(entry)
    return taxpayer, start, end, entries


def build_registers(start, entries):
    period = f"{start.month:02d}" * 2
    kir, kpr = [], []
    for entry in entries:
        common = {
            "OBDOBJE": period,
            "P2": entry.posting_date.isoformat(),
            "P3": entry.number,
            "OBRAVNAVA": "1",
        }
        kir_row = {
            **common, "TIP": "KIR", "ZAPST": len(kir) + 1,
            "P4": entry.invoice_date.isoformat(), "P5": entry.party,
            "P6": entry.country, "P6DS": entry.vat_number,
        }
        if entry.kind == SALE:
            kir_row["P10"] = entry.net
        else:
            kir_row[KIR_VAT_FIELDS[entry.rate]] = entry.vat
            kpr.append({
                **common, "TIP": "KPR", "ZAPST": len(kpr) + 1,
                "P4": entry.receipt_date.isoformat(), "P5": entry.invoice_date.isoformat(),
                "P6": entry.party, "P7": entry.country, "P7DS": entry.vat_number,
                "P11": entry.net, "P17": entry.vat,
            })
        kir.append(kir_row)
    return kir, kpr


def render_csv(taxpayer, start, end, kir, kpr):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter=";", lineterminator="\r\n")
    writer.writerow([
        taxpayer, "", "", start.isoformat(), end.isoformat(), str(bool(kir)).lower(),
        str(bool(kpr)).lower(), "false", "false", "", "false", "false", "",
    ])
    for fields, rows in ((KIR_FIELDS, kir), (KPR_FIELDS, kpr)):
        writer.writerows([row.get(field, "") for field in fields] for row in rows)
    return stream.getvalue().encode("utf-8")


def render_empty_xml(taxpayer, start, end):
    namespace = "http://edavki.durs.si/Documents/Schemas/DDV_KIR_KPR_1.xsd"
    ET.register_namespace("", namespace)
    root = ET.Element(f"{{{namespace}}}DDV_KIR_KPR")
    header = ET.SubElement(root, f"{{{namespace}}}Glava")
    fields = {
        "TaxPayerID": taxpayer,
        "OBDOBJE_OD": start.isoformat(),
        "OBDOBJE_DO": end.isoformat(),
        "KIR": "false",
        "KPR": "false",
        "VRACILO": "false",
        "ODBDELEZ": "false",
        "INSPOS": "false",
        "PREDLODO": "false",
    }
    for field, value in fields.items():
        ET.SubElement(header, f"{{{namespace}}}{field}").text = value
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def make_preview(taxpayer, start, end, entries, kir_count, kpr_count, filing_bytes, filing_format):
    summary = {
        "format": filing_format,
        "from": start.isoformat(),
        "to": end.isoformat(),
        "taxpayer_last_four": taxpayer[-4:],
        "kir_rows": kir_count,
        "kpr_rows": kpr_count,
        "eu_service_sales_eur": str(sum((e.net for e in entries if e.kind == SALE), Decimal("0.00"))),
        "eu_service_purchases_eur": str(sum((e.net for e in entries if e.kind == PURCHASE), Decimal("0.00"))),
        "self_assessed_vat_eur": str(sum((e.vat for e in entries), Decimal("0.00"))),
        "entries": [
            {
                "type": entry.kind, "number": entry.number, "counterparty": entry.party,
                "vat_id": entry.country + entry.vat_number, "net_eur": str(entry.net),
                "invoice_date": entry.invoice_date.isoformat(),
                "posting_date": entry.posting_date.isoformat(),
                "receipt_date": entry.receipt_date.isoformat() if entry.receipt_date else None,
                "rate": entry.rate, "self_assessed_vat_eur": str(entry.vat),
            }
            for entry in entries
        ],
        "preview_token": hashlib.sha256(filing_bytes).hexdigest(),
    }
    return summary


def export_files(directory, month, filing_bytes, filing_format):
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    label = f"ddv-evidenci-{month}"
    run = Path(tempfile.mkdtemp(prefix=f"{label}-", dir=directory))
    filing_path = run / f"{label}.{filing_format}"
    zip_label = f"{label}-xml" if filing_format == "xml" else label
    zip_path = run / f"{zip_label}.zip"
    try:
        filing_path.write_bytes(filing_bytes)
        with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as archive:
            archive.write(filing_path, arcname=filing_path.name)
        with ZipFile(zip_path) as archive:
            if archive.namelist() != [filing_path.name] or archive.read(filing_path.name) != filing_bytes:
                raise OSError("the ZIP does not contain the generated filing")
    except BaseException:
        shutil.rmtree(run, ignore_errors=True)
        raise
    return {filing_format: str(filing_path), "zip": str(zip_path)}


def unique_json_object(members):
    result = {}
    for key, value in members:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("csv", "xml"), default="csv",
                        help="XML is supported for empty filings")
    parser.add_argument("--out-dir", type=Path, default=Path("output"))
    parser.add_argument("--write", metavar="PREVIEW_TOKEN", help="export the previously confirmed preview")
    args = parser.parse_args()
    try:
        today = datetime.now(ZoneInfo("Europe/Ljubljana")).date()
        payload = json.load(sys.stdin, object_pairs_hook=unique_json_object)
        taxpayer, start, end, entries = read_filing(payload, today)
        kir, kpr = build_registers(start, entries)
        if args.format == "xml":
            if entries:
                raise ValueError("XML export is only supported for empty filings")
            filing_bytes = render_empty_xml(taxpayer, start, end)
        else:
            filing_bytes = render_csv(taxpayer, start, end, kir, kpr)
        preview = make_preview(
            taxpayer, start, end, entries, len(kir), len(kpr), filing_bytes, args.format,
        )
        result = preview
        if args.write is not None:
            if args.write != preview["preview_token"]:
                raise ValueError("input changed after preview; preview it again before exporting")
            result = export_files(args.out_dir, payload["month"], filing_bytes, args.format)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, OSError) as error:
        print(f"DDV-Evidenci: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

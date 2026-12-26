# Monthly DDV-Evidenci exporter

## Collecting inputs

Use the invoice and the user's accounting dates. The selected month controls the reporting period. A date on the invoice alone does not determine the period. For a document whose issue, posting, or receipt date is outside the month, explain the difference and ask the user to confirm its inclusion. If the treatment, timing, atypical status, or on-time filing is uncertain, resolve it with the user before export. eDavki shows the applicable submission period and deadline.

Supported entries are ordinary EUR service invoices. For an EU B2B service sale, confirm the customer's EU VAT ID and that the customer is liable for VAT under reverse charge. For an EU service purchase, confirm that Slovenian reverse charge applies, the supplier charged no VAT, and the supplier is not applying the cross-border SME exemption in Slovenia. The invoice issuer's identity controls the treatment, including for Booking.com and Airbnb. Use 22% for qualifying platform fees after confirming the classification. For other purchases ask for the applicable rate. If the user already has an agreed EUR reporting base for a foreign-currency invoice, use that amount. This exporter performs no currency conversion. Goods, non-EU services, credit notes, late filings, and special filing treatments are outside this workflow.

## JSON contract

All dates are ISO strings. Amounts, VAT IDs, invoice numbers, and tax numbers are strings to preserve exact decimals and leading zeros. Net EUR amounts must be positive with up to two decimals. A decimal comma or decimal point is accepted, with no thousands separators. Use two- or four-line addresses as a single string separated by commas. Use the complete VAT ID, including its prefix. Greece uses `EL` in the input VAT ID.

`type` is either `eu_service_sale` or `eu_service_purchase`. Use the common fields for both. Supply `receipt_date`, `rate`, `supplier_vat_eur`, and `sme_exempt` only for purchases. Accepted `rate` strings are `22`, `9.5`, and `5`. Set `confirm_period` to true only for entries whose out-of-month dates the user confirmed. Set `confirm_empty` to true when the user confirms an empty `entries` list. Set `ordinary_on_time` to true only after establishing that treatment with the user.

```json
{
  "month": "2025-07",
  "taxpayer_id": "12345678",
  "ordinary_on_time": true,
  "entries": [
    {
      "type": "eu_service_purchase",
      "number": "0007",
      "invoice_date": "2025-07-12",
      "posting_date": "2025-07-12",
      "receipt_date": "2025-07-12",
      "name": "Example GmbH",
      "address": "Example Street 1, Vienna",
      "vat_id": "ATU99999999",
      "net_eur": "200.00",
      "rate": "22",
      "supplier_vat_eur": "0.00",
      "sme_exempt": false
    }
  ]
}
```

## Preview and export

Use Python 3.10 or later. Resolve `scripts/export.py` relative to the installed skill directory. The examples below run from the project root. Pass the JSON on stdin using a structured input mechanism or a quoted heredoc with a delimiter that cannot occur on a line of the serialized JSON. Keep the confirmation token from stdout to pass with `--write`. Omit the token from the preview shown to the user. For the write command, pass the same payload. Any change to the serialized filing or output format requires a new token and user confirmation. Preview creates no files. The write command returns both absolute output paths. Each write creates a fresh directory, so reruns preserve earlier exports.

```sh
python3 .agents/skills/ddv-evidenci/scripts/export.py < input/filing.json
python3 .agents/skills/ddv-evidenci/scripts/export.py --write TOKEN < input/filing.json
```

For a confirmed empty month, add `--format xml` to both commands. The ZIP contains one XML file with a Glava header and both register flags set to false. In eDavki, open **Dokumenti → Uvoz → Uvoz evidenc**, select **XML**, and use **Izbira zip datoteke**.

## Register mapping

| Entry | KIR | KPR |
| --- | --- | --- |
| EU B2B service sale | Net amount in P10 | |
| EU reverse-charge service purchase | VAT in P18 (22%), P20 (9.5%), or P22 (5%) | Net amount in P11 and VAT in P17 |

The country precedes the VAT number in a separate field. KIR stores posting date in P2 and invoice date in P4. KPR stores posting date in P2, receipt date in P4, and invoice date in P5. KIR includes the supplier identity on reverse-charge rows. KPR deduction fields stay blank for the planned atypical taxpayer case. The exporter computes the tax once per purchase invoice and rounds half up to cents. An empty register is indicated by its false flag in the header and zero detail records. Ordinary filings have blank `NACIN` and row treatment `1`.

- [FURS technical attachments, official CSV example and validation workbook](https://edavki.durs.si/OpenPortal/Dokumenti/DDV_KIR_KPR.zip)
- [FURS atypical taxpayer worked examples](https://www.fu.gov.si/fileadmin/Internet/Davki_in_druge_dajatve/Podrocja/Davek_na_dodano_vrednost/Opis/Primeri_izpolnjevanja_evidenc_obracunanega_DDV_in_odbitka_DDV_-_atipicni_davcni_zavezanci.zip)
- [FURS platform-fee guidance](https://www.fu.gov.si/zivljenjski_dogodki_prebivalci/oddajam_stanovanje_prek_airbnb_in_bookinga/)
- [EU VAT number formats](https://euipo.europa.eu/tunnel-web/secure/webdav/guest/document_library/Documents/COSME/VAT%20numbers%20EU.pdf)
- [FURS eDavki import instructions](https://www.fu.gov.si/fileadmin/Internet/Davki_in_druge_dajatve/Podrocja/Davek_na_dodano_vrednost/Opis/Uvoz_pripravljenih_evidenc_preko_portala_eDavki.docx)

---
name: ddv-evidenci
description: Prepare monthly Slovenian DDV-Evidenci (KIR and KPR) CSV or empty XML filings packaged as ZIP files for an atipični zavezanec. Use for EU B2B service sales, EU reverse-charge service purchases including qualifying Booking.com and Airbnb fees, and empty months.
---

# DDV-Evidenci

Collect the monthly filing in conversation, then use the bundled exporter. Respond in the user's language. Read [exporter inputs and FURS rules](references/export.md) for the exact JSON contract, mapping, and commands.

1. Collect the reporting month and Slovenian tax number once. Establish that this is a full monthly period for an atypically identified taxpayer and an ordinary, on-time filing. Confirm the month is complete. If the ordinary deadline appears to have passed, ask for the deadline shown in eDavki before treating the filing as on time. For an empty month, require explicit confirmation that there were no reportable transactions.
2. Collect or parse pasted invoice details. For each invoice, establish the supported treatment and ask only for missing or ambiguous information. Ask whether out-of-month document dates belong in this period. Use actual document, posting, and receipt dates, even when they differ.
3. Resolve exceptions before generating a preview. Supplier-charged VAT, the cross-border SME exemption, uncertain treatment or tax period, and transactions outside the supported categories require review. Keep unresolved invoices visible. Proceed only once each is resolved as a supported entry or the user confirms its exclusion is appropriate and the filing is complete. Never silently omit a reportable invoice.
4. Run `scripts/export.py` with the collected JSON on stdin. For an empty filing, use `--format xml` unless the user asks for CSV. Show the month and date range, one line per invoice with its counterparty, net EUR and any self-assessed VAT, KIR/KPR row counts, and totals for EU sales, EU purchases and self-assessed VAT. Call out any explicitly confirmed out-of-month dates. Ask the user to confirm this preview. If they edit anything, regenerate and show the updated preview.
5. After confirmation, run the exporter with the same JSON, the same format, and `--write PREVIEW_TOKEN`. Use the project's `output/` directory by default, or the user's chosen destination. Resolve the real skill path if needed and use the repository containing `.agents/skills/ddv-evidenci/`. Return clickable paths to both files. In eDavki, use **Dokumenti → Uvoz → Uvoz evidenc**, select the reporting period and the matching file type (**XML** or **CSV**), upload the ZIP, and check its processing status. Upload is manual.

Use the supplied or confirmed tax number and invoice facts. Keep the payload in this session and pipe it to the exporter. The exporter saves the filing and its ZIP. The user can provide an already verified VAT ID or check it in [EU VIES](https://europa.eu/youreurope/business/finance-and-tax/vat/check-vat-number-vies/index_en.htm). The script checks formatting locally.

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

# Reference: Atipični zavezanec za DDV, EU services sold and bought

Prepared for: Slovenian sole proprietor / s.p. identified for VAT purposes as an **atipični zavezanec za DDV**.

Scope: This reference covers the common case where you:

1. sell services from Slovenia to VAT-registered business customers in other EU countries, and
2. buy services from VAT-registered business suppliers in other EU countries.

It is written for ordinary B2B services such as consulting, software, SaaS, design, development, marketing, ads, hosting, subscriptions, and similar business services. Some services have special VAT place-of-supply rules, for example services connected with real estate, events, passenger transport, restaurant/catering, short-term vehicle rental, and some consumer-facing digital services. For those, check separately.

---

## 1. Core idea

An **atipični zavezanec za DDV** has a Slovenian VAT ID for limited cross-border VAT purposes, but is not the same as a normal/full Slovenian VAT payer.

The practical result is:

* For normal Slovenian domestic sales, you usually still do **not** charge Slovenian DDV while you remain under the small-taxpayer exemption.
* For selling B2B services to EU VAT-registered companies, you normally issue invoices without Slovenian DDV and report them as EU reverse-charge services.
* For buying B2B services from EU VAT-registered suppliers, you normally calculate Slovenian DDV yourself under reverse charge and pay it in Slovenia.
* As an atypical VAT payer, you normally do **not** deduct that DDV as input VAT.

---

## 2. Documents you may need each month

Depending on what happened in the month, you may need:

| Situation in the month                                                   |            DDV-O |       RP-O |                       DDV evidence |
| ------------------------------------------------------------------------ | ---------------: | ---------: | ---------------------------------: |
| You sold services to EU VAT businesses                                   |              Yes |        Yes |                           Yes, KIR |
| You bought services from EU VAT businesses                               |              Yes |         No |                   Yes, KIR and KPR |
| You had both EU sales and EU purchases                                   |              Yes |        Yes |                   Yes, KIR and KPR |
| You had no reportable VAT transactions, but are required to file monthly | Often yes, empty | Usually no | Depends on eDavki/FURS requirement |

### Terms

* **DDV-O**: VAT return / obračun DDV.
* **RP-O**: recapitulative statement for EU supplies.
* **KIR**: evidenca obračunanega DDV, output VAT record.
* **KPR**: evidenca odbitka DDV, input VAT / purchase VAT record.

---

## 3. Selling services to EU VAT-registered businesses

### 3.1 When this applies

This applies when all of the following are true:

* You are based in Slovenia.
* Your customer is a business in another EU country.
* The customer gives you a valid EU VAT ID.
* The service is a normal B2B service where the place of supply is the customer’s country.
* The customer is liable to account for VAT in their country under reverse charge.

Examples:

* consulting to a German GmbH,
* software development to an Austrian company,
* design work for an Italian VAT-registered company,
* business services to a Croatian d.o.o. with a valid VAT ID.

### 3.2 Before issuing the invoice

Always collect and verify:

* customer legal name,
* customer address,
* customer VAT ID, for example `DE123456789`,
* country code, for example `DE`, `AT`, `IT`, `HR`,
* invoice date,
* service description,
* net amount.

Do not guess the VAT ID. Company registration numbers, HRB numbers, tax numbers, or business registry numbers are not the same as the EU VAT ID.

### 3.3 Invoice wording

For an EU B2B reverse-charge service invoice, the invoice should normally show:

* your Slovenian VAT ID,
* customer VAT ID,
* net amount,
* no Slovenian DDV,
* reverse-charge wording.

Suggested wording:

> Reverse charge. VAT is accounted for by the recipient under Article 196 of Council Directive 2006/112/EC.

Slovenian wording:

> Obrnjena davčna obveznost. DDV obračuna prejemnik storitve po 196. členu Direktive Sveta 2006/112/ES.

### 3.4 DDV-O entry for EU service sales

For normal EU B2B service sales:

| DDV-O field                                           |                                                      What goes there |
| ----------------------------------------------------- | -------------------------------------------------------------------: |
| 12 Dobave blaga in storitev v druge države članice EU |                              Total net value of EU B2B service sales |
| 21/22/22a Slovenian output DDV                        |                                                                    0 |
| 51 Obveznost DDV                                      | 0, unless you also have VAT due from purchases or other transactions |

Amounts in DDV-O are entered **without cents**, rounded to whole euros.

Example:

* Invoice 1: 2,687.50 EUR
* Invoice 2: 625.00 EUR
* Total: 3,312.50 EUR

DDV-O field 12:

```text
3.313
```

### 3.5 RP-O entry for EU service sales

You submit RP-O when you supply reportable EU B2B services.

For each customer VAT ID:

| RP-O field     | What to enter                               |
| -------------- | ------------------------------------------- |
| Country code   | `DE`, `AT`, `IT`, etc.                      |
| VAT number     | Customer VAT number without country code    |
| Services value | Total value for that customer in the period |

Example for German VAT ID `DE123456789`:

| Field          | Value                                  |
| -------------- | -------------------------------------- |
| Country        | `DE`                                   |
| VAT number     | `123456789`                            |
| Services value | Total monthly amount for that customer |

If two invoices are to the same German VAT ID, combine them into one customer total in RP-O.

### 3.6 DDV evidence, KIR sheet, for EU service sales

In the Excel sheet **Evidenca obračunanega DDV**, make one row per issued invoice.

Fill mainly:

| Column    | What to enter                                       |
| --------- | --------------------------------------------------- |
| ZAPST     | Sequential number: `1`, `2`, etc.                   |
| OBDOBJE   | Month period, for example `'0404` for April         |
| P2        | Booking date                                        |
| P3        | Invoice number                                      |
| P4        | Invoice date                                        |
| P5        | Customer legal name and address                     |
| P6        | Customer EU country code, for example `DE`          |
| P6DS      | Customer VAT ID without country code                |
| P10       | Net invoice value for the EU reverse-charge service |
| P28       | Optional note, for example `Reverse charge`         |
| OBRAVNAVA | `1`                                                 |

Leave the Slovenian VAT amount fields empty or zero for these sales.

Do not put EU B2B reverse-charge service sales into P7 or P27 unless your template or accountant explicitly tells you otherwise for a special transaction. For the common atipični zavezanec EU service sale, use P10 in your template.

---

## 4. Buying services from EU VAT-registered businesses

### 4.1 When this applies

This applies when you buy a business service from a supplier in another EU country, for example:

* SaaS subscription from Ireland or Germany,
* Meta / Google ads from Ireland,
* hosting from an EU supplier,
* software from an EU company,
* consulting from an Austrian company,
* design or development services from a VAT-registered EU business.

Usually, the supplier issues an invoice without their local VAT and applies reverse charge. Because you are identified for VAT purposes in Slovenia, you account for Slovenian DDV yourself.

### 4.2 The key rule for an atypical VAT payer

For EU service purchases, you usually:

1. take the net invoice amount,
2. calculate Slovenian DDV, usually 22 percent for standard services,
3. report the purchase value and calculated DDV in DDV-O,
4. pay that DDV to FURS,
5. do not deduct the DDV as input VAT.

### 4.3 Example calculation

EU supplier invoice:

* Net service amount: 100.00 EUR
* Supplier VAT charged: 0.00 EUR
* Reverse charge applies
* Slovenian DDV rate: 22 percent

Calculation:

```text
100.00 × 22% = 22.00 EUR Slovenian DDV
```

You pay 22.00 EUR to FURS through DDV-O.

### 4.4 DDV-O entry for EU service purchases

For a standard-rate EU service purchase:

| DDV-O field                                                    |                       What goes there |
| -------------------------------------------------------------- | ------------------------------------: |
| 32a Prejete storitve iz drugih držav članic EU                 |     Net value of EU service purchases |
| 23a DDV od prejetih storitev iz drugih držav članic EU po 22%  |       Calculated Slovenian DDV at 22% |
| 24a DDV od prejetih storitev iz drugih držav članic EU po 9.5% | Only if the reduced 9.5% rate applies |
| 24c DDV od prejetih storitev iz drugih držav članic EU po 5%   |   Only if the reduced 5% rate applies |
| 41/42/42a Odbitek DDV                                          |   Usually 0 for an atypical VAT payer |
| 51 Obveznost DDV                                               |                           DDV payable |

Example for 100.00 EUR at 22 percent:

| Field | Amount |
| ----- | -----: |
| 32a   |    100 |
| 23a   |     22 |
| 41    |      0 |
| 51    |     22 |

Amounts in DDV-O are entered without cents.

### 4.5 DDV evidence, KIR sheet, for EU service purchases

Even though this is a purchase, the calculated Slovenian DDV is output VAT under reverse charge. Therefore, it appears in **Evidenca obračunanega DDV** as well.

In the **Evidenca obračunanega DDV** sheet, add one row for the EU purchase invoice.

Fill mainly:

| Column    | What to enter                                                   |
| --------- | --------------------------------------------------------------- |
| ZAPST     | Next sequential number                                          |
| OBDOBJE   | Month period, for example `'0404` for April                     |
| P2        | Booking date                                                    |
| P3        | Supplier invoice number                                         |
| P4        | Invoice date                                                    |
| P5        | Supplier legal name and address                                 |
| P6        | Supplier EU country code                                        |
| P6DS      | Supplier VAT ID without country code                            |
| P18       | Calculated Slovenian DDV at 22 percent for received EU services |
| P20       | Calculated Slovenian DDV at 9.5 percent, if applicable          |
| P22       | Calculated Slovenian DDV at 5 percent, if applicable            |
| P28       | Optional note, for example `Reverse charge / samoobdavčitev`    |
| OBRAVNAVA | `1`                                                             |

For the common case of a 100.00 EUR EU service purchase at 22 percent:

```text
P18 = 22.00
```

### 4.6 DDV evidence, KPR sheet, for EU service purchases

The purchase itself also goes into **Evidenca odbitka DDV**.

For an atypical VAT payer, the calculated VAT is usually **not deductible**, so it goes into the non-deductible VAT column, not the deductible VAT columns.

Fill mainly:

| Column      | What to enter                                                |
| ----------- | ------------------------------------------------------------ |
| ZAPST       | Sequential number in KPR                                     |
| OBDOBJE     | Month period, for example `'0404` for April                  |
| P2          | Booking date                                                 |
| P3          | Supplier invoice number                                      |
| P4          | Date you received the invoice                                |
| P5          | Invoice date                                                 |
| P6          | Supplier legal name and address                              |
| P7          | Supplier EU country code                                     |
| P7DS        | Supplier VAT ID without country code                         |
| P11         | Net value of taxable received EU services                    |
| P17         | DDV that is not deductible                                   |
| P18/P19/P20 | Usually leave empty or zero for an atypical VAT payer        |
| P22         | Optional note, for example `Reverse charge / samoobdavčitev` |
| OBRAVNAVA   | `1`                                                          |

Example for a 100.00 EUR EU service purchase at 22 percent:

```text
P11 = 100.00
P17 = 22.00
P18 = 0
```

Do not put the 22.00 EUR into the deductible VAT column unless you are a normal/full VAT payer with deduction rights.

---

## 5. First metadata sheet in the DDV evidence Excel

The first sheet controls what records are included in the ZIP/CSV submission.

Typical fields for a Slovenian atipični zavezanec:

| Column     | Meaning                                   | Typical value                 |
| ---------- | ----------------------------------------- | ----------------------------- |
| TaxPayerID | Slovenian tax number without `SI`         | Your 8-digit DŠ               |
| TUJEC1     | Country code for foreign taxpayer         | Empty                         |
| TUJEC2     | Foreign taxpayer ID                       | Empty                         |
| OBDOBJE_OD | Period start                              | `YYYY-MM-01`                  |
| OBDOBJE_DO | Period end                                | Last day of month             |
| KIR        | Whether output VAT record is included     | TRUE if you have KIR rows     |
| KPR        | Whether input/purchase record is included | TRUE if you have KPR rows     |
| VRACILO    | Refund requested                          | Usually FALSE                 |
| ODBDELEZ   | Deductible proportion calculated          | Usually FALSE                 |
| NACIN      | Filing treatment                          | Usually `3` for normal filing |
| INSPOS     | Insolvency proceeding                     | Usually FALSE                 |
| PREDLODO   | Filed based on tax authority decision     | Usually FALSE                 |
| OPOMBA     | Note                                      | Optional                      |

### How to set KIR and KPR

| Month activity                            |                        KIR |                        KPR |
| ----------------------------------------- | -------------------------: | -------------------------: |
| Only EU service sales                     |                       TRUE |                      FALSE |
| Only EU service purchases                 |                       TRUE |                       TRUE |
| EU service sales and EU service purchases |                       TRUE |                       TRUE |
| No reportable transactions                | Depends on required filing | Depends on required filing |

Why EU service purchases make KIR TRUE: the Slovenian reverse-charge DDV you calculate is treated as output VAT.

Why EU service purchases make KPR TRUE: the purchase invoice belongs in the purchase/input evidence, even though the VAT is usually non-deductible for an atypical VAT payer.

---

## 6. Full examples

### Example A: You sell services to a German VAT-registered company

Invoice:

* Customer: German GmbH
* Customer VAT ID: `DE123456789`
* Service amount: 625.00 EUR
* Slovenian DDV charged: 0.00 EUR
* Reverse charge applies

DDV-O:

| Field     |                     Amount |
| --------- | -------------------------: |
| 12        |                        625 |
| 21/22/22a |                          0 |
| 51        | 0, unless other VAT is due |

RP-O:

| Field         | Value       |
| ------------- | ----------- |
| Country       | `DE`        |
| VAT number    | `123456789` |
| Service value | 625         |

KIR:

| Column    | Value          |
| --------- | -------------- |
| P6        | `DE`           |
| P6DS      | `123456789`    |
| P10       | 625.00         |
| P28       | Reverse charge |
| OBRAVNAVA | 1              |

KPR:

No row, because this is your sale, not your purchase.

---

### Example B: You buy a 100.00 EUR service from an Austrian VAT-registered supplier

Invoice:

* Supplier: Austrian GmbH
* Supplier VAT ID: `ATU12345678`
* Net amount: 100.00 EUR
* Supplier VAT charged: 0.00 EUR
* Reverse charge applies
* Slovenian DDV rate: 22 percent

Calculation:

```text
100.00 × 22% = 22.00 EUR
```

DDV-O:

| Field | Amount |
| ----- | -----: |
| 32a   |    100 |
| 23a   |     22 |
| 41    |      0 |
| 51    |     22 |

KIR:

| Column    | Value                                                                                 |
| --------- | ------------------------------------------------------------------------------------- |
| P6        | `AT`                                                                                  |
| P6DS      | `U12345678` or supplier VAT ID without country code, depending on template validation |
| P18       | 22.00                                                                                 |
| P28       | Reverse charge / samoobdavčitev                                                       |
| OBRAVNAVA | 1                                                                                     |

KPR:

| Column      | Value                                                                                 |
| ----------- | ------------------------------------------------------------------------------------- |
| P7          | `AT`                                                                                  |
| P7DS        | `U12345678` or supplier VAT ID without country code, depending on template validation |
| P11         | 100.00                                                                                |
| P17         | 22.00                                                                                 |
| P18/P19/P20 | 0                                                                                     |
| P22         | Reverse charge / samoobdavčitev                                                       |
| OBRAVNAVA   | 1                                                                                     |

RP-O:

No RP-O is filed for purchases. RP-O is for your EU supplies, not your EU purchases.

---

### Example C: Same month with EU sales and EU purchases

Month:

* Sold services to Germany: 3,312.50 EUR
* Bought EU SaaS service: 100.00 EUR
* Slovenian DDV on purchase: 22.00 EUR

DDV-O:

| Field | Amount |
| ----- | -----: |
| 12    |  3,313 |
| 32a   |    100 |
| 23a   |     22 |
| 41    |      0 |
| 51    |     22 |

RP-O:

* Include the German sales by customer VAT ID.
* Do not include the SaaS purchase.

DDV evidence:

* KIR has rows for the German sales.
* KIR also has a row for the EU service purchase reverse-charge VAT.
* KPR has a row for the EU service purchase.
* Metadata sheet: `KIR = TRUE`, `KPR = TRUE`.

---

## 7. Rounding rules

### DDV-O and RP-O

Use whole euros, without cents.

Examples:

| Actual amount | Whole-euro report amount |
| ------------- | -----------------------: |
| 625.00        |                      625 |
| 2,687.50      |                    2,688 |
| 3,312.50      |                    3,313 |
| 22.00         |                       22 |

### DDV evidence Excel

Use exact invoice amounts with cents where the template accepts cents.

Examples:

| Invoice amount |                                 Evidence amount |
| -------------- | ----------------------------------------------: |
| 2,687.50       | 2687.50 or 2687,50 depending on template format |
| 625.00         |                                625.00 or 625,00 |
| 22.00 VAT      |                                  22.00 or 22,00 |

Use the decimal format expected by the FURS translator/template. Slovenian templates often expect comma decimals, but CSV/Excel export behavior may differ.

---

## 8. VAT ID handling

### For EU customers

For EU B2B service sales, you should have the customer’s VAT ID before issuing and reporting the invoice.

A valid VAT ID usually consists of:

* country code, plus
* local VAT number.

Examples:

| Country | Full VAT ID example | In country field | In number field |
| ------- | ------------------- | ---------------- | --------------- |
| Germany | DE123456789         | DE               | 123456789       |
| Austria | ATU12345678         | AT               | U12345678       |
| Italy   | IT12345678901       | IT               | 12345678901     |
| Croatia | HR12345678901       | HR               | 12345678901     |

### What not to use

Do not use:

* German HRB number,
* company register number,
* local tax number unless it is explicitly the VAT ID,
* address only,
* company name only,
* guessed VAT number.

If the customer cannot provide a VAT ID, do not treat the invoice as a clean EU B2B reverse-charge / RP-O transaction without checking the correct treatment.

---

## 9. Common mistakes

### Mistake 1: Putting EU service sales into Slovenian domestic sales

EU B2B reverse-charge service sales should not be put into ordinary Slovenian domestic sales fields.

For DDV-O, they normally go to field 12.

### Mistake 2: Forgetting RP-O for EU service sales

If you sold reportable services to EU VAT-registered customers, you normally also file RP-O.

### Mistake 3: Thinking EU purchases are free of VAT

When the supplier charges no VAT because of reverse charge, that does not mean no VAT is due. You usually calculate Slovenian DDV and pay it through DDV-O.

### Mistake 4: Deducting VAT as an atypical VAT payer

An atypical VAT payer normally does not deduct input VAT. For EU service purchases, the calculated Slovenian DDV is usually payable but not deductible.

### Mistake 5: Leaving KPR false when you had EU purchase invoices

If you bought EU services that must be self-assessed, you usually need KPR rows too. In that case, set KPR to TRUE in the metadata sheet.

### Mistake 6: Reporting purchases in RP-O

RP-O is for your EU supplies. It is not used for your EU service purchases.

---

## 10. Monthly workflow checklist

### Step 1: Collect sales invoices

For each issued invoice, decide:

* Slovenian customer?
* EU business customer with VAT ID?
* non-EU customer?
* private person?
* special place-of-supply service?

For normal EU B2B service sales:

* verify VAT ID,
* use reverse charge wording,
* put in DDV-O field 12,
* put in RP-O,
* put in KIR.

### Step 2: Collect purchase invoices

For each received invoice, decide:

* Slovenian supplier?
* EU supplier?
* non-EU supplier?
* was VAT charged?
* should reverse charge apply?
* what Slovenian VAT rate applies?

For normal EU B2B service purchases:

* calculate Slovenian DDV,
* put net amount in DDV-O field 32a,
* put calculated DDV in DDV-O field 23a/24a/24c,
* put VAT payable in field 51,
* enter KIR row for calculated VAT,
* enter KPR row for purchase value and non-deductible VAT.

### Step 3: Prepare DDV evidence Excel

First sheet:

* set period,
* set KIR TRUE if you have output evidence rows,
* set KPR TRUE if you have purchase evidence rows,
* set NACIN to 3 for normal on-time filing.

KIR sheet:

* issued EU service sales,
* self-assessed VAT from EU service purchases.

KPR sheet:

* EU service purchases,
* non-deductible VAT in P17.

### Step 4: Submit forms

Submit:

* DDV evidence ZIP/CSV,
* DDV-O,
* RP-O if you had EU reportable sales.

### Step 5: Pay DDV if due

If DDV-O field 51 shows an obligation, pay it to FURS using the correct reference.

---

## 11. Quick decision table

| Transaction                                                             |                      Charge Slovenian DDV on invoice? | DDV-O                            | RP-O |                      KIR |                  KPR |                    Pay DDV? |
| ----------------------------------------------------------------------- | ----------------------------------------------------: | -------------------------------- | ---: | -----------------------: | -------------------: | --------------------------: |
| Sell service to Slovenian customer while under small-taxpayer exemption |                                                    No | Usually not as field 12          |   No |        Usually no EU row |                   No |                          No |
| Sell service to EU VAT business                                         |                                                    No | Field 12                         |  Yes |                      Yes |                   No |                          No |
| Sell service to non-EU business                                         | Usually no Slovenian DDV, but special rules may apply | Not field 12                     |   No | Possibly different field |                   No |                     Depends |
| Buy service from EU VAT business                                        |                       Supplier usually charges no VAT | Fields 32a and 23a/24a/24c       |   No |                      Yes |                  Yes |                         Yes |
| Buy normal service from Slovenian supplier with Slovenian DDV           |            Supplier charges DDV if they are VAT payer | Usually no deduction as atypical |   No |       No self-assessment | Usually no deduction | No extra reverse-charge DDV |

---

## 12. Practical notes for your April 2026 case

For the two issued German B2B invoices:

* Total actual amount: 3,312.50 EUR.
* DDV-O field 12: 3,313.
* RP-O: report by German VAT ID.
* KIR: one row per invoice.
* KPR: empty if there were no EU service purchases.
* Metadata sheet: KIR TRUE, KPR FALSE if no purchases.

If you later add an EU purchase invoice in the same period:

* metadata sheet changes to KIR TRUE and KPR TRUE,
* DDV-O gets fields 32a and 23a/24a/24c,
* KIR gets a purchase reverse-charge VAT row,
* KPR gets a purchase row with non-deductible VAT.

---

## 13. Final rule of thumb

Use this simple mental model:

* **I sell services to EU VAT businesses**: no Slovenian DDV on invoice, report in DDV-O field 12, report in RP-O, enter in KIR.
* **I buy services from EU VAT businesses**: calculate Slovenian DDV, report in DDV-O 32a plus VAT field, enter in KIR and KPR, pay DDV, usually no deduction.
* **I sell domestically in Slovenia as an atypical payer under the exemption**: no Slovenian DDV, not an EU field 12 transaction.
* **I cannot find the customer VAT ID**: do not guess, ask the customer, verify it, and only then treat as EU B2B reverse charge.

## Slovenian VAT treatment for Booking.com and Airbnb fees

The taxpayer is **atypically identified for Slovenian VAT** for receiving services from foreign EU suppliers.

This means:

* Accommodation invoices issued to guests do not include VAT.
* Input VAT cannot be deducted.
* 22% Slovenian VAT must be self-assessed on Booking.com and Airbnb platform fees.
* Each official platform invoice creates one separate VAT-ledger row.
* EU platform-service VAT is entered in KIR field **P18**.
* `OBRAVNAVA` is `1` for an ordinary current VAT calculation.
* The corresponding DDV-O fields are:

  * **32a:** net value of received EU services.
  * **23a:** self-assessed VAT at 22%.

### June 2026 document set

| Platform document              | Taxable base | Supplier VAT | Reverse-charge VAT |
| ------------------------------ | -----------: | -----------: | -----------------: |
| Booking 1657356080             |      €226.35 |        €0.00 |             €49.80 |
| Airbnb AIUC-71070125-SI-106937 |       €15.07 |        €3.32 |              €3.32 |
| Airbnb AIUC-93829673-SI-152703 |        €3.96 |        €0.87 |              €0.87 |
| **Total**                      |  **€245.38** |    **€4.19** |         **€53.99** |

DDV-O values rounded to whole euros:

* **Field 32a: €245**
* **Field 23a: €54**
* **Deductible VAT: €0**
* **VAT payable to Slovenia: €54**

### Airbnb VAT ID

The older Airbnb invoices contain Slovenian supplier VAT because the host VAT ID was not present on the Airbnb account.

After Airbnb verifies `SI97182052`:

* Airbnb should stop charging VAT on future platform-service invoices.
* The host continues self-assessing 22% Slovenian VAT on the net Airbnb fee.
* The VAT payable to Slovenia remains the same for the same net fee.
* The amount paid to Airbnb decreases because Airbnb no longer adds supplier VAT.

Example for a €15.07 net fee:

| Situation                  | Paid to Airbnb | Paid to Slovenia |
| -------------------------- | -------------: | ---------------: |
| Before VAT-ID verification |         €18.39 |            €3.32 |
| After VAT-ID verification  |         €15.07 |            €3.32 |

Adding the VAT ID does not change previously issued invoices or historical VAT-ledger rows. Historical records should only be changed if Airbnb issues an official credit note or corrected invoice.

Sources:

* [FURS guidance for Airbnb and Booking hosts](https://www.fu.gov.si/poslovni_dogodki_podjetja/oglasujem_dejavnost_oddajanja_stanovanja_prek_airbnb_in_bookinga/)
* [Airbnb VAT-ID guidance](https://www.airbnb.com/help/article/437)

### eDavki submission setting

The first worksheet contains a separate field named `NACIN`. Its values do not have the same meaning as `OBRAVNAVA`.

For an ordinary on-time submission:

```text
First worksheet:
NACIN = blank

KIR rows:
OBRAVNAVA = 1

KPR rows:
OBRAVNAVA = 1
```

Do not default the first-sheet `NACIN` field to `1`, because there it means `samoprijava`.

Correct exporter defaults:

```ts
header.nacin = undefined
kirRow.obravnava = 1
kprRow.obravnava = 1
```

The original eDavki validation failure was caused by setting:

```text
NACIN = 1
```

while submitting ordinary KIR/KPR rows. Clearing `NACIN` allowed the workbook to submit successfully.

---
name: expense-reimbursement-invoice
description: Use when turning a folder of receipt photos, scans or PDFs into one expense-reimbursement invoice with the receipts merged in behind it — monthly expense claims, travel/conference reimbursements, "invoice these receipts", "expense invoice for <month>", multi-currency receipts needing EUR conversion.
---

# Expense Reimbursement Invoice

## Overview

Turn a folder of receipts into a single PDF: an invoice whose every line cites the page its receipt sits on, followed by the receipts in that same order.
The invoice itself is rendered by **invoify** (`~/Documents/repos/invoify`), whose `POST /api/invoice/generate` takes a raw `InvoiceType` JSON body and returns a PDF — no browser UI needed.

Core principle: **every number on the invoice must be traceable to a receipt page an accountant can turn to.**

## When to Use

- A month folder of receipt photos/PDFs needs to become a reimbursement claim
- Receipts are in several currencies and need converting at a defensible rate
- The payer wants one file, invoice + receipts, not an invoice plus a zip

Not for: the monthly *service* invoice (hours × rate — that is a two-minute invoify UI job, no receipts involved).

## Prerequisites

```bash
brew install poppler qpdf        # pdftoppm/pdftotext, qpdf
```
`sips` ships with macOS and reads HEIC. Keep every intermediate in the scratchpad — never write working files into the receipts folder (often iCloud).

**Scratchpad file contract.** The scripts and the render step share three paths under one scratchpad dir (`$SP`), and every command below is run with absolute paths, from anywhere:

| Path | Written by | Shape |
|---|---|---|
| `$SP/lines.json` | you, step 3 | `[{"files": ["receipts/a.jpg", "taxi/b.pdf"], ...}, ...]` — paths relative to `$R`, **same order as the invoice items** |
| `$SP/pages/NN.pdf` | `build_receipt_pages.py` | one per line, `NN` matching the line's 1-based index |
| `$SP/invoice-<NUMBER>.json` | you, step 5 | the API body; `set_page_refs.py` edits it **in place** and requires exactly one `invoice-*.json` in `$SP` |

Three variables are used throughout: `$SKILL` is this skill's directory, `$SP` the session scratchpad, `$R` the **receipts root**.

Point `$R` at the month folder itself, never at a `receipts/` subfolder inside it.
Receipts arrive in more than one place — phone photos in `receipts/`, emailed PDFs dropped into a `taxi/` or `flights/` folder beside it — so every path in `lines.json` is relative to `$R` (`receipts/IMG_1.jpg`, `taxi/ride.pdf`) and the build script joins them for you.

## Workflow

### 1. Read the config

Read `$SKILL/config.local.json` — the claimant's filled-in config, gitignored because both of this repo's remotes are public. `$SKILL/reference/config.example.json` is the committed shape to copy from if the local file is missing; offer to write one rather than guessing. Ask for anything still missing; never ship invoify's `fill-values` dummy data (`Bank Inc.` / `John Doe` / `445566998877`).

Look at the previous month's folder for the invoice-number scheme, the last issued number, and the event-name vocabulary.

### 2. Inventory the receipts — read every receipt

```bash
# sweep the WHOLE month tree, every extension, PDFs included
find "$R" -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.heic' -o -iname '*.png' -o -iname '*.pdf' \) \
  | sed "s|^$R/||" | sort

mkdir -p "$SP/view"
# images: downscale once, read from the copies
find "$R" -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.heic' -o -iname '*.png' \) \
  -exec sh -c 'sips -s format jpeg -s formatOptions 80 -Z 2200 "$1" --out "$2/$(basename "${1%.*}").jpg"' _ {} "$SP/view" \;
sips -g creation "$f"                 # EXIF capture time

# PDFs: read the text first — emailed receipts (ride-hailing, airlines, hotels) are born digital
pdftotext -layout in.pdf - | head -40 # empty output => image-only, rasterise it:
pdftoppm -png -r 150 in.pdf "$SP/view/out"
```

**List the whole tree, then open only `receipts/`.**
For this payer every receipt lives in `<monthFolder>/receipts/`, so the `find` above is a cheap safety net, not a reading list — it exists to catch a misfiled sibling folder, which would otherwise be claimed by nobody and leave the invoice looking complete.
Do not run `pdftotext` or `sips` over anything at the month-folder top level: that is the service invoice, the timesheet and the previous run's own output, listed by name under `ignoreInFolder` in the config. If a receipt-looking file ever appears up there, ask rather than claim it.

**An emailed PDF receipt is usually 2 pages** — totals and payment on page 1, the route or itinerary on page 2.
Keep both: page 2 is what proves the journey actually happened.

**Duplicate photos are the norm, not the exception.** The same receipt shows up as a blurry shot and a clear re-shoot, or as ticket + card slip. Dedupe by *reading* — vendor, timestamp, approval number — never by filename. Keep the clearest copy; keep both pages when they are genuinely different evidence for one line (e.g. the ticket and the card receipt).

**The date on the receipt face wins over the filename.** Filenames are camera timestamps and routinely disagree.

Record per receipt: file(s), true date, vendor + address, city, original amount, currency, event, expense type. Order chronologically by receipt-face date, breaking ties by the time printed on the face, then by capture time. Keep a list of the duplicates you dropped — it goes in the handover.

### 3. Ask before building the line table

These cannot be inferred from the folder and change the total:

- **Event name per line** — reuse last month's vocabulary (`ETHDam`, `ETHTokyo`, `Devcon8`) so the two invoices read consistently
- **Group purchases** — a card charge covering several people. How many are claimed, and whose names go in the description?
- **Partial claims** — a table of 4, a receipt bigger than the claim. Which items are the claimant's?
- **Out-of-period receipts** — a receipt dated last month that missed last month's invoice: include with a note, or drop?
- **Invoice number, issue date, due date** if not derivable. The number usually mirrors that month's service invoice (`ACME-006.pdf` → `ACME-006-EXP`, output `Acme-ACME-006-EXP.pdf`). Issue it once the period has closed; the due date follows from `paymentTerms`. State your assumption if you proceed without an answer.

There is **no standing policy on alcohol, tips or head counts** — the partial-claim example below reflects one claimant's choice on one bill, not a rule. Ask every time.

Show the full line table and total **before** generating any PDF.

### 4. FX: ECB daily reference rate

```bash
curl -s "https://data-api.ecb.europa.eu/service/data/EXR/D.JPY.EUR.SP00.A?startPeriod=2026-10-01&endPeriod=2026-10-31&format=csvdata"
```

The ECB publishes nothing on weekends and holidays. Fall back to the last rate published *before* the transaction and say so on the line: `(ECB 2 Oct 2026, last publication before 3 Oct 2026)`.

**ECB quotes units of foreign currency per 1 EUR**, so `EUR = amount / rate` and the line reads `@ 176.99 JPY/EUR`. Round the EUR line amount to 2 decimals (half-up); quote the rate exactly as the ECB publishes it, no re-rounding. Sum the rounded line amounts to get `subTotal` — never sum unrounded values and round at the end, or the printed lines will not add up to the printed total.

**A card statement's actual EUR charge beats a computed rate.** Use the charged figure and note that the line comes from the statement.

### 5. Build the invoice JSON

Shape it to `InvoiceSchema` in `lib/schemas.ts` — see `reference/config.example.json` for the full skeleton.

- `name`: `Expenses Reimburse - <Event> - <Expense Type>`
- `description`: vendor + address, date, original amount, FX rate and its ECB date, any partial-claim or group note, then the page citation
- `quantity`: 1 per line, one line per receipt

**REQUIRED: pass `unitPrice` and `total` as fixed 2-decimal strings** (`"19.00"`, not `19.0`). The template prints those two fields raw, so a float renders as `19 EUR` and `27.6 EUR` down the column.

Write the partial-claim arithmetic into the description itself — the attached receipt shows a larger number, and accounting will query it otherwise:

> claimed portion JPY 3,215, an even split of the JPY 6,430 food for a table of 2, excluding JPY 2,200 of alcohol from the JPY 8,630 receipt

### 6. Build the receipt pages

```bash
python3 -I "$SKILL/scripts/build_receipt_pages.py" "$SP" "$R"
```
One PDF per invoice line, numbered in line order, images downscaled to a mailable size. Scanned PDFs are copied through **untouched** — if one is huge, shrink it separately before merging.

### 7. Render the invoice

The generate route needs the invoify dev server running, even though no browser is involved. It does not always get port 3000 — read the port out of the log rather than assuming:

```bash
cd ~/Documents/repos/invoify
(npm run dev > /tmp/invoify-dev.log 2>&1 &)
for i in $(seq 1 60); do
  PORT_URL=$(grep -oE 'http://localhost:[0-9]+' /tmp/invoify-dev.log | head -1)
  [ -n "$PORT_URL" ] && curl -s -o /dev/null -m 2 "$PORT_URL/" && { echo "up at $PORT_URL"; break; }
done

curl -s -X POST "$PORT_URL/api/invoice/generate" \
  -H 'Content-Type: application/json' \
  --data @"$SP/invoice-<NUMBER>.json" \
  -o "$SP/invoice.pdf" -w "HTTP %{http_code}\n"
qpdf --show-npages "$SP/invoice.pdf"
```

`totalAmountInWords` has no API — compute it with the repo's own dependency, **from inside the repo** so the module resolves:

```bash
cd ~/Documents/repos/invoify && node -e "
const n=require('number-to-words');
const p=249.08, i=Math.floor(p), f=Math.round((p-i)*100);
let r=n.toWords(i).replace(/^\w/,c=>c.toUpperCase())+' Euro';
if(f>0) r+=' and '+n.toWords(f)+' Cent';
console.log(r);"
```

Kill the dev server when you are done (`pkill -f 'next dev'`).

### 8. Resolve the page references — this is circular

Adding `[receipt p.N]` to every line lengthens the descriptions, which can push the invoice onto another page, which changes every N. Iterate:

1. Render once with no refs → read the invoice page count
2. `python3 -I "$SKILL/scripts/set_page_refs.py" "$SP" <count>` → re-render
3. **Re-check the page count.** Changed? Re-run step 2 with the new count and render again.
4. Repeat until the rendered count equals the count you fed in.

The script rewrites the `additionalNotes` sentence "attached from page N onward" in the same pass, so keep that wording verbatim in your notes text.

If the count oscillates (2 → 3 → 2 …) a description is sitting exactly on a page boundary: shorten one and restart the loop. Do not merge on an unconverged count.

### 9. Merge and verify

```bash
qpdf --empty --pages invoice.pdf $(ls pages/*.pdf | sort) -- merged.pdf
```

Do not claim it is done until all five pass:

1. **Arithmetic** — `sum(item.total) == subTotal == totalAmount`, and matches the figure printed in the rendered PDF
2. **Page count** — merged == invoice pages + Σ receipt pages. Nothing silently dropped.
3. **Tie-out** — render pages (`pdftoppm -png -r 50 -f N -l N`) and *look at them*. Always: the first receipt page, both pages of every multi-page line, the last page. Plus a spot-check in the middle — boundary-only checking misses a swapped or sideways page in the interior. Each must be the receipt its line cites, right way up.
4. **Size** — comfortably under 25 MB for email. Lower `LONG_EDGE` in `build_receipt_pages.py` if not; a passed-through scanned PDF needs shrinking separately.
5. **Visual** — `pdftotext -layout` the invoice and read it: sender, receiver, bank block, dates, number, no dummy data.

### 10. Hand over, don't send

Write the merged file into the month's folder, named to match the previous month's convention. **Never email it.** Report path, total, line count, page count, the duplicates you dropped, and every judgement call you made that accounting might question.

## Quick Reference

| Expense type token | Filename hint |
|---|---|
| Transportation | transportation, taxi, train, suica |
| Meal | meal, food |
| Accommodation | accommodation, hotel |
| Printing | prints |
| Equipment | gadget |
| Booth Decoration / Booth Supplies | booth |
| Data Roaming | streaming-data, esim |

| Symptom | Cause |
|---|---|
| `19 EUR` instead of `19.00 EUR` | `unitPrice`/`total` passed as floats, not 2-decimal strings |
| Page refs off by one page | Invoice page count changed when refs were added; re-run step 8 |
| Unstyled PDF | Tailwind CDN unreachable (`TAILWIND_CDN` in `lib/variables.ts`) |
| `curl` to :3000 refuses | Dev server picked another port — grep the log for `http://localhost:` |
| Lines don't add up to the printed total | Totals summed before rounding; sum the rounded line amounts |
| `set_page_refs.py` exits on the json | More than one `invoice-*.json` in the scratchpad; pass the path explicitly |
| A receipt page is sideways | EXIF rotation lost in conversion — the visual tie-out is what catches this |
| A whole folder of receipts missing from the claim | Sweep rooted at one subfolder; root it at the month folder |

## Common Mistakes

- **Trusting filenames over receipt faces** for dates — they routinely disagree
- **Treating every file as one receipt** — duplicate photos inflate the claim
- **Silently claiming the full receipt** when only part is the claimant's
- **Setting page refs once** and not re-rendering to confirm the count held
- **Rooting the sweep at `receipts/`** when a sibling folder holds emailed PDFs
- **Writing intermediates into the iCloud receipts folder**
- **Emailing the result** — the claimant sends it

## Red Flags — stop and ask

- A receipt total larger than what you are about to claim, with no instruction about the split
- A card charge covering more people than the claimant
- A receipt dated outside the invoice period
- A subfolder of the month tree you have not opened
- Bank details you got from `fill-values` rather than from the claimant

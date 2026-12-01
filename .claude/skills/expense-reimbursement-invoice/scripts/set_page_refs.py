#!/usr/bin/env python3
"""Stamp each invoice line with the merged-file page its receipt will land on.

Usage: python3 -I set_page_refs.py <scratchpad> <invoice-page-count> [invoice-json]

Receipts start at <invoice-page-count> + 1.  Re-running is safe: an existing
"[receipt p.N]" / "[receipt pp.N-M]" suffix is stripped before the new one is
appended, and the sentence in additionalNotes naming the first receipt page is
rewritten too.

The count is circular — longer descriptions can push the invoice onto another
page, which changes every reference.  So: render, count, run this, render
again, and CHECK THE COUNT HELD.  If it changed, run this again with the new
count and re-render.  Repeat until the rendered count equals the count you
passed in.
"""
import json
import os
import re
import subprocess
import sys

NOTE_RE = re.compile(r"attached from page \d+ onward")
REF_RE = re.compile(r"\s*\[receipt pp?\.[0-9-]+\]$")


def main() -> None:
    sp = sys.argv[1]
    invoice_pages = int(sys.argv[2])
    path = sys.argv[3] if len(sys.argv) > 3 else None
    if path is None:
        candidates = [f for f in os.listdir(sp)
                      if f.startswith("invoice-") and f.endswith(".json")]
        if len(candidates) != 1:
            sys.exit(f"pass the invoice json explicitly; found {candidates}")
        path = os.path.join(sp, candidates[0])

    doc = json.load(open(path))
    items = doc["details"]["items"]

    cursor = invoice_pages + 1
    for i, item in enumerate(items, 1):
        page_pdf = os.path.join(sp, "pages", f"{i:02d}.pdf")
        n = int(subprocess.run(["qpdf", "--show-npages", page_pdf],
                               capture_output=True, text=True).stdout.strip())
        ref = (f"[receipt p.{cursor}]" if n == 1
               else f"[receipt pp.{cursor}-{cursor + n - 1}]")
        desc = REF_RE.sub("", item["description"]).rstrip()
        item["description"] = f"{desc} {ref}"
        cursor += n

    notes = doc["details"].get("additionalNotes", "")
    if NOTE_RE.search(notes):
        doc["details"]["additionalNotes"] = NOTE_RE.sub(
            f"attached from page {invoice_pages + 1} onward", notes)
    elif notes:
        print("WARNING: additionalNotes has no 'attached from page N onward' "
              "sentence to update — set it by hand.", file=sys.stderr)

    json.dump(doc, open(path, "w"), indent=1, ensure_ascii=False)
    print(f"invoice {invoice_pages}p + receipts -> merged total {cursor - 1} pages")
    print("now re-render and confirm the invoice is still "
          f"{invoice_pages} pages; if not, re-run with the new count")


if __name__ == "__main__":
    main()

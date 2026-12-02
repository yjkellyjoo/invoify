#!/usr/bin/env python3
"""Build one PDF per invoice line, numbered in line order.

Usage: python3 -I build_receipt_pages.py <scratchpad> <receipts-root>

Reads <scratchpad>/lines.json, a list of objects each carrying at least:
    {"files": ["receipts/20261003_115804.jpg", "taxi/ride.pdf"], ...}

Paths are relative to <receipts-root>, so point that at the MONTH folder, not
at a `receipts/` subfolder: emailed PDF receipts routinely land in a sibling
folder (`taxi/`, `flights/`) and a root set one level too deep drops them
silently.  `files` is a list so a single invoice line can cite several pages of
evidence (a ticket plus its card slip, say).  Images are downscaled on the way in —
phone photos run 5-10 MB each and the merged file has to stay mailable.
Writes <scratchpad>/pages/NN.pdf, one per line, and prints the page count of
each so the caller can compute page references.
"""
import json
import os
import shutil
import subprocess
import sys

LONG_EDGE = "1800"   # px; raise for unreadable receipts, lower if the merge is too big
JPEG_QUALITY = "72"


def main() -> None:
    sp, receipts = sys.argv[1], sys.argv[2]
    outdir = os.path.join(sp, "pages")
    shutil.rmtree(outdir, ignore_errors=True)
    os.makedirs(outdir)

    lines = json.load(open(os.path.join(sp, "lines.json")))
    total = 0

    for i, line in enumerate(lines, 1):
        parts = []
        for j, fn in enumerate(line["files"], 1):
            src = os.path.join(receipts, fn)
            dst = os.path.join(outdir, f"{i:02d}_{j}.pdf")
            if fn.lower().endswith(".pdf"):
                shutil.copy(src, dst)
            else:
                # sips reads HEIC transparently, including HEIC misnamed .jpg
                tmp = os.path.join(outdir, f"{i:02d}_{j}.jpg")
                subprocess.run(
                    ["sips", "-s", "format", "jpeg",
                     "-s", "formatOptions", JPEG_QUALITY,
                     "-Z", LONG_EDGE, src, "--out", tmp],
                    check=True, capture_output=True)
                subprocess.run(["sips", "-s", "format", "pdf", tmp, "--out", dst],
                               check=True, capture_output=True)
                os.remove(tmp)
            parts.append(dst)

        merged = os.path.join(outdir, f"{i:02d}.pdf")
        if len(parts) == 1:
            os.rename(parts[0], merged)
        else:
            subprocess.run(["qpdf", "--empty", "--pages"] + parts + ["--", merged],
                           check=True)
            for p in parts:
                os.remove(p)

        n = int(subprocess.run(["qpdf", "--show-npages", merged],
                               capture_output=True, text=True).stdout.strip())
        total += n
        print(f'{i:02d}  {n}p  {", ".join(line["files"])}')

    print(f"\n{len(lines)} lines -> {total} receipt pages in {outdir}")


if __name__ == "__main__":
    main()

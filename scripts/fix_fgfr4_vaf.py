#!/usr/bin/env python3
"""
Stage 2: correct the Average VAF of FGFR4 c.1648G>T (V550L) in the transcripts workbook.

The source value 9.35 is the average of 0.80 (Large DNA, recorded as a fraction) and 17.9
(Medium DNA, recorded as a percentage). On one scale: (0.80 + 0.179) / 2 = 0.4895.
The cell gets a comment recording the change. Run after add_transcripts.py.

Usage: python3 fix_fgfr4_vaf.py
"""
import openpyxl
from openpyxl.comments import Comment

F = "CancerData_20261120_Final_with_transcripts.xlsx"
NEW = 0.4895

wb = openpyxl.load_workbook(F)
ws = wb.active
hdr = {c.value: c.column for c in ws[2]}
hits = [r for r in range(3, ws.max_row + 1)
        if ws.cell(r, hdr["Gene"]).value == "FGFR4" and ws.cell(r, hdr["CDOT"]).value == "c.1648G>T"]
assert len(hits) == 1, hits
c = ws.cell(hits[0], hdr["Average VAF"])
old = c.value
c.value = NEW
c.comment = Comment(f"Corrected from {old}: source averaged 0.80 (Large DNA) with 17.9 (Medium DNA, recorded "
                    f"as a percentage). (0.80+0.179)/2 = {NEW}.", "correction")
wb.save(F)
print(f"FGFR4 c.1648G>T Average VAF: {old} -> {NEW} (row {hits[0]})")

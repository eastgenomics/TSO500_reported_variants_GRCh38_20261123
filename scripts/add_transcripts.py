#!/usr/bin/env python3
"""
Stage 1: add a Transcript column to the CancerData WORKBOOK sheet.

Each variant's Gene + CDOT is matched to Gene + CDS in PAN_GLH_2_GU.xlsx, sheet
"variant summary plus", and that row's Transcript is copied in (new column F, after CDOT).
Unmatched rows get "NOT FOUND" (highlighted yellow). Formatting of the sheet is kept.

Usage: python3 add_transcripts.py
Output: CancerData_20261120_Final_with_transcripts.xlsx (WORKBOOK sheet only)
"""
from copy import copy

import openpyxl
import pandas as pd
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

SRC = "CancerData_20261120_Final.xlsx"
LOOKUP = "PAN_GLH_2_GU.xlsx"
OUT = "CancerData_20261120_Final_with_transcripts.xlsx"
INS = 6  # new column F, after CDOT (E)

b = pd.read_excel(LOOKUP, sheet_name="variant summary plus", header=1).iloc[:, :14]
lut = dict(zip(b["Gene"].astype(str).str.strip() + ":" + b["CDS"].astype(str).str.strip(), b["Transcript"]))

src = openpyxl.load_workbook(SRC)["WORKBOOK"]
out = openpyxl.Workbook()
ws = out.active
ws.title = "WORKBOOK"

for row in src.iter_rows():
    for c in row:
        col = c.column if c.column < INS else c.column + 1
        n = ws.cell(row=c.row, column=col, value=c.value)
        if c.has_style:
            n.font, n.fill, n.border = copy(c.font), copy(c.fill), copy(c.border)
            n.alignment, n.number_format = copy(c.alignment), c.number_format
for i in range(1, src.max_column + 1):
    w = src.column_dimensions[get_column_letter(i)].width
    if w:
        ws.column_dimensions[get_column_letter(i if i < INS else i + 1)].width = w

h = ws.cell(row=2, column=INS, value="Transcript")
ref = ws.cell(row=2, column=5)
h.font, h.fill, h.border, h.alignment = copy(ref.font), copy(ref.fill), copy(ref.border), copy(ref.alignment)
h.comment = Comment('Looked up from PAN_GLH_2_GU.xlsx, sheet "variant summary plus", '
                    "matching Gene + CDOT here to Gene + CDS there.", "lookup")
ws.column_dimensions[get_column_letter(INS)].width = 18

yellow = PatternFill("solid", fgColor="FFFF00")
matched, missing = 0, []
for r in range(3, ws.max_row + 1):
    g, cdot = ws.cell(r, 4).value, ws.cell(r, 5).value
    if g is None and cdot is None:
        continue
    tx = lut.get(f"{str(g).strip()}:{str(cdot).strip()}")
    c = ws.cell(r, INS, value=tx if tx else "NOT FOUND")
    c.font = Font(name="Courier New")
    if tx:
        matched += 1
    else:
        c.fill = yellow
        missing.append((r, g, cdot, ws.cell(r, INS + 1).value))
ws.freeze_panes = "A3"
out.save(OUT)
print(f"{matched} rows matched; {len(missing)} not found: {missing}")

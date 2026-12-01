#!/usr/bin/env python3
"""
Stage 4: apply the fixes in variant_fixes.tsv, resubmit only those variants to VariantValidator,
and merge the results into the stage 3 VCF.

variant_fixes.tsv has one row per description to submit (a source variant can have several rows):
  source               the source variant: transcript:c. as in the workbook, or "GENE CDOT (blank) PDOT"
                       for a row with no c.
  submit               the description sent to VariantValidator; blank = nothing submitted
  category, reason     why (copied to the corrections workbook)
  pdot, vaf, class     optional values from the original report, used instead of the workbook's
  replaces_first_pass  "yes" = remove this source's stage 3 entry (replaced by the submitted change)
  review               human review decision, if any

Every variant that failed in stage 3 must have at least one row. Sources that did not fail
(e.g. truncated compounds whose first change mapped) only add their submitted changes.

Inputs : CancerData_20261120_Final_with_transcripts.xlsx  (stage 1-2 output)
         CancerData_variants.vcf, CancerData_variants_failed.tsv  (stage 3 output)
         variant_fixes.tsv  (HGVS fixes)
Outputs: CancerData_variants_final.vcf (one record per CHROM/POS/REF/ALT)
         CancerData_variant_corrections.xlsx ("All changes" and "Corrections" sheets)
"""
import re
import time
import urllib.parse

import pandas as pd
import requests
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font

BUILD = "GRCh38"
API = f"https://rest.variantvalidator.org/VariantValidator/variantvalidator/{BUILD}"
FIELDS = ["HGVSC", "PDOT", "CLASS", "AVG_VAF", "CORRECTED_HGVS"]

# Stage 2's VAF correction, listed here so "All changes" covers every change in one place.
VAF_CHANGE = {"Gene": "FGFR4", "Variant (source)": "NM_213647.3:c.1648G>T", "Source PDOT": "V550L",
              "What changed": "Average VAF", "Before": "9.35", "After": "0.4895", "Category": "VAF correction",
              "Why": "Source averaged 0.80 (Large DNA, fraction) with 17.9 (Medium DNA, recorded as a "
                     "percentage). (0.80+0.179)/2 = 0.4895.",
              "Where": "CancerData_20261120_Final_with_transcripts.xlsx (cell comment) and VCF INFO/AVG_VAF",
              "PDOT used (from report)": "", "Result": "In VCF", "GRCh38 VCF": "5:177095550:G>T",
              "Review": "Not required"}



def clean(s):
    """Encode characters not allowed in VCF INFO values."""
    return str(s).replace(" ", "_").replace(";", "%3B").replace("=", "%3D").replace(",", "%2C")


def fmt(v):
    return "." if pd.isna(v) else f"{float(v):.4f}"


def norm_p(s):
    s = re.sub(r"^p\.", "", str(s))
    return re.sub(r"[()\[\]]", "", s).replace("*", "Ter")


def vv(desc):
    """Submit one description; return (vcf dicts, predicted protein, warnings)."""
    tx = desc.split(":")[0]
    select = "mane_select" if tx.startswith("NC_") else tx  # genomic input can't use 'raw'
    url = f"{API}/{urllib.parse.quote(desc, safe='')}/{select}"
    for attempt in range(5):
        try:
            r = requests.get(url, params={"content-type": "application/json"}, timeout=300)
            if r.status_code == 429:
                raise RuntimeError("429 rate limited")
            r.raise_for_status()
            data = r.json()
            break
        except Exception as e:
            print(f"  retry {attempt + 1} for {desc}: {e}", flush=True)
            time.sleep(30 * (attempt + 1))
    else:
        return [], "", ["API request failed"]
    vcfs, prots, warns = [], set(), []
    for res in data.values():
        if not isinstance(res, dict) or "submitted_variant" not in res:
            continue
        warns += [w for w in res.get("validation_warnings", []) if "TranscriptVersionWarning" not in w]
        v = res.get("primary_assembly_loci", {}).get(BUILD.lower(), {}).get("vcf")
        if v and v not in vcfs:
            vcfs.append(v)
        if res.get("hgvs_transcript_variant", "").startswith(tx) or tx.startswith("NC_"):
            slr = res.get("hgvs_predicted_protein_consequence", {}).get("slr", "")
            if slr:
                prots.add(slr.split(":")[-1])
    return vcfs, "; ".join(sorted(prots)), sorted(set(warns))


# --- inputs -------------------------------------------------------------------------------------
raw = pd.read_excel("CancerData_20261120_Final_with_transcripts.xlsx", header=1)
src = raw[(raw["Transcript"] != "NOT FOUND") & raw["CDOT"].astype(str).str.startswith("c.")].copy()
src["HGVS"] = src["Transcript"].str.strip() + ":" + src["CDOT"].str.strip()
src = src.drop_duplicates("HGVS").set_index("HGVS")

fixes = pd.read_csv("variant_fixes.tsv", sep="\t", dtype=str, keep_default_na=False)
failed = set(pd.read_csv("CancerData_variants_failed.tsv", sep="\t")["HGVS"])
missing = failed - set(fixes["source"])
assert not missing, f"no fix in variant_fixes.tsv for: {missing}"


def source_row(source):
    """Workbook row for a source: by transcript:c., or by gene + PDOT for 'GENE CDOT (blank) PDOT'."""
    m = re.match(r"^(\S+) CDOT \(blank\) (.+)$", source)
    if m:
        return raw[(raw["Gene"] == m[1]) & (raw["PDOT"] == m[2])].iloc[0]
    return src.loc[source]


# --- submit each fix ------------------------------------------------------------------------------
log, entries = [], []
sources = list(dict.fromkeys(fixes["source"]))
for i, source in enumerate(sources, 1):
    print(f"{time.strftime('%H:%M:%S')}  {i}/{len(sources)}  {source}", flush=True)
    base = source_row(source)
    for _, fx in fixes[fixes["source"] == source].iterrows():
        common = dict(Original=source, Gene=base["Gene"], Source_PDOT=base["PDOT"], Category=fx["category"],
                      Rationale=fx["reason"])
        if not fx["submit"]:
            log.append(dict(common, Submitted="", VCF="", VV_protein="", Protein_matches_PDOT="", VV_warnings="",
                            Result="EXCLUDED" if source in failed else "PARTIAL"))
            continue
        row = base.copy()
        for col, key in [("pdot", "PDOT"), ("vaf", "Average VAF"), ("class", "Classification")]:
            if fx[col]:
                row[key] = float(fx[col]) if col == "vaf" else fx[col]
        vcfs, prot, warns = vv(fx["submit"])
        time.sleep(2)
        match = ""
        if prot and str(row["PDOT"]) not in ("?", "(blank)", "nan"):
            p, q = norm_p(prot), norm_p(row["PDOT"])
            match = "yes" if p in q or q in p else "CHECK"
        log.append(dict(common, PDOT_used=fx["pdot"], Submitted=fx["submit"],
                        Result="MAPPED" if vcfs else "STILL FAILED",
                        VCF=" | ".join(f"{v['chr']}:{v['pos']}:{v['ref']}>{v['alt']}" for v in vcfs),
                        VV_protein=prot, Protein_matches_PDOT=match, VV_warnings=" || ".join(warns)[:500]))
        for v in vcfs:
            entries.append(((v["chr"], int(v["pos"]), v["ref"], v["alt"]), {
                "GENE": clean(row["Gene"]), "HGVSC": clean(source), "PDOT": clean(row["PDOT"]),
                "CLASS": clean(row["Classification"]), "AVG_VAF": fmt(row["Average VAF"]),
                "CORRECTED_HGVS": clean(fx["submit"])}))

# --- merge into the stage 3 VCF: one record per CHROM/POS/REF/ALT ----------------------------------
header, records = [], {}
drop = {clean(s) for s in fixes.loc[fixes["replaces_first_pass"] == "yes", "source"]}
for line in open("CancerData_variants.vcf"):
    if line.startswith("#"):
        header.append(line)
        continue
    f = line.rstrip("\n").split("\t")
    info = dict(kv.split("=", 1) for kv in f[7].split(";"))
    n = len(info["HGVSC"].split(","))
    rec = {"GENE": info["GENE"], **{k: info.get(k, ",".join(["."] * n)).split(",") for k in FIELDS}}
    keep = [j for j, h in enumerate(rec["HGVSC"]) if h not in drop]
    if len(keep) < n:
        print(f"removed stage 3 entry {[h for h in rec['HGVSC'] if h in drop]} at {f[0]}:{f[1]}")
    if keep:
        records[(f[0], int(f[1]), f[3], f[4])] = {"GENE": rec["GENE"], **{k: [rec[k][j] for j in keep] for k in FIELDS}}

n_merged = 0
for key, e in entries:
    rec = records.get(key)
    if rec is None:
        records[key] = {"GENE": e["GENE"], **{k: [e[k]] for k in FIELDS}}
    elif (e["HGVSC"], e["CORRECTED_HGVS"]) not in zip(rec["HGVSC"], rec["CORRECTED_HGVS"]):
        for k in FIELDS:
            rec[k].append(e[k])
        n_merged += 1

header.insert(len(header) - 1 - sum(h.startswith("##contig") for h in header),
              '##INFO=<ID=CORRECTED_HGVS,Number=.,Type=String,Description="Per HGVSC entry: the description '
              'actually submitted to VariantValidator after correcting the source HGVSC, or . if it was not '
              'corrected; see CancerData_variant_corrections.xlsx">\n')
order = {str(c): n for n, c in enumerate(list(range(1, 23)) + ["X", "Y", "MT"])}
with open("CancerData_variants_final.vcf", "w") as out:
    out.writelines(header)
    for (c, p, r, a), rec in sorted(records.items(), key=lambda x: (order.get(x[0][0], 99),) + x[0][1:]):
        info = [f"GENE={rec['GENE']}"] + [f"{k}={','.join(rec[k])}" for k in FIELDS[:-1]]
        if any(v != "." for v in rec["CORRECTED_HGVS"]):
            info.append(f"CORRECTED_HGVS={','.join(rec['CORRECTED_HGVS'])}")
        out.write("\t".join([c, str(p), ".", r, a, ".", ".", ";".join(info)]) + "\n")

# --- corrections workbook ---------------------------------------------------------------------------
log = pd.DataFrame(log, columns=["Original", "Gene", "Source_PDOT", "PDOT_used", "Category", "Submitted",
                                 "Rationale", "Result", "VCF", "VV_protein", "Protein_matches_PDOT", "VV_warnings"])
review = fixes.groupby("source", sort=False)["review"].first()
g = (log.groupby("Original", sort=False)
        .agg(lambda s: " | ".join(dict.fromkeys(str(x) for x in s if str(x) not in ("nan", ""))))
        .reset_index())
result_text = {"MAPPED": "In VCF", "EXCLUDED": "Excluded", "PARTIAL": "Partly in VCF (first change only)"}
changes = pd.DataFrame([VAF_CHANGE] + [{
    "Gene": r["Gene"], "Variant (source)": r["Original"], "Source PDOT": r["Source_PDOT"],
    "What changed": "HGVS description", "Before": r["Original"], "After": r["Submitted"] or "(not submitted)",
    "Category": r["Category"], "Why": r["Rationale"], "Where": "VCF INFO/CORRECTED_HGVS",
    "PDOT used (from report)": r["PDOT_used"], "Result": result_text.get(r["Result"], r["Result"]),
    "GRCh38 VCF": r["VCF"], "Review": review[r["Original"]] or "Not required"} for _, r in g.iterrows()])

xlsx = "CancerData_variant_corrections.xlsx"
with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
    changes.to_excel(xw, sheet_name="All changes", index=False)
    log.to_excel(xw, sheet_name="Corrections", index=False)
wb = load_workbook(xlsx)
for ws in wb.worksheets:
    for row in ws.iter_rows():
        for cell in row:
            cell.font = Font(name="Arial", size=10, bold=cell.row == 1)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
ws = wb["All changes"]
for col, w in zip("ABCDEFGHIJKLM", [9, 36, 20, 16, 36, 36, 24, 60, 30, 20, 14, 26, 30]):
    ws.column_dimensions[col].width = w
ws.cell(ws.max_row + 2, 1, "One row per source variant changed or left out. The 'Corrections' sheet has one row per "
        "submission, with VariantValidator's protein and warnings. Fixes are defined in variant_fixes.tsv."
        ).font = Font(name="Arial", size=10, italic=True)
wb.save(xlsx)

print(f"\n{len(entries)} corrected entries: {len(entries) - n_merged} new records, {n_merged} merged into existing "
      f"records; final VCF has {len(records)} records (one per genomic change)")
print(log["Result"].value_counts().to_string())
print("Protein check:", log["Protein_matches_PDOT"].value_counts().to_dict())

#!/usr/bin/env python3
"""
Convert every unique transcript:c. variant in the merged CancerData file
into a single, sorted VCF using the VariantValidator REST API.

Usage:
    python3 variants_to_vcf.py [input.xlsx] [output.vcf] [--build GRCh38|GRCh37]

Outputs:
    <output>.vcf          - one record per unique genomic variant
    <output>_failed.tsv   - variants VariantValidator could not map, with the reason
"""
import argparse
import time
import urllib.parse

import pandas as pd
import requests

API = "https://rest.variantvalidator.org/VariantValidator/variantvalidator"
BATCH = 50  # variants per request (pipe-separated)

p = argparse.ArgumentParser()
p.add_argument("input", nargs="?", default="CancerData_20261120_Final_with_transcripts.xlsx")
p.add_argument("output", nargs="?", default="CancerData_variants.vcf")
p.add_argument("--build", default="GRCh38", choices=["GRCh38", "GRCh37"])
args = p.parse_args()

# 1. Unique transcript:c. variants (skip rows with no transcript or no c.)
df = pd.read_excel(args.input, header=1)
df = df[(df["Transcript"] != "NOT FOUND") & df["CDOT"].astype(str).str.startswith("c.")]
df["HGVS"] = df["Transcript"].str.strip() + ":" + df["CDOT"].str.strip()
variants = df.drop_duplicates("HGVS").set_index("HGVS")
print(f"{len(variants)} unique variants to convert ({args.build})")

# 2. Query VariantValidator in batches
records, failed = {}, []
hgvs_list = list(variants.index)
start = time.time()
for i in range(0, len(hgvs_list), BATCH):
    batch = hgvs_list[i:i + BATCH]
    url = f"{API}/{args.build}/{urllib.parse.quote('|'.join(batch), safe='')}/raw"
    for attempt in range(3):
        try:
            r = requests.get(url, params={"content-type": "application/json"}, timeout=300)
            r.raise_for_status()
            data = r.json()
            break
        except Exception as e:
            print(f"  retry {attempt + 1} for batch {i // BATCH + 1}: {e}")
            time.sleep(10)
    else:
        failed += [(h, "API request failed") for h in batch]
        continue

    seen = set()
    for key, res in data.items():
        if not isinstance(res, dict) or "submitted_variant" not in res:
            continue
        hgvs = res["submitted_variant"]
        seen.add(hgvs)
        vcf = res.get("primary_assembly_loci", {}).get(args.build.lower(), {}).get("vcf")
        if not vcf:
            failed.append((hgvs, "; ".join(res.get("validation_warnings", [])) or "no genomic mapping"))
            continue
        k = (vcf["chr"], int(vcf["pos"]), vcf["ref"], vcf["alt"])
        records.setdefault(k, []).append(hgvs)
    failed += [(h, "not returned by VariantValidator") for h in batch if h not in seen]
    done = min(i + BATCH, len(hgvs_list))
    elapsed = time.time() - start
    eta = elapsed / done * (len(hgvs_list) - done)
    print(f"{time.strftime('%H:%M:%S')}  {done}/{len(hgvs_list)} done "
          f"({len(failed)} failed so far) - elapsed {elapsed / 60:.1f} min, ~{eta / 60:.1f} min left",
          flush=True)
    time.sleep(1)  # be polite to the public API

# 3. Write a sorted VCF
def fmt_vaf(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return "."  # non-numeric VAF
    return "." if pd.isna(f) else f"{f:.4f}"  # blank cells are read as NaN


chrom_order = {str(c): n for n, c in enumerate(list(range(1, 23)) + ["X", "Y", "MT"])}
with open(args.output, "w") as out:
    out.write("##fileformat=VCFv4.2\n")
    out.write(f"##reference={args.build}\n")
    out.write(f"##source=VariantValidator via {p.prog}; input {args.input}\n")
    out.write('##INFO=<ID=GENE,Number=1,Type=String,Description="Gene symbol">\n')
    out.write('##INFO=<ID=HGVSC,Number=.,Type=String,Description="Input transcript:c. description(s)">\n')
    out.write('##INFO=<ID=PDOT,Number=.,Type=String,Description="Protein change from input file">\n')
    out.write('##INFO=<ID=CLASS,Number=.,Type=String,Description="Classification from input file">\n')
    out.write('##INFO=<ID=AVG_VAF,Number=.,Type=Float,Description="Average VAF from input file">\n')
    for c in chrom_order:
        out.write(f"##contig=<ID={c}>\n")
    out.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n")
    for (chrom, pos, ref, alt), hgvs in sorted(records.items(), key=lambda x: (chrom_order.get(x[0][0], 99), x[0][1])):
        rows = variants.loc[hgvs]
        # Same encoding as clean() in fix_failed_variants.py: "," must be encoded because stage 1d splits on it
        clean = lambda s: str(s).replace(" ", "_").replace(";", "%3B").replace("=", "%3D").replace(",", "%2C")
        info = ";".join([
            f"GENE={clean(rows['Gene'].iloc[0])}",
            f"HGVSC={','.join(map(clean, hgvs))}",
            f"PDOT={','.join(map(clean, rows['PDOT']))}",
            f"CLASS={','.join(map(clean, rows['Classification']))}",
            f"AVG_VAF={','.join(fmt_vaf(v) for v in rows['Average VAF'])}",
        ])
        out.write(f"{chrom}\t{pos}\t.\t{ref}\t{alt}\t.\t.\t{info}\n")

fail_file = args.output.rsplit(".", 1)[0] + "_failed.tsv"
pd.DataFrame(failed, columns=["HGVS", "Reason"]).to_csv(fail_file, sep="\t", index=False)
print(f"Wrote {len(records)} VCF records to {args.output}; {len(failed)} failures in {fail_file}")

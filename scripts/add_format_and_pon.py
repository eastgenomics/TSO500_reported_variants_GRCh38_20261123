#!/usr/bin/env python3
"""
Make the final variant VCF ready for the bcftools filtering check:
  * adds a sample column with FORMAT/AF fixed at 0.06 (> 0.05, so FORMAT/AF < 0.05 never excludes),
  * sets FILTER to 'panel_of_normals' where the variant's CHROM/POS is a site in the panel of normals
    (any allele at that position), otherwise 'PASS'. Matching is on position, not the exact REF/ALT,
    because Mutect2 applies its panel of normals at site level (GATK CreateSomaticPanelOfNormals docs:
    it "uses the PoN to filter variants at the site-level"), and Sentieon TNhaplotyper2 does not
    document a different behaviour. Position matching can only flag more variants than allele matching,
    so it is the stricter choice for checking which reported variants a PON filter would remove.
  * writes a TSV of every PON hit, saying whether the allele also matched.

PON used: 001_Reference:/dynamic_files/panel_of_normals/1000g_pon.hg38.noChr.vcf.gz
          (project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7B3y422qkjZKjP)

Usage: python3 add_format_and_pon.py <input.vcf> <pon.vcf.gz> <output.vcf.gz>
"""
import sys

import pysam

FIXED_AF = 0.06
SAMPLE = "CancerData"
PON_ID = "project-Fkb6Gkj433GVVvj73J7x8KbV:file-JF8PPJ04kB7B3y422qkjZKjP"

src, pon_path, out_path = sys.argv[1:4]
pon = pysam.TabixFile(pon_path)
pon_contigs = set(pon.contigs)

header, records = [], []
for line in open(src):
    if line.startswith("##"):
        header.append(line)
    elif line.startswith("#CHROM"):
        chrom_line = line
    else:
        records.append(line.rstrip("\n").split("\t"))

header += [
    '##FILTER=<ID=PASS,Description="All filters passed">\n',
    f'##FILTER=<ID=panel_of_normals,Description="Site (CHROM/POS, any allele) found in panel of normals ({PON_ID})">\n',
    f'##FORMAT=<ID=AF,Number=A,Type=Float,Description="Placeholder allele fraction, fixed at {FIXED_AF} for every variant so the FORMAT/AF<0.05 filter never applies; real average VAF is INFO/AVG_VAF">\n',
]

exact, same_site = [], []
with pysam.BGZFile(out_path, "w") as out:
    out.write("".join(header).encode())
    out.write((chrom_line.rstrip("\n") + f"\tFORMAT\t{SAMPLE}\n").encode())
    for f in records:
        chrom, pos, ref, alt = f[0], int(f[1]), f[3], f[4]
        hit, near = False, []
        if chrom in pon_contigs:
            for row in pon.fetch(chrom, pos - 1, pos):
                p = row.split("\t")
                if int(p[1]) != pos:
                    continue
                if p[3] == ref and alt in p[4].split(","):
                    hit = True
                else:
                    near.append(f"{p[3]}>{p[4]}")
        gene = dict(kv.split("=", 1) for kv in f[7].split(";")).get("GENE", "")
        hgvs = dict(kv.split("=", 1) for kv in f[7].split(";")).get("HGVSC", "")
        if hit:
            exact.append((chrom, pos, ref, alt, gene, hgvs))
        elif near:
            same_site.append((chrom, pos, ref, alt, gene, hgvs, ";".join(near)))
        f[6] = "panel_of_normals" if hit or near else "PASS"
        out.write(("\t".join(f[:8] + ["AF", str(FIXED_AF)]) + "\n").encode())

base = out_path.replace(".vcf.gz", "")
with open(f"{base}_pon_hits.tsv", "w") as t:
    t.write("match\tFILTER_set\tCHROM\tPOS\tREF\tALT\tGENE\tHGVSC\tPON_allele\n")
    for r in exact:
        t.write("same_allele\tpanel_of_normals\t" + "\t".join(map(str, r)) + "\t\n")
    for r in same_site:
        t.write("same_position_different_allele\tpanel_of_normals\t" + "\t".join(map(str, r)) + "\n")

pysam.tabix_index(out_path, preset="vcf", force=True)
n_flag = len(exact) + len(same_site)
print(f"{len(records)} records; match mode = site; FILTER=panel_of_normals on {n_flag} "
      f"({len(exact)} same allele, {len(same_site)} same position / different allele)")

"""Add FORMAT/GT=0/1 to every record of a VEP-annotated VCF whose only FORMAT field is AF.
eggd_generate_variant_workbook crashes when the sample column is all-numeric
(AttributeError: Can only use .str accessor with string values, in columns.py format_fields).
Usage: python3 add_gt.py in.vcf.gz out.vcf   (then: bgzip -f out.vcf && tabix -f out.vcf.gz)"""
import gzip, sys
src, dst = sys.argv[1:3]
with gzip.open(src, "rt") as i, open(dst, "w") as o:
    for l in i:
        if l.startswith("##FORMAT=<ID=AF"):
            o.write('##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype (set to 0/1 for all records so the sample column is not all-numeric)">\n')
        if not l.startswith("#"):
            c = l.rstrip("\n").split("\t"); assert c[8] == "AF", c[8]
            c[8] = "GT:AF"; c[9] = "0/1:" + c[9]; l = "\t".join(c) + "\n"
        o.write(l)

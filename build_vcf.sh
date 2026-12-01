#!/usr/bin/env bash
# Build TSO500_reported_variants_GRCh38_20261123.vcf.gz from the source spreadsheets.
# Usage: ./build_vcf.sh [START_STAGE]   (see README.md)
set -eo pipefail
REPO=$(cd "$(dirname "$0")" && pwd)
S=$REPO/scripts
WORK=${WORK:-$REPO/work}
START=${1:-1a}
VCF=TSO500_reported_variants_GRCh38_20261123.vcf.gz

# Inputs on DNAnexus (not in git: the CancerData workbook contains specimen identifiers)
P=project-JG23Xp84p87J5fZ6pXPKy8k7          # 004_261123_TSO500_reported_variants_GRCh38
REF=project-Fkb6Gkj433GVVvj73J7x8KbV        # 001_Reference
CANCERDATA=$P:file-JG79xXj4p870VZvZ0ByY1ZVB # CancerData_20261120_Final.xlsx
PANGLH=$P:file-JG79xYQ4p878fy9yGXk0QKGP     # PAN_GLH_2_GU.xlsx
PON=$REF:file-JF8PPJ04kB7B3y422qkjZKjP      # 1000g_pon.hg38.noChr.vcf.gz
PON_TBI=$REF:file-JF8PPJ04kB7JxpQBFJ6yV9YF

mkdir -p "$WORK/logs" "$WORK/reference"
cd "$WORK"
run() { [[ "$1" > "$START" || "$1" == "$START" ]]; }

if run 1a; then
  echo "== 1a: download inputs and add transcripts"
  dx download "$CANCERDATA" -o CancerData_20261120_Final.xlsx -f
  dx download "$PANGLH" -o PAN_GLH_2_GU.xlsx -f
  python3 -W ignore "$S/add_transcripts.py" | tee logs/1_add_transcripts.log
fi

if run 1b; then
  echo "== 1b: correct FGFR4 VAF"
  python3 -W ignore "$S/fix_fgfr4_vaf.py" | tee logs/2_fix_fgfr4_vaf.log
fi

if run 1c; then
  echo "== 1c: convert to GRCh38 VCF with VariantValidator (~30 min)"
  python3 -u -W ignore "$S/variants_to_vcf.py" --build GRCh38 > logs/3_variants_to_vcf.log 2>&1
  tail -1 logs/3_variants_to_vcf.log
fi

if run 1d; then
  echo "== 1d: apply variant_fixes.tsv and resubmit (~5 min)"
  cp "$REPO/data/variant_fixes.tsv" .
  python3 -u -W ignore "$S/fix_failed_variants.py" > logs/4_fix_failed_variants.log 2>&1
  tail -5 logs/4_fix_failed_variants.log
fi

if run 1e; then
  echo "== 1e: add FORMAT/AF and panel_of_normals FILTER"
  dx download "$PON" "$PON_TBI" -o reference/ -f
  python3 -W ignore "$S/add_format_and_pon.py" CancerData_variants_final.vcf \
      reference/1000g_pon.hg38.noChr.vcf.gz "$VCF" | tee logs/5_add_format_and_pon.log
fi

echo "== check"
{
  bcftools view -H "$VCF" | wc -l
  bcftools query -f '%FILTER\n' "$VCF" | sort | uniq -c
  echo "records md5: $(bcftools view -H "$VCF" | md5sum | cut -d' ' -f1)"
} | tee logs/6_check.log
echo "Output: $WORK/$VCF"

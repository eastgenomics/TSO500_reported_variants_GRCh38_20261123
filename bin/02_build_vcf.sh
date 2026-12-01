#!/usr/bin/env bash
# Build the GRCh38 VCF of reported variants from the source spreadsheets (stages 1a-1g).
# Run bin/01_fetch_inputs.sh first. Every stage writes its stdout to work/logs/.
#
# Usage: bin/02_build_vcf.sh [START_STAGE]
#   START_STAGE  1a (default) .. 1g. After editing data/variant_fixes.tsv, run from 1d:
#                that skips the ~30 min VariantValidator first pass (1c).
set -eo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
source "$REPO/config/config.sh"
WORK=${WORK:-$REPO/work}
S=$REPO/scripts
START=${1:-1a}
cd "$WORK"
mkdir -p logs

run() { [[ "$1" > "$START" || "$1" == "$START" ]]; }

if run 1a; then
  echo "== 1a: add transcripts"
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
  echo "== 1d: correct and resubmit the failures (~5 min)"
  cp "$REPO/data/variant_fixes.tsv" .
  python3 -u -W ignore "$S/fix_failed_variants.py" > logs/4_fix_failed_variants.log 2>&1
  tail -5 logs/4_fix_failed_variants.log
fi

# 1e (panel of normals download) is done by bin/01_fetch_inputs.sh

if run 1f; then
  echo "== 1f: add FORMAT/AF and panel_of_normals FILTER"
  python3 -W ignore "$S/add_format_and_pon.py" CancerData_variants_final.vcf \
      reference/1000g_pon.hg38.noChr.vcf.gz "$VCF_NAME" | tee logs/6_add_format_and_pon.log
fi

if run 1g; then
  echo "== 1g: check"
  {
    bcftools view -H "$VCF_NAME" | wc -l
    bcftools query -f '%FILTER\n' "$VCF_NAME" | sort | uniq -c
    echo "body md5: $(bcftools view -H "$VCF_NAME" | md5sum | cut -d' ' -f1)"
  } | tee logs/7_check.log
fi

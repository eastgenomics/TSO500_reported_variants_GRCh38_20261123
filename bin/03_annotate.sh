#!/usr/bin/env bash
# Upload the VCF, annotate it with eggd_vep, add FORMAT/GT and upload the result.
#
# Usage: bin/03_annotate.sh SETUP
#   SETUP  original | cgp500   (defined in config/config.sh)
#
# Writes the IDs it creates to work/<SETUP>/ids.env, which bin/04_workbooks.sh reads.
# Set VCF_ID=file-xxx to reuse an already-uploaded VCF instead of uploading again.
set -eo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
source "$REPO/config/config.sh"
WORK=${WORK:-$REPO/work}
SETUP=${1:?usage: $0 original|cgp500}
case $SETUP in
  original) CONFIG=$ORIGINAL_CONFIG; BED=$ORIGINAL_BED ;;
  cgp500)   CONFIG=$CGP500_CONFIG;   BED=$CGP500_BED ;;
  *) echo "unknown setup: $SETUP" >&2; exit 1 ;;
esac
OUT=$WORK/$SETUP
DEST=$PROJECT:/runs/$RUN_ID
mkdir -p "$OUT"
cd "$WORK"

if [[ -z "$VCF_ID" ]]; then
  VCF_ID=$(dx upload "$VCF_NAME" --destination "$DEST/vcf/" --parents --brief)
  dx upload "$VCF_NAME.tbi" --destination "$DEST/vcf/" --parents --brief
fi
echo "VCF: $VCF_ID"

VEP_JOB=$(dx run "$VEP_APP" -ivcf="$PROJECT:$VCF_ID" -iconfig_file="$CONFIG" -ipanel_bed="$BED" \
    -inormalise=false -ibuffer_size=500 \
    --destination "$DEST/$SETUP/eggd_vep/" --name "eggd_vep_${SETUP}_$RUN_ID" -y --brief)
echo "eggd_vep job: $VEP_JOB"
dx wait "$VEP_JOB"
VEP_OUT=$(dx describe "$VEP_JOB" --json | jq -r '.output.annotated_vcf["$dnanexus_link"]')
echo "eggd_vep output: $VEP_OUT"

dx download "$PROJECT:$VEP_OUT" -o "$OUT/annotated.vcf.gz" -f
# The workbook app fails when the only FORMAT field is the numeric AF; GT=0/1 avoids that.
python3 "$REPO/scripts/add_gt.py" "$OUT/annotated.vcf.gz" "$OUT/annotated_GT.vcf"
bgzip -f "$OUT/annotated_GT.vcf" && tabix -f "$OUT/annotated_GT.vcf.gz"
GT_ID=$(dx upload "$OUT/annotated_GT.vcf.gz" \
    --path "$DEST/$SETUP/vep_annotation/${SETUP}_annotated_GT.vcf.gz" --parents --brief)
echo "GT VCF: $GT_ID"

cat > "$OUT/ids.env" <<EOF
RUN_ID=$RUN_ID
VCF_ID=$VCF_ID
VEP_JOB=$VEP_JOB
VEP_OUT=$VEP_OUT
GT_ID=$GT_ID
EOF
cat "$OUT/ids.env"

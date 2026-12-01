#!/usr/bin/env bash
# Run eggd_generate_variant_workbook on the annotated VCF, once per filter for the setup,
# then download each workbook and print the included/excluded counts from the job log.
#
# Usage: bin/04_workbooks.sh SETUP [FILTER ...]
#   SETUP   original | cgp500 (reads work/<SETUP>/ids.env written by bin/03_annotate.sh)
#   FILTER  names in filters/ (default: original -> original; cgp500 -> filter1 filter2)
set -eo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
source "$REPO/config/config.sh"
WORK=${WORK:-$REPO/work}
SETUP=${1:?usage: $0 original|cgp500 [FILTER ...]}; shift
case $SETUP in
  original) FILTERS=${*:-$ORIGINAL_FILTERS} ;;
  cgp500)   FILTERS=${*:-$CGP500_FILTERS} ;;
  *) echo "unknown setup: $SETUP" >&2; exit 1 ;;
esac
OUT=$WORK/$SETUP
source "$OUT/ids.env"          # GT_ID, RUN_ID from bin/03_annotate.sh
DEST=$PROJECT:/runs/$RUN_ID/$SETUP

JOBS=()
for F in $FILTERS; do
  python3 "$REPO/scripts/make_workbook_json.py" "$REPO/config/workbook_template.json" \
      "$PROJECT" "$GT_ID" "$OUT/workbook_$F.json" "$REPO/filters/$F.txt"
  J=$(dx run "$WB_APP" -f "$OUT/workbook_$F.json" \
      --destination "$DEST/workbook_$F/" --name "eggd_generate_variant_workbook_${SETUP}_${F}_$RUN_ID" -y --brief)
  echo "$F workbook job: $J"
  echo "WB_JOB_$F=$J" >> "$OUT/ids.env"
  JOBS+=("$F:$J")
done

for FJ in "${JOBS[@]}"; do
  F=${FJ%%:*}; J=${FJ#*:}
  dx wait "$J"
  X=$(dx describe "$J" --json | jq -r '.output.xlsx_report["$dnanexus_link"]')
  echo "WB_OUT_$F=$X" >> "$OUT/ids.env"
  dx download "$PROJECT:$X" -o "$OUT/${SETUP}_$F.xlsx" -f
  echo "== $F ($J -> $X)"
  dx watch "$J" --get-streams 2>/dev/null | grep -E 'Total (lines|variants)' | sed 's/.*STDOUT //'
done
cat "$OUT/ids.env"

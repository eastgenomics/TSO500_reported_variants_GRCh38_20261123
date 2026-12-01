#!/usr/bin/env bash
# Download the source spreadsheets and the panel of normals into work/.
# Usage: bin/01_fetch_inputs.sh
set -eo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
source "$REPO/config/config.sh"
WORK=${WORK:-$REPO/work}
mkdir -p "$WORK/reference"

dx download "$CANCERDATA_XLSX" -o "$WORK/CancerData_20261120_Final.xlsx" -f
dx download "$PANGLH_XLSX" -o "$WORK/PAN_GLH_2_GU.xlsx" -f
dx download "$PON_VCF" "$PON_TBI" -o "$WORK/reference/" -f

ls -l "$WORK"/*.xlsx "$WORK"/reference/

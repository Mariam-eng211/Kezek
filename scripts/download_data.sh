#!/usr/bin/env bash
# T2: download the smallest labelled Agriculture-Vision release (2020 paper, 2017 data).
# No AWS account needed. By downloading you accept the Agriculture-Vision Dataset
# Terms of Use (see DATA_LICENSE.md): non-commercial research only, never post the data.
#
# Sizes (listed Dec 2, 2026):
#   data2017_miniscale.tar.gz   1.88 GB   <- default, smallest labelled archive
#   data2019_miniscale.tar.gz   5.53 GB
#   data2018_miniscale.tar.gz  13.66 GB
# Usage: bash scripts/download_data.sh [2017|2019|2018]
set -euo pipefail
YEAR="${1:-2017}"
BASE="s3://intelinair-data-releases/agriculture-vision/cvpr_paper_2020"
HTTP="https://intelinair-data-releases.s3.amazonaws.com/agriculture-vision/cvpr_paper_2020"
mkdir -p data
cd data

fetch () {  # $1 = path under BASE, $2 = local name
  if command -v aws >/dev/null 2>&1; then
    aws s3 cp --no-sign-request "$BASE/$1" "$2"
  else
    # Same public bucket over plain HTTPS; -C - resumes a broken download
    curl -L -C - -o "$2" "$HTTP/$(echo "$1" | sed 's/ /%20/g')"
  fi
}

[ -f "Terms_of_Use.pdf" ] || fetch "Agriculture-Vision Dataset Terms of Use.pdf" "Terms_of_Use.pdf"
[ -f "data${YEAR}_splits.json" ] || fetch "Dataset/data${YEAR}_splits.json" "data${YEAR}_splits.json"
[ -f "data${YEAR}_miniscale.tar.gz" ] || fetch "Dataset/data${YEAR}_miniscale.tar.gz" "data${YEAR}_miniscale.tar.gz"

mkdir -p "av${YEAR}"
tar -xzf "data${YEAR}_miniscale.tar.gz" -C "av${YEAR}"
echo "Done. Now run: python scripts/inspect_data.py data/av${YEAR}"

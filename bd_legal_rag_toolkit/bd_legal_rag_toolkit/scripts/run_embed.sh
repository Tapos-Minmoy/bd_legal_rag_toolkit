#!/usr/bin/env bash
set -euo pipefail
DB=${1:-data/bronze/legal.db}
IDX=${2:-data/index}
python -m src.index.embed --db "$DB" --index "$IDX" --model BAAI/bge-m3

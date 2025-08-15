#!/usr/bin/env bash
set -euo pipefail

OUT_BDLAWS=${1:-data/raw/bdlaws}
OUT_GAZ=${2:-data/raw/gazette}
OUT_SC=${3:-data/raw/supremecourt}
DB=${4:-data/bronze/legal.db}

python -m src.fetchers.bdlaws_fetcher --out "$OUT_BDLAWS"
python -m src.fetchers.gazette_fetcher --out "$OUT_GAZ" --from 2023-01-01 --to 2025-08-15
python -m src.fetchers.sc_fetcher --out "$OUT_SC" --division high_court --max 500

python -m src.parsers.statute_parser --in "$OUT_BDLAWS" --db "$DB"
python -m src.parsers.gazette_parser --in "$OUT_GAZ" --db "$DB"
python -m src.parsers.judgment_parser --in "$OUT_SC" --db "$DB"

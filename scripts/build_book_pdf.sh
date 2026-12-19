#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
DOCS_DIR="${ROOT_DIR}/docs/book"
BUILD_DIR="${ROOT_DIR}/build"
OUTPUT_PDF="${BUILD_DIR}/era_book.pdf"

mkdir -p "${BUILD_DIR}"

# Concatenate chapters in order
BOOK_MD="${BUILD_DIR}/book_combined.md"
cat \
  "${DOCS_DIR}/ch01_getting_started.md" \
  "${DOCS_DIR}/ch02_types_and_expressions.md" \
  "${DOCS_DIR}/ch03_control_flow_and_tracks.md" \
  "${DOCS_DIR}/ch04_records_and_modules.md" \
  "${DOCS_DIR}/ch05_arrays_and_algorithms.md" \
  "${DOCS_DIR}/ch06_backstage_runtime.md" \
  "${DOCS_DIR}/ch07_c_interop.md" \
  "${DOCS_DIR}/ch08_error_handling_and_tooling.md" \
  "${DOCS_DIR}/ch09_projects_and_patterns.md" \
  "${DOCS_DIR}/ch10_lists_strings_and_daemon_runtime.md" \
  > "${BOOK_MD}"

PANDOC_OPTS=(
  "${BOOK_MD}"
  "-o" "${OUTPUT_PDF}"
  "--pdf-engine=xelatex"
  "-V" "papersize:a5"
  "-V" "mainfont=Liberation Serif"
  "-V" "geometry:margin=1.5cm"
  "-V" "toc"
)

pandoc "${PANDOC_OPTS[@]}"

echo "[book] Generated ${OUTPUT_PDF}"

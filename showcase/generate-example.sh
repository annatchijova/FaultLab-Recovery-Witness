#!/usr/bin/env bash
# Regenerate the read-only showcase example (showcase/case.json,
# showcase/verified.json) from a real, locally run investigation.
#
# This is the same case shown by showcase/index.html. Nothing here is
# hand-written case text pretending to be a run: a real cmake build runs,
# the CLI investigator runs against the real C++ bench, and the independent
# verifier rechecks the sealed result before it is written out.
set -euo pipefail
cd "$(dirname "$0")/.." || exit 1

cmake -S . -B build >/dev/null
cmake --build build >/dev/null

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

PYTHONPATH=python python3 -m recovery_witness.cli \
  --bench build/ecu_bench --fault power_drop \
  --case-id showcase-example --run-id showcase-example \
  --mechanic-observation 'Synthetic observation for host demonstration only' \
  --oracle-file "$TMP/private-oracle.json" \
  --output "$TMP/case.json" >/dev/null

python3 tools/verify_case.py "$TMP/case.json" > "$TMP/verified.json"
python3 -c 'import json, sys
v = json.load(open(sys.argv[1]))
assert v["valid"] is True
assert v["case_seal_ok"] is True
assert v["event_integrity_ok"] is True
assert v["event_linkage_ok"] is True' "$TMP/verified.json"

cp "$TMP/case.json" showcase/case.json
cp "$TMP/verified.json" showcase/verified.json
chmod 644 showcase/case.json showcase/verified.json

echo "showcase: wrote showcase/case.json and showcase/verified.json"

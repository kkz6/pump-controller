#!/usr/bin/env bash
# Run from the project root with KiCad CLI and KiCad's Python 3 on the host.
# GEOMETRY_PYTHON must provide Shapely 2. Generated reports go outside the PCB sources.
set -euo pipefail
: "${KICAD_PYTHON:?Set KICAD_PYTHON to the Python with KiCad pcbnew installed}"
geo="${GEOMETRY_PYTHON:-python3}"
dest="${1:-build/check-v3}"
mkdir -p "$dest"
baseline=hardware/v2/compact-main
main=hardware/v3/main
board="$main/pump-direct.kicad_pcb"
for version in v22 v3; do
    dir="$main"
    if [[ "$version" = v22 ]]; then dir="$baseline"; fi
    kicad-cli sch export netlist --format kicadxml -o "$dest/$version.xml" "$dir/pump-direct.kicad_sch"
done
python3 tools/v3/compare_nets.py "$dest/v22.xml" "$dest/v3.xml" "$dest/netlist-comparison.json"
"$KICAD_PYTHON" tools/v3/inspect_assembly.py "$board" "$dest/assembly.json"
"$KICAD_PYTHON" tools/v3/audit_power.py "$baseline" "$main" "$dest/power.json"
"$KICAD_PYTHON" tools/v3/check_vias.py "$baseline/pump-direct.kicad_pcb" "$board" "$dest/vias.json"
"$KICAD_PYTHON" tools/v3/verify_expander.py "$board" "$dest/u33.json" --netlist "$dest/v3.xml"
"$KICAD_PYTHON" tools/v3/verify_probe_packages.py "$board" "$dest/v3.xml" "$dest/probe-ics.json"
"$KICAD_PYTHON" tools/v3/check_usb.py "$board" "$dest/v3.xml" >"$dest/usb.json"
"$KICAD_PYTHON" tools/v3/return_plane.py "$board" >"$dest/return-paths.json"
"$KICAD_PYTHON" tools/v2/compare_routed_power.py hardware/main/pump-direct.kicad_pcb "$board" "$dest/relay-paths.json"
"$geo" tools/v2/projected_spacing.py "$board" "$main/pump-direct.kicad_pro" "$dest/spacing.json" --native-python "$KICAD_PYTHON"
for item in main panel; do
    file="$main/pump-direct"
    if [[ "$item" = panel ]]; then file="hardware/v2/panel/pump-panel-rev-f"; fi
    kicad-cli sch erc --severity-all --exit-code-violations --format json -o "$dest/$item-erc.json" "$file.kicad_sch"
    kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json -o "$dest/$item-drc.json" "$file.kicad_pcb"
done

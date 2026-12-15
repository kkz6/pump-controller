# Routed V2 verification

Open the [91 × 107 mm main PCB](../../../hardware/v2/routed-main/pump-direct.kicad_pcb) or [PCB and 3D review](../../../docs/3d/v2/routed/index.html). The [summary](summary.json) identifies the checked board, KiCad version, measurements and file digests.

| Check | Evidence |
| --- | --- |
| Complete main-board routing, design rules, creepage and schematic parity | [Native KiCad DRC](main-drc.json) |
| Main schematic and separate door panel | [Main ERC](main-erc.json) · [Door ERC](panel-erc.json) · [Door DRC](panel-drc.json) |
| All 242 footprints, pad assignments, package sides, component selections, marking checks, mounting-hole positions and supply track minimum widths | [Assembly and board comparison](assembly.json) |
| Relay pins and terminal numbering, identical 2.8 mm routes on both outer layers, power-module lands, layer count and thickness | [Power path comparison against R4](power.json) |
| Cross-layer copper separation with filled zones | [Spacing by electrical domain](spacing.json) |
| R4, final V2 and the 88 mm experiment, including USB, crystal and voltage sense | [Hash-bound design comparison](size-comparison.json) · [Sampled reference plane coverage](return-paths.json) |

The projection measures lateral spacing between different domains across every copper layer. KiCad separately checks the board using the unchanged R4 rules, including the 8 mm surface-creepage rule. The reports list the checks ignored by the inherited project configuration. Cabinet fit, insulation testing, thermal rise and switching under the intended load remain physical qualification steps.

## Repeating the checks

Run from the repository root with KiCad 10.0.8. The CAD analysis scripts use KiCad's Python with `pcbnew`. The cross-layer check additionally needs Shapely 2, SciPy and NumPy in the Python running that script. Put temporary reports outside the native project.

```sh
board=hardware/v2/routed-main/pump-direct
door=hardware/v2/panel/pump-panel-rev-f
reports=$(mktemp -d)
kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json -o "$reports/main-drc.json" "$board.kicad_pcb"
kicad-cli sch erc --severity-all --exit-code-violations --format json -o "$reports/main-erc.json" "$board.kicad_sch"
kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json -o "$reports/panel-drc.json" "$door.kicad_pcb"
kicad-cli sch erc --severity-all --exit-code-violations --format json -o "$reports/panel-erc.json" "$door.kicad_sch"
"$KICAD_PYTHON" tools/v2/inspect_routed_assembly.py "$board.kicad_pcb" "$reports/assembly.json"
"$KICAD_PYTHON" tools/v2/compare_routed_power.py hardware/main/pump-direct.kicad_pcb "$board.kicad_pcb" "$reports/power.json"
python3 tools/v2/projected_spacing.py "$board.kicad_pcb" "$board.kicad_pro" "$reports/spacing.json" --native-python "$KICAD_PYTHON"
```

Set `KICAD_PYTHON` to the executable in the local KiCad installation. The model files and footprint libraries used by the routed project are included alongside it.

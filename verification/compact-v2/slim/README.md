# V2.1 layout verification

The [checked main PCB](../../../hardware/v2/slim-main/pump-direct.kicad_pcb) measures **89 × 97.5 mm**. The [summary](summary.json) identifies the exact KiCad files, output hashes and measured dimensions. The [printable template](../../../docs/3d/v2/slim/fit-check.pdf) covers approximate cabinet fit and exact board mounting centres.

| Check | Result |
| --- | --- |
| [Main DRC and parity](main-drc.json) · [Main ERC](main-erc.json) | 0 violations, 0 unconnected items, 0 schematic mismatches |
| [Door DRC and parity](panel-drc.json) · [Door ERC](panel-erc.json) | 0 violations, 0 unconnected items, 0 schematic mismatches |
| [Assembly](assembly.json) | R4 inventory, sides and pad assignments preserved across 242 footprints. All 34 marker groups, 10 cathode bars and the C1 positive mark checked. |
| [Contact and power paths](power.json) | Two G5RL-1-E-HR DC5 relays, two 1711738 terminal blocks and RACM06E-05SK/277 retained. Six contact nets match R4 on both outer layers, with 2.8 mm tracks and no series vias. |
| [Projected separation](spacing.json) | Control to mains 8.3493 mm, control to relay contacts 8.1148 mm, relay contacts to mains 8.1148 mm. All three exceed the 8 mm design rule. |

KiCad 10.0.8 ran with zone refill, full track checks, schematic parity and the unchanged R4 project rules, including creepage. The native reports list inherited disabled checks. The independent projection measures lateral separation between copper shapes across all layers. It cannot establish insulation through the dielectric or across the surfaces of fitted parts.

## Routing changes

The [layout comparison](size-comparison.json) measures total track length across branches. The inlet signal fell from 148.34 to 20.94 mm. The voltage-sense route changed from 18.552 to 18.635 mm. The 0.5 mm neutral routing has no vias. The protected phase totals 105.17 mm, down from 126.80 mm on V2 and above the 82.36 mm R4 baseline.

Both crystal nets stay on the back with no vias and continuous sampled ground coverage. The USB data, buck switching and M_VINTA segments match the previous V2. The [outer-layer samples](return-paths.json) flag internal segments on USB_DM and M_VINTA. The [inner-layer samples](inner-reference.json) check those segments against their adjacent ground planes. Local gaps in ground coverage remain around transitions. These geometry checks do not measure USB signal quality or metering accuracy.

## Limits and repeatability

Keep the R4 six-layer, 1.6 mm FR-4 build with 1 oz outer copper. The geometry comparison preserves the design basis for the relay paths. It cannot establish a safe current or switching life for a particular starter. Confirm load type, inrush, contact duty, thermal rise in the closed cabinet and insulation before field use. See the [Omron G5RL data sheet](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5rl.pdf) and [R4 build specification](../../../manufacturing/README.md).

Run these commands from the repository root. Set `KICAD_PYTHON` to the Python installed with KiCad. The projection script uses Shapely 2, SciPy and NumPy.

```sh
board=hardware/v2/slim-main/pump-direct
door=hardware/v2/panel/pump-panel-rev-f
reports=$(mktemp -d)
for stem in "$board" "$door"
do
  name=$(basename "$stem")
  kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json -o "$reports/$name-drc.json" "$stem.kicad_pcb"
  kicad-cli sch erc --severity-all --exit-code-violations --format json -o "$reports/$name-erc.json" "$stem.kicad_sch"
done
"$KICAD_PYTHON" tools/v2/inspect_routed_assembly.py "$board.kicad_pcb" "$reports/assembly.json"
"$KICAD_PYTHON" tools/v2/compare_routed_power.py hardware/main/pump-direct.kicad_pcb "$board.kicad_pcb" "$reports/power.json"
python3 tools/v2/projected_spacing.py "$board.kicad_pcb" "$board.kicad_pro" "$reports/spacing.json" --native-python "$KICAD_PYTHON"
```

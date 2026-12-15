# V2.2 layout verification

15 December 2026 · KiCad 10.0.8 · [Main PCB](../../../hardware/v2/compact-main/pump-direct.kicad_pcb) · [Door PCB](../../../hardware/v2/panel/pump-panel-rev-f.kicad_pcb) · [Source and report hashes](summary.json)

The **84 × 92 mm** board is fully routed. Its 7,728 mm² area saves 949.5 mm² over V2.1 (10.94%) and 4,122 mm² over the printed R4 (34.78%). This revision preserves the relay contact hardware and copper. The exact starter duty, cabinet fit and thermal performance remain unverified.

| Check | Result |
| --- | --- |
| Main [DRC and parity](main-drc.json) · [ERC](main-erc.json) | Zero violations, unconnected items or schematic differences. ERC covers 19 sheets. |
| Door [DRC and parity](panel-drc.json) · [ERC](panel-erc.json) | Zero violations, unconnected items or schematic differences. ERC covers five sheets. |
| [Parts and markings](assembly.json) | R4 inventory, side and electrical pad assignments preserved across 242 footprints. Checked 34 marker groups, 10 diode cathode bars and the C1 positive mark. |
| [Relay and supply comparison](power.json) | K1/K2 Omron G5RL-1-E-HR DC5, J30/J35 Phoenix 1711738 and U1 RECOM RACM06E-05SK/277 retained. The six contact nets match R4, with all 24 original 2.8 mm segments on the outer layers and zero series vias. |
| [Copper separation across layers](spacing.json) | Control to mains 8.3493 mm, control to contacts 8.0851 mm, contacts to mains 8.1228 mm. The tightest point is the PROBE_L3_CLAMP via near CTRL_B_NO. |
| [KK Circuits and REV 2.2](signature.json) | Only the front silkscreen Gerber changed. All six copper layers, masks, paste, rear silkscreen, outline and drill output match the unmarked V2.2 after removing timestamps. [Rendered detail](../../../docs/3d/v2/compact/kk-circuits.png) |

The native checks included zone refill, schematic parity, all track errors and the unchanged R4 custom rules, including the live-to-control creepage rule. Each report lists the checks disabled in that project. The independent all-layer projection measures nominal lateral copper gaps against an 8 mm target. Its smallest margin is 0.0851 mm. This measurement cannot establish insulation through the stack or along the surfaces of fitted components. Review manufacturing tolerances, mounting insulation and actual hardware separately.

## What to check on a prototype

1. **Cabinet and hardware.** The [nominal model](../../../docs/3d/v2/compact/depth.json) spans 84 × 92.45 × 27.68 mm. J20 projects above the top edge. Print the [84 × 93 × 30 mm fold-up model](../../../output/pdf/v22-fit-check.pdf) at 100% and check its 50 mm scale. Allow additional room for supports, component tolerances, plugs, antenna lead, solder tails, insulation, wire bends, enclosure walls and door movement. Have a qualified electrician isolate the starter, verify absence of voltage and address stored energy before any physical check. [HSE safe isolation guidance](https://www.hse.gov.uk/electricity/faq.htm)
2. **Starter load.** Keep the [R4 six-layer, 1.6 mm FR-4 build with 1 oz outer copper](../../../manufacturing/README.md). Confirm what the START and STOP buttons actually switch. Check the contact duty, inrush, release behaviour and temperature rise with the intended load inside the closed cabinet. Contact geometry alone cannot establish suitability for direct motor or start-capacitor duty. [Omron G5RL data sheet](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5rl.pdf)
3. **USB-C.** All 17 USB nets match the schematic. The eight data sections stay on F.Cu with zero vias. USB_DP and USB_DM are 0.15 mm wide, the other sections are 0.20 mm. The [D+/D− routed length differences](usb.json) are 1.900 mm and 0.065 mm for the two connector orientations. Check programming and enumeration in both orientations. Route geometry alone cannot confirm impedance or signal quality.
4. **Metering.** Verify voltage accuracy and noise while the relays switch. Compared with V2.1, total M_VP copper increased from 18.635 to 25.018 mm with three vias retained. Both crystal traces remain unchanged on the rear layer without vias. Neutral uses 0.5 mm tracks without vias. [Track lengths and connectivity](size-comparison.json)

The [outer-layer samples](return-paths.json) found continuous adjacent ground along the sampled USB, crystal and BUCK_SW centrelines. M_VINTA retains the V2.1 route. The outer-layer test skips its In3.Cu segment, which the [inner-layer test](inner-reference.json) checks against In4.Cu. Small reference-plane openings remain near transitions, totalling about 1.07 mm on each checked layer. These samples use a spacing of at most 0.05 mm.

## Mounting clearance

The [mounting comparison](mounting.json) assumes round, concentric supports and 3.2 mm holes. H2 sits beside USB-C and H1 beside the mains connector. These are nominal mechanical margins to the edge and to nearby footprint bounding boxes. Negative values indicate overlap. Verify the actual support, head and washer diameters on both sides.

| Support diameter | H2 to board edge | H2 to USB-C courtyard box | H1 to J1 courtyard box |
| --- | ---: | ---: | ---: |
| 6 mm | 0.60 mm | 0.725 mm | 0.723 mm |
| 7 mm | 0.10 mm | 0.225 mm | 0.223 mm |
| 8 mm | −0.40 mm | −0.275 mm | −0.277 mm |

## Reproduce the main checks

Run from the repository root. Set `KICAD_PYTHON` to KiCad's Python interpreter. The projection script uses Shapely 2, SciPy and NumPy.
```sh
board=hardware/v2/compact-main/pump-direct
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

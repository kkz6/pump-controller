# V3.0 verification

15 December 2026 · KiCad 10.0.8 · [Main project](../../hardware/v3/README.md) · [Door panel](../../hardware/v2/panel/pump-panel-rev-f.kicad_pcb)

## Results

| Check | Result |
| --- | --- |
| Main [DRC](main-drc.json) and [ERC](main-erc.json) | Zero reported violations, open connections and schematic differences. 19 sheets. |
| Panel [DRC](panel-drc.json) and [ERC](panel-erc.json) | Zero reported violations, open connections and schematic differences. Five sheets. |
| [Schematic comparison](netlist-comparison.json) | All 747 V2.2 pin assignments accounted for. 742 pins in V3 after the specified remaps, merged supplies, removed NC pins and C76, and added U33 exposed pad. |
| [Assembly](assembly.json) | 240 footprints, 33 marker groups, 10 cathode bars and C1 positive mark. Unchanged project and custom rule files. |
| [Power path comparison with V2.2](power.json) and [relay comparison with printed R4](relay-paths.json) | Six layers, 1.6 mm board, identical protected copper on 38 nets. The six relay contact nets retain 24 outer segments at 2.8 mm with no vias. Minimum PSU_5V_RAW and +5V_CMD widths are 0.50 mm. |
| [Projected copper spacing](spacing.json) | Control to mains 8.3493 mm, control to contacts 8.1228 mm, contacts to mains 8.1228 mm. All three meet the 8 mm project rule. |
| [USB routes](usb.json) and [outer-layer reference samples](return-paths.json) | All 17 USB net pad lists match. Eight USB data nets run on the top with no vias. No sampled USB ground-plane gaps. Data length differences are 1.69 mm and 0.14 mm for the two plug orientations. |
| [U20 and U22](probe-ics.json) and [U33](u33.json) | Pin functions, pad mapping, body orientation and land geometry checked. The QFN exposed pad connects to VSS, has nine paste windows and is clear of drill holes. |

KiCad refilled the zones and checked all track errors, schematic parity and the configured creepage rule. The JSON reports enumerate inherited ignored checks. The projected distances are a second, planar screen across all copper layers. The display board is the unchanged V2 door design.

The USB check does not establish impedance or signal integrity. M_VINTA retains its original meter routing and the same approximately 1.07 mm of sample gaps near transitions as [V2.2](../compact-v2/compact/README.md). The outer-layer check skips its In3 segment. Check meter calibration, probe noise, USB behaviour, and actual load and temperature on assembled hardware.

## Manufacturer review before release

- The [drill screen](vias.json) compared both boards including same-net copper. All 434 V3 via drill holes clear the nominal SMT lands. Four pre-existing gaps are below the 0.15 mm review threshold. U11 pins 1 and 8 have only about 0.005 and 0.008 mm. C52 and C53 have 0.085 and 0.120 mm. These are nominal values before registration error. Confirm [resin filling and capping](https://jlcpcb.com/help/article/pcb-via-covering) or have the fabricator approve the mask and drill process before assembly. The PCB requests tenting on both sides.
- U20 has 0.40 mm pitch and 0.20 × 0.60 mm paste apertures. Ask the assembler to review paste release, stencil thickness and the U33 centre pad. The previous assembly settings need a fresh review. Confirm both sides and rotations in the placement preview, especially U20, U22, U33 and U36.
- Candidate sourcing codes are [U20 C2058192](https://jlcpcb.com/partdetail/TexasInstruments-TLV9004IRUCR/C2058192), [U22 C2651328](https://jlcpcb.com/partdetail/TexasInstruments-ADS1115IRUGR/C2651328), [U33 C639770](https://www.lcsc.com/product-image/C639770.html?whichImg=pcb) and [U36 C50714](https://www.lcsc.com/product-detail/C50714.html). Verify suffix, availability and total assembly price at quotation. No cost saving is assumed.

## Reproduce

Run from the repository root with KiCad 10 CLI on PATH. Set KICAD_PYTHON to KiCad's Python interpreter with pcbnew and GEOMETRY_PYTHON to a Python interpreter with Shapely 2. Reports and XML exports default to build/check-v3.

```sh
bash tools/v3/validate.sh
```

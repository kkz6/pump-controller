# Pump controller size study

15 December 2026 · Main PCB only · Baseline `8164342`

**The 84 × 92 mm option is now routed as [V2.2](../hardware/v2/README.md).** See its [final verification](../verification/compact-v2/compact/README.md) and [updated fit template](../output/pdf/v22-fit-check.pdf). The open links and gaps below describe the earlier placement trials.

Option A saves 10.9% of V2.1 area and keeps the ESP32, metering crystal, fuse and RECOM module at their existing coordinates. The smallest placement found, **77.5 × 93 mm**, saves another 6.5 mm of width at the cost of 1 mm of height. It requires more extensive work on both sides of the board. The [routed 89 × 97.5 mm V2.1](../verification/compact-v2/slim/README.md) is unchanged.

[Print both options at actual size](../output/pdf/v2-size-study-fit.pdf) · [84 × 92 KiCad view](3d/v2/size-study/84x92-placement.png) · [77.5 × 93 KiCad view](3d/v2/size-study/77_5x93-placement.png) · [Measurements and open nets](../verification/compact-v2/size-study/measurements.json)

## What each reduction costs

| PCB in mm | Area in mm² | Saved vs printed R4 | Saved vs V2.1 | Parts moved or rotated vs V2.1 | Open links before → after one pass | Smallest projected gap after pass |
|---|---:|---:|---:|---:|---:|---:|
| R4, 100 × 118.5 | 11,850 | Reference | — | — | — | — |
| V2.1, 89 × 97.5 | 8,677.5 | 26.8% | Reference | 0 | 0, fully routed | 8.1148 mm |
| 84 × 96 | 8,064 | 31.9% | 7.1% | 47 | 135 → 25 | 8.1148 mm |
| **A, 84 × 92** | **7,728** | **34.8%** | **10.9%** | **80** | **197 → 34** | **8.0082 mm** |
| 84 × 91 | 7,644 | 35.5% | 11.9% | 90 | Placement only | — |
| 80 × 96 | 7,680 | 35.2% | 11.5% | 67 | 197 → 61 | 8.0344 mm |
| **B, 77.5 × 93** | **7,207.5** | **39.2%** | **16.9%** | **118** | **315 → 80** | **8.1098 mm** |

Each routing trial started with surviving V2.1 copper after moving parts, removing conflicting tracks and clipping planes. The same experimental router attempted to reconnect separated pad groups. Different amounts of reusable copper affect the results. A link joins two disconnected groups on a net. The 80 × 96 pass left 61 such links and KiCad counted 63 unconnected items. The 84 × 96, A and B counts agree with KiCad. All four passes left dangling copper. A also had two copper slivers, B had one. These figures show where the existing routing breaks and cannot establish a minimum routable area.

## Why the two candidates differ

**A keeps the sensitive parts in place.** The contact banks slide up 4 mm from the 84 × 96 trial, along with their field tracks and terminal blocks. The inlet, relay drivers, surge protection and divider move to make room. J41 moves down beside the USB circuitry. The first pass left 34 links on 25 nets, including neutral, USB, probes, START and STOP. PROBE_L4 came within 8.0082 mm of the K2 NC track. Prioritize a wider separation here. The 84 × 91 placement needs ten more part moves for 1 mm and leaves only 0.14 and 0.16 mm between the R1 courtyard and the adjacent U1 and RV1 courtyards.

**B compresses both sides.** The left edge comes in 2.5 mm and the right edge 4 mm from the 84 × 96 trial. The relay banks move up 3 mm. The fuse, metering crystal and divider move inward. J41 sits between the RECOM and ESP32, with a nominal 0.8 mm body gap to the ESP32. Its mating housing and antenna lead still need a physical check. The first pass left 80 links on 55 nets, including MAINS_N, L_PROTECTED, M_VP, the meter bus, USB, START and STOP. The next routing attempt should reserve those routes before placing low-speed traces.

**Where another trim fails.** Moving B’s relay banks up another 0.25 mm with everything else fixed gave about 7.94 mm from J10 to the K1 NO track and 7.97 mm from R171 to the K2 NC track in a polygon screen. Both miss the 8 mm project rule. Omitting an unused CT connector alone leaves the inlet constraint. The 79 mm trial made by trimming the right side of 80 × 96 had 18 courtyard conflicts, seven pad-pair conflicts and six edge overhangs. B gained width by also repacking the left side.

## The space inside the starter

Print the [A4 templates](../output/pdf/v2-size-study-fit.pdf) at 100% and check the 50 mm line. The hole centres come from the actual trial placements. These outlines are for checking fit only. A qualified person should isolate the starter, prevent reconnection and verify it is de-energized before a physical check. See [HSE guidance on safe isolation](https://www.hse.gov.uk/electricity/faq.htm).

- **Tank plug.** Budget about 10 mm past the top edge. The [Phoenix 1803303 drawing, page 6](https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-5-g-381-1803303?type=pdf#page=6) suggests 18.7 mm mated versus 9.2 mm for the header. Add the modeled 0.56 mm overhang. Check the [1803604 plug](https://www.phoenixcontact.com/en-us/products/pcb-plug-mc-15-5-st-381-1803604?type=pdf) in hand. A is approximately 102 mm and B 103 mm along that axis before wire bends or relay leads.
- **Depth.** A first estimate is 28.2 mm using the [Littelfuse crimped 14 mm TMOV maximum of 22.5 mm, page 6](https://www.littelfuse.com/assetdocs/tmov-itmov?assetguid=bd475732-1071-4352-b8aa-f78b0007eb05#page=6), 1.6 mm PCB and the [V2.1 rear projection of 4.085 mm](../verification/compact-v2/slim/summary.json). The [RECOM module](https://recom-power.com/pdf/Powerline_AC-DC/RACM06E-K_277.pdf#page=7) is 16.7 mm tall. Fitted leads, wall thickness, the 5 V plug, insulating supports and door swing still need allowance. Check the real assembly. The KiCad images use simplified bodies for some parts.
- **Width.** The [R4 enclosure model](../mechanical/enclosure-r4/build.py) budgets 12 mm for a right-hand cable bay, 0.75 mm on the left and two 2.5 mm walls. Applying that geometry gives A a shell width of 101.75 mm and B 95.25 mm. With a protected side exit and a 0.75 mm gap on each side, the corresponding estimates are 90.5 and 84 mm. This moves 11.25 mm of space outside the shell. It only helps if the cabinet has a free channel there. Allow for J32, J21, USB service access, plug latches, strain relief and bend radii. No shell or cable path has been verified in the starter.
- **Hardware access.** Both retain 1.2 and 1.4 mm nominal gaps from the two relay terminal housings to their relay bodies. H2 has only 0.1 mm of lateral reserve for a 7 mm diameter post. Check support tolerances and the actual screwdriver path. The OLED and operator buttons remain on the separate door panel.

## Electrical limits and next checks

Both leading placements retain 242 parts and footprints including the existing two [Omron G5RL-1-E-HR DC5 relays](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5rl.pdf), Phoenix 1711738 terminals, RACM06E-05SK/277 and the CT footprint. All component values, board sides, pad assignments, orientation markers and six contact paths were checked against R4. Each contact path retains its two 2.8 mm segments on each outer layer, 24 total, with no series vias. Keep the [six-layer, 1.6 mm board and 1 oz outer copper](../manufacturing/README.md). No reductions in part ratings or spacing rules were assumed. No assembly-cost saving has been priced.

The two placement-only boards passed the original KiCad 10.0.8 geometry and schematic parity checks with 499 unconnected items each. Only the field tracks were retained for that check. The later routing passes used faster diagnostics with creepage omitted in scratch copies. The projected distances measure copper in XY across layers. They cannot establish insulation through the board or over fitted parts. Complete all routing, refill planes, repeat full DRC, ERC, parity, creepage, clearances, assembly, USB and metering return-path checks. Confirm switching duty, inrush and temperature rise in the closed cabinet for the actual starter. Preserving copper geometry alone cannot qualify a load.

The [A coordinates](../verification/compact-v2/size-study/84x92-placement.json) and [B coordinates](../verification/compact-v2/size-study/77.5x93-placement.json) record every footprint anchor, side and angle relative to the top left. They contain no manufacturing outputs.

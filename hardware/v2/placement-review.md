# Compact V2 placement review

**Not a routed PCB or manufacturing release.** This is a separate review project;
R4 hardware, assembly bundles and firmware remain unchanged.

The main board is **75 × 107 mm**, down from 100 × 118.5 mm: **32.3% less PCB area**.
The existing **60 × 45 mm panel F**, including its OLED and all five controls, is
assigned to the starter door rather than stacked over the main board. Its electrical
layout and interfaces are unchanged. A mounting carrier, insulated rear protection,
door sweep and moving-loom length still need qualification on the actual starter.

- [Editable main KiCad board](main/pump-direct.kicad_pcb)
- [Main schematic](main/pump-direct.kicad_sch)
- [Editable door panel](panel/pump-panel-rev-f.kicad_pcb)
- [Interactive PCB / 3D review](../../docs/3d/v2/index.html)
- [PCB placement image](../../docs/3d/v2/main-pcb.png)
- [3D overview](../../docs/3d/v2/v2-3d-overview.png)
- [Print-at-actual-size fit sheet](../../docs/3d/v2/fit-check-actual-size.pdf)
- [Verification evidence](../../verification/compact-v2/validation-summary.json)

## What was retained

All **242 main-board footprints**, exact component selections, values, DNP flags,
mounting sides, pad numbers/nets and the electrical sources are preserved. That
includes both purchased **Omron G5RL-1-E-HR DC5** relays, the **RECOM
RACM06E-05SK/277** module, all probe/metering circuitry and programming/service
inhibit hardware. No CT or other circuit has been deleted in this placement pass.
USB-C retains R4's data-only behavior; this pass does not add USB power.

Both Phoenix output terminal blocks retain **1 NO / 2 COM / 3 NC**. Each field net
retains its complete R4 route, translated rigidly with its relay and terminal,
using **2.8 mm tracks on both outer copper layers** and both physical terminals of
each relay contact. The six-layer stackup and existing clearance/creepage rules,
including the 8 mm LIVE-to-SELV and field-to-other-mains rules, are copied unchanged.
Pin-1 arrows, diode/LED cathode bars and C1's positive mark are retained and checked.

This preserves the existing **load-handling design provisions**, not a tested
board-current or arbitrary capacitor-switching rating. Reduced free area and new
routing can change thermal/EMI performance. Completed V2 needs its own physical
switching, thermal and insulation qualification. R4 itself remains a prototype.

## Review status

The native KiCad report has **0 geometry/clearance/silkscreen violations**, **0
schematic parity issues**, and the unchanged schematic has **0 reported ERC
violations under its existing check configuration**. All six field-contact nets
remain connected. **499 unconnected items remain elsewhere** because obsolete
power/logic/meter/probe tracks and plane fills were intentionally removed rather
than stretching old tracks across relocated components. Therefore a complete DRC
release gate does **not** pass. No Gerber/BOM/CPL replacement package was generated.

The small-part placement is provisional: decoupling, buck switching loops, USB
routing, metering accuracy and probe noise constraints must guide final routing
and may require further moves or an outline adjustment. The marker and clearance
checks do not replace these electrical-layout reviews.

## Thickness and fit

The native CAD model reaches approximately **23.6 mm above the PCB underside**.
With the existing 6.5 mm underside space, a 3 mm case floor, 25 mm lid standoffs
above the 1.6 mm PCB, and a 2.5 mm lid, a **38.6 mm enclosure-depth target** has
about 3 mm top clearance. This is **10 mm shallower** than R4's 48.6 mm enclosure;
it is a height budget, not an approved or printable enclosure design. The new
25 mm lid spacers differ from the old 35 mm ones. Rear-part clearance, manufacturing
tolerances, ventilation, cabinet mounting and all cable exits remain to be designed.
The PCB thickness itself remains 1.6 mm.

No starter free-space measurement is available. Use the 1:1 fit sheet and a depth
mock-up, allowing room for enclosure walls, mated connectors, wire bends and moving
door components, before choosing the final outline. Do this with the starter
isolated from power. The panel must have its own insulated mounting arrangement.

## Reproducing

Run from the repository root. `extract_geometry.py`, `build_layout.py`,
`prepare_presentation.py` and `verify_layout.py` use KiCad's bundled Python with
`pcbnew`. `place_compact.py` uses NumPy; `make_views.py` uses NumPy, Shapely-independent
trimesh, Matplotlib, Pillow and CairoSVG. The saved
`verification/compact-v2/placement.json` is the reviewed placement input.

1. `extract_geometry.py` exports the R4 component geometry.
2. `place_compact.py` refines a placement candidate; it does not route a board.
   Re-running it deliberately refines/resumes the saved candidate. Do not assume
   that a new candidate has the review results recorded for this snapshot.
3. `build_layout.py` builds the separate V2 project from the saved placement and
   checks component/pad-net preservation.
4. Run native KiCad ERC and complete PCB DRC with schematic parity, save JSON under
   `verification/compact-v2`, then run `verify_layout.py`. Its output explicitly
   reports the incomplete routing.
5. `prepare_panel_render.py` adds a nominal OLED envelope only to an ignored panel
   drawing copy for native KiCad rendering. It changes no electrical source.
6. `prepare_presentation.py` creates an ignored drawing-only copy with simplified
   reference text. It changes no electrical source. Export SVG and native 3D PNG/GLB
   views, then run `make_views.py` to create the review presentation and fit sheet.

Serve `docs/3d/v2` with a local HTTP server to use the browser review. The viewer
loads Google's pinned `model-viewer` library from a CDN; CAD files remain local.
The main power-body models are simplified envelopes. The door OLED uses only the
existing display solids added to a current export of panel F, not an old panel PCB.

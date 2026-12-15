# Pump controller V2.2

The **84 × 92 mm** main board saves 5 mm in width and 5.5 mm in height compared with V2.1. That saves **10.9% of V2.1 board area** and **34.8% of the printed R4 board area**. The OLED and five buttons stay on the separate 60 × 45 mm door panel.

- [KiCad project](compact-main/pump-direct.kicad_pro) · [Board](compact-main/pump-direct.kicad_pcb) · [Schematic](compact-main/pump-direct.kicad_sch) · [Door PCB](panel/pump-panel-rev-f.kicad_pcb)
- [Compare V2.2, V2.1 and the panel](../../docs/3d/v2/compact/index.html) · [PCB drawing](../../docs/3d/v2/compact/pcb.png) · [Assembled board](../../docs/3d/v2/compact/iso.png) · [GLB](../../docs/3d/v2/compact/main.glb)
- [Fold-up model and mounting template](../../output/pdf/v22-fit-check.pdf) · [KiCad checks and measured clearances](../../verification/compact-v2/compact/README.md)

The [KK Circuits signature](../../docs/3d/v2/compact/kk-circuits.png) sits between J35 and H3 on the front silkscreen. The KiCad group `KK Circuits` includes editable `REV 2.2` text. The [vector artwork](../../docs/3d/v2/compact/kk-circuits.svg) keeps the revision separate for later boards.

The tank terminal faces up. The inlet, USB-C and panel connections face right. Both relay terminal blocks face down. J41 now sits beside the USB circuitry. Both Omron relays, their six contact paths, the RECOM supply and all 242 footprints remain. Use the same six-layer, 1.6 mm stack with 1 oz outer copper. The R4 manufacturing files apply only to R4. V2.2 needs its own fabrication and placement files after engineering review.

The nominal assembly measures **84 × 92.45 × 27.68 mm**. Depth is unchanged. The fold-up template rounds up to 84 × 93 × 30 mm before supports, leads, housing and cables. Print at 100% and check the 50 mm scale. Verify the new mounting pattern, especially H2 beside USB-C, and the closed-door clearance on the actual isolated starter. Test the starter load and temperature rise before field use.

The [component consolidation study](../../docs/v2-integration-study.md) compares two future layouts with the signed board. The [routed V3.0 main board](../v3/README.md) implements the smaller U20, U22 and U33 packages and a dual Schmitt buffer.

## Previous V2.1 layout

The routed main board measures **89 × 97.5 mm**. It uses **10.9% less area than V2** and **26.8% less than R4**. The 60 × 45 mm door panel still carries the display and five buttons. Use the V2.1 files together. The earlier 91 × 107 mm board remains available below.

- [KiCad project](slim-main/pump-direct.kicad_pro) · [Editable PCB](slim-main/pump-direct.kicad_pcb) · [Schematic](slim-main/pump-direct.kicad_sch) · [Door PCB](panel/pump-panel-rev-f.kicad_pcb)
- [Compare boards in 3D](../../docs/3d/v2/slim/index.html) · [Top copper](../../docs/3d/v2/slim/pcb.png) · [Assembled board](../../docs/3d/v2/slim/iso.png) · [3D model](../../docs/3d/v2/slim/main.glb)
- [Fold-up model and mounting template](../../docs/3d/v2/slim/fit-check.pdf) · [KiCad checks and measured clearances](../../verification/compact-v2/slim/README.md)

### What moved in V2.1

J20 faces the top edge for the tank wiring. J21 moved next to the inlet circuit on the right, below USB-C and the door-panel connector. Both relay terminal blocks face the bottom edge. J41 turned 90° and its rear labels identify the three pins. The driver and flyback components sit closer to the relay coils. Both contact banks moved as complete units to preserve the R4 power paths.

All 242 footprints, electrical pad assignments and assembly sides are unchanged. The relays, terminal blocks, isolated module, layer count and copper specification described below apply to both compact revisions. The new placement changes the mounting pattern and component rotations, including an 80° orientation for crystal Y1. Generate placement files and fabrication data from the same checked board for any future build. Existing R4 production files still describe R4.

### V2.1 cabinet fit

The tank connector extends about 0.5 mm beyond the top edge. The modeled assembly is about **89 × 98 × 27.7 mm** before supports, plugs, wiring and enclosure walls. Keeping the existing parts leaves the depth unchanged. The paper mockup rounds depth up to 28 mm and uses that full depth over the whole board. Print both A4 pages at **100%** and measure the 50 mm scale. Check the door sweep and cable access with the starter isolated and made safe by a qualified electrician.

This is a layout prototype. A physical fit check, insulation review, metering checks, operating temperature and switching tests with the intended starter circuit remain open.

## Previous V2 layout

The compact main PCB measures **91 × 107 mm**. It uses **17.8% less area** than the 100 × 118.5 mm R4. The 60 × 45 mm operator panel mounts on the starter door and carries the OLED and all five buttons.

- [Editable routed PCB](routed-main/pump-direct.kicad_pcb) · [KiCad project](routed-main/pump-direct.kicad_pro) · [Schematic](routed-main/pump-direct.kicad_sch)
- [PCB and rotatable 3D viewer](../../docs/3d/v2/routed/index.html) · [PCB image](../../docs/3d/v2/routed/pcb.png) · [KiCad rendering](../../docs/3d/v2/routed/iso.png)
- [1:1 outline, component envelopes and four mounting holes](../../docs/3d/v2/routed/fit.svg) · [Door PCB](panel/pump-panel-rev-f.kicad_pcb)
- [Native check reports and power-path comparison](../../verification/compact-v2/routed/README.md)

### Power paths and copper

The two purchased Omron G5RL-1-E-HR DC5 relays, Phoenix 1711738 terminal blocks and RECOM RACM06E-05SK/277 supply use their R4 footprints. Each output exposes 1 NO, 2 COM and 3 NC. Each of the six contact nets connects both physical relay pins to the corresponding terminal using identical 2.8 mm geometry on each outer layer. The 24 original contact segments are intact, without series vias. Use the R4 build specification for the six-layer, 1.6 mm FR-4 board with 1 oz outer copper. [R4 fabrication specification](../../manufacturing/README.md)

V2 retains the component selection, pad assignments, copper stack and isolation rules. The assembled board’s permissible temperature rise and switching duty still require measurement with the intended starter load inside the closed cabinet. Relay contact ratings vary with the type of load and which contact is used. [Omron G5RL data sheet](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5rl.pdf)

### Why the earlier layout was 91 mm wide

This layout keeps the R4 metering IC, crystal, divider and filter components in position. Narrower trials at 90 to 88 mm could not fit all five relocated power and terminal parts with that analog placement and outward-facing wiring. A separate 88 × 107 mm layout connects the pads by moving the divider and changing the crystal routing. In the 88 mm trial with all pads connected, the voltage-sense net M_VP grew from 18.55 to 75.98 mm of total routed copper, and the oscillator input acquired two vias. The 91 mm layout keeps both clock legs on the rear layer and preserves the original 18.55 mm sense route. The earlier 75 × 107 mm placement still has incomplete routing. [Initial placement review](placement-review.md)

### Previous V2 physical fit

Print the fit drawing at actual size and check its 50 mm reference line. The CAD model extends approximately 23.6 mm above the board underside and 4.1 mm below it. Allow for insulated supports, case walls, mated plugs, wire bends and the door sweep. The four holes have moved since R4. Their positions and the left-edge overhang are shown on the fit drawing.

F1 and R1 retain their lead spacing and mount on the front. The rerouted L_PROTECTED net totals 126.8 mm across its branches, up from 82.36 mm on R4, with the same 0.5 mm width. R1 sits across from metering parts on the rear, so include a metering check as the enclosure warms during bring-up. Verify cabinet clearance on a de-energised starter. The envelope models do not include the wiring loom.

For V2.1 development, open `slim-main/pump-direct.kicad_pro` in KiCad. The `main` directory and placement-generation scripts belong to the preceding 75 mm study.

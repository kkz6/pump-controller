# KK Circuits · Pump controller V3.0

This routed prototype uses an **80 × 92 mm** main PCB and the existing [60 × 45 mm door panel](../v2/panel/pump-panel-rev-f.kicad_pcb). The board is 4 mm narrower than [V2.2](../v2/compact-main/pump-direct.kicad_pcb). The main assembly still measures **27.68 mm deep** in the nominal model.

[KiCad project](main/pump-direct.kicad_pro) · [PCB](main/pump-direct.kicad_pcb) · [Schematic](main/pump-direct.kicad_sch) · [BOM](main/bom.csv) · [Verification](../../verification/compact-v3/README.md)

[Compare V3.0 and V2.2](../../docs/3d/v3/index.html) · [Top copper](../../docs/3d/v3/pcb.png) · [Top view](../../docs/3d/v3/front.png) · [3D model](../../docs/3d/v3/main.glb) · [A4 fit check](../../docs/3d/v3/fit-check.pdf)

![KiCad rendering of the V3.0 assembly](../../docs/3d/v3/iso.png)

## Fit inside the starter

| Main board | Width × height | Area | Area V3 saves |
| --- | --- | ---: | ---: |
| Printed R4 | 100 × 118.5 mm | 11,850 mm² | 37.89% |
| V2.2 | 84 × 92 mm | 7,728 mm² | 4.76% |
| V3.0 | 80 × 92 mm | 7,360 mm² | — |

Print the two-page fit check at 100% and verify the 50 mm scale. The first sheet folds into an **80 × 93 × 30 mm** gauge. The second gives the new hole centres. The right mounts have moved. The [model bounds](../../docs/3d/v3/depth.json) include the tank connector overhang and exclude supports, cable bends, insulation barriers, mating connectors and door movement. U20 and U22 use simplified package envelopes. Have a qualified electrician isolate the starter and verify stored energy is discharged before a fit check.

The tank plug faces up. USB-C, the panel cable and the inlet connector exit on the right. Both relay terminals face down. J41 moved to the middle of the PCB above the relay area. Allow room to reach it from above. USB-C remains a service data connection. Bench power is still separate.

## Changes from V2.2

| Reference | New part | Change |
| --- | --- | --- |
| U33 | [MCP23017-E/ML](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP23017-Data-Sheet-DS20001952.pdf) | SSOP to 6 × 6 mm QFN. Remapped pins by function and tied exposed pad 29 to VSS. |
| U20 | [TLV9004IRUCR](https://www.ti.com/lit/ds/symlink/tlv9004.pdf) | 2 × 2 mm quad amplifier on the back. Pin numbers follow the RUC drawing. |
| U22 | [ADS1115IRUGR](https://www.ti.com/lit/ds/symlink/ads1115.pdf) | 1.5 × 2 mm converter. The existing multiplexer, probe inputs and measurement method stay in place. |
| U36 | [SN74LVC2G17DCKR](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf) | A dual Schmitt buffer replaces U35 and U36. C77 remains as local bypass. C76 is removed. |

There are **235 nominal placements**, down from 237, after excluding four mounting holes and DNP R2. C73 moved to the front beside U33. C86, R86 and R87 moved to the back beside U36. The smaller U21 alternative and the integrated probe ADC from the [study](../../docs/v2-integration-study.md) were deferred due to supply and validation risks. No firmware API or pin assignment changes are intended.

The two U36 channels now share one package and supply. One reports the panel STOP return upstream of Q50, the other conditions the clear signal. This indication cannot verify motor current, relay contact position or actual coil voltage. The watchdog, reset supervisor, hardwired STOP and service inhibit remain separate. Validate power-up, loss of supply, reset and STOP behaviour on the bench before motor use.

## Before fabrication

V3.0 retains the bought Omron G5RL-1-E-HR DC5 relays, Phoenix 1711738 terminals and RECOM RACM06E-05SK/277 supply. The [power comparison](../../verification/compact-v3/power.json) checks the saved geometry. Actual switching duty, inrush, isolation, temperature rise and fit in the closed starter still require physical validation. Direct switching of a motor start capacitor has not been qualified.

Review the [four close vias, stencil and package orientations](../../verification/compact-v3/README.md) with the assembler. Obtain a current quote for these exact parts. Generate new Gerbers, BOM and placements from this revision after review. Older manufacturing ZIPs belong to different boards.

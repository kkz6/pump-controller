# Compact board verification

Start with the [V2.1 checks for the 89 × 97.5 mm main board and door panel](slim/README.md). The [summary](slim/summary.json) includes the PCB checksum and validation results.

## Earlier layouts

The [routed V2 evidence](routed/README.md) covers the 91 × 107 mm board. The files listed below document the earlier 75 × 107 mm placement study.

- `baseline-geometry.json`: actual R4 footprints/pads and nominal packing envelopes.
- `placement.json`: saved 75 × 107 mm placement candidate used to build this snapshot.
- `preservation-check.json`: exact component/pad-net/side preservation and translated
  2.8 mm outer-layer relay contact paths.
- `main-erc.json`: native ERC report using the unchanged source check configuration.
- `main-drc.json`: full native PCB DRC with schematic parity; **499 unconnected items
  remain**, despite no reported geometry/clearance/silkscreen violations.
- `validation-summary.json`: assembly marker, electrical-source preservation,
  field-route continuity and release-blocker checks tied to the board hash.
- `view-manifest.json`: hashes of generated views and an unapproved enclosure-depth budget.

The 8 mm separation rules remain enabled, but final copper planes and the relocated
power/logic/meter/probe routes have not been designed. Clearance results on this
partially routed board do not establish final-board isolation, signal integrity,
thermal performance, capacitor-switching ability or fit inside the actual starter.

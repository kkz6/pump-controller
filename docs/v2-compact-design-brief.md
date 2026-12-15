# V2 compact controller proposal

This is the original architecture proposal from 12 December 2026. The
[routed V2.1 prototype](../hardware/v2/README.md) and its
[verification results](../verification/compact-v2/slim/README.md) supersede the
placement estimates below. The R4 production files remain unchanged.

## Objective

The assembled R4 box is too large for the user's starter. Prioritise small installed
volume and lower total cost. The user has no measured free-space envelope yet;
therefore no proposed board dimension establishes fit in the starter.

Baseline from the repository:

- R4 main PCB: 100 × 118.5 mm, six copper layers.
- Panel F: 60 × 45 mm, two copper layers.
- Version B closed enclosure: 117.8 × 125 × 48.6 mm.
- Panel is stacked over the main PCB, with a 35 mm spacer arrangement.
- Main-board model's tallest component envelope reaches 23.59 mm above the PCB
  underside. Removing the panel alone cannot make this main assembly 10–15 mm thick.
- A 12 mm side bay is reserved for the panel loom in the existing box.

Sources: ../README.md, ../mechanical/enclosure-r4/README.md,
../mechanical/enclosure-r4/build.py and ../mechanical/enclosure-r4/out/manifest.json.

## Recommended first architecture

Keep one compact main PCB and one separately mounted operator panel. Mount the
panel on the starter door if its sweep and back clearance permit; provide an
insulated rear cover. Do not stack it over the tall mains parts. Keep the isolated
AC/DC supply and both relay outputs on the main board for the first placement trial
to avoid adding a third assembled PCB and extra harnesses.

The panel relocation is a V2 proposal, not an already approved change to the user's
ordered Version B enclosure. Compare the installed volume of both parts together.
The radio antenna still needs an appropriate position outside the metal cabinet.

Arrange the main PCB into contiguous mains-input/metering, isolated logic/probes,
and relay-contact zones. Put field-wire entries on accessible edges with screwdriver
access and wire-bend space included. Trial an elongated outline as well as a compact
rectangle; the smallest area need not be the best fit among the existing capacitors,
meters, contactor and moving door parts.

Retain the already purchased G5RL relays and RECOM module in the baseline placement.
This preserves their purchase value but is not a claim that they deliver the
absolute minimum possible product size. G5RL-1-E-HR bodies are 29 × 12.7 × 15.7 mm
maximum, excluding protruding leads, according to the manufacturer drawing:
https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5rl.pdf

## Changes to evaluate

| Change | Benefit | Condition / tradeoff |
| --- | --- | --- |
| Separate door panel instead of stacking | Removes a major enclosure-depth constraint | Door sweep, insulated cover and flexing loom must be checked |
| Compact main-board placement and accessible edge connectors | Less area and less internal cable-bay volume | Include mated plugs, tools and bends, not just bare footprints |
| Four-layer layout trial | Potential fabrication saving | Compare actual quotes; retain adequate grounding, isolation and routability |
| Small SMD parts on both sides only in suitable logic regions | Can reduce footprint | Compare two-sided assembly cost and underside mechanical clearance |
| Omit unused CT function in the V2 requirements | Removes an unused connector and associated circuitry where possible | No current, real-power or current-based dry-run/running feedback without another sensor; voltage measurement still needs its own circuitry |
| Voltage-only measurement redesign | May reduce metering BOM and isolation-related circuitry | Separate engineering task: retain isolated user/probe/USB interfaces and define voltage accuracy first; not achieved merely by deleting the CT connector |
| Smaller pilot relays | Potentially smaller board and lower component cost | Only for a verified coil/control-input load; not an assumed substitute for capacitor switching; preserve two changeover outputs if still required |
| USB-C bench power as well as data | Removes the separate bench-power breakout/lead requirement | Protected source selection, no backfeed and hardware actuation inhibit during service are required |

Use the present relays as the baseline until the actual START-button current path,
coil voltage, pickup/holding VA and capacitor-disconnect arrangement are established.
The motor's 1.5 HP rating alone does not determine command-relay requirements.

Do not substitute a transformerless capacitive supply to save space. Preserve the
isolated supply, hardwired STOP/overload path, watchdog/arming behavior, service
inhibit, connector polarity markings and mains segregation. More copper layers do
not justify less isolation distance; moving tall parts to the rear usually adds
assembly depth and requires a new metal-backplate clearance check.

## Cost and fit gates before another order

1. Establish the retained functions: tank levels, inlet detection, voltage sensing,
   two relay outputs with COM/NO/NC, display/buttons and wireless control. CT remains
   excluded unless the user changes that requirement. Do not silently remove voltage
   or water-probe functions to meet a size goal.
2. Produce placement-only alternatives with existing purchased major parts and,
   separately, a verified control-input relay option if applicable. Report board,
   complete enclosure and cable-access dimensions separately.
3. Make a 1:1 cardboard/cheap printed volume mock-up including connectors and wires.
   Check mounting, door closure/sweep and service access in the actual starter while
   de-energised. Resolve fit before routing/releasing another board.
4. Compare total installed BOM, assembly, PCB, panel, harness and enclosure cost.
   Include two-sided assembly fees or extra-board costs where applicable; do not
   assume a smaller bare PCB makes the complete controller cheaper.
5. Complete the selected schematic/PCB, ERC/DRC, isolation/creepage, manufacturer land
   patterns, assembly orientation checks and complete 3D interference review.
6. Bench-test the prototype, then qualify the exact starter interface and cabinet
   temperature/EMI behavior. Keep the existing R4 hardware for firmware and sensor
   bring-up rather than discarding it solely because its enclosure does not fit.

No numerical size or cost saving is promised until placement, quotes and physical
fit checks support it.

# KK Circuits · Can fewer parts make the controller smaller?

15 December 2026 · [Signed V2.2 board](../hardware/v2/compact-main/pump-direct.kicad_pcb) · [Measured boxes and trial coordinates](../verification/compact-v2/integration/measurements.json)

**Try an integrated probe converter if reducing part count matters most. For another small, low-cost build, start with the smaller I/O expander and keep the current probe electronics until the new ADC can be sourced and tested.** The two approaches buy similar room near the panel connector. The signed 84 × 92 mm circuit remains unchanged. The subsequent [80 × 92 mm V3.0 prototype](../hardware/v3/README.md) combines the smaller U20, U22 and U33 packages with the dual Schmitt buffer and retains U21.

## What takes up room

The [main BOM](../hardware/v2/compact-main/bom.csv) has 242 footprints. Four are mounting holes and R2 is an unpopulated preload, leaving **237 nominal electronic and connector placements**, including locally fitted parts. The four probe sheets have 84 entries, including J20 and J21. Their electronics occupy about 272 mm² on the front and 396 mm² on the rear in this footprint screen.

Just five front parts occupy about **1,933 mm²**, equivalent to a quarter of the board area. Those are the bought RECOM U1, both Omron relays and both three-way relay terminals. The study retains them, the 2.8 mm outer contact copper, the six-layer board, USB-C service functions, hardwired STOP, re-arm logic, cable protection and the project's isolation rules. Reducing the logic area leaves the 27.68 mm nominal assembled depth essentially unchanged.

## Two local placement trials

![Existing J32 placement and two alternative package arrangements](../verification/compact-v2/integration/connector-trial.svg)

The comparison includes U20, U21, U22, U33, C103, C104, R106–R109 and R114, plus replacements. Areas are sums of rectangular placement envelopes on each face. Opposite sides can overlap. Neither column represents a reduction in PCB area.

| Option | Parts in group | Front area | Rear area | Front space recovered | Parts obstructing J32 before moving its neighbours |
|---|---:|---:|---:|---:|---:|
| Signed V2.2 | 11 | 192.4 mm² | 53.0 mm² | — | 6 |
| A · Smaller packages | 11 | 97.7 mm² | 20.3 mm² | 94.7 mm² | 5 |
| B · Integrated probe ADC | 6 | 86.3 mm² | 10.9 mm² | 106.1 mm² | 4 |

**What the test shows.** Moving J32 left 2 mm hits four common obstacles, C121, C125, R116 and R133. The existing U21 and C103 also obstruct it. Both alternatives fit the immediate neighbours after moving the four common parts by 1.25–4.19 mm and, in A, moving C103 by 4.07 mm. Even the current parts fit as rectangles if U21 turns and C103 moves 7.65 mm. That move puts the bypass placement in question. Consolidation buys room for routing and decoupling, without proving that it is necessary to move J32.

An **80 × 92 mm** trial would save 4.76% of V2.2 area. Trimming 2 mm off each side intersects 16 current footprint boxes, including J1, F1, J10, J40, J21, J32 and both right-hand mounting holes. Each edge needs its own connector and cable-access check. On the [previous 77.5 × 93 mm trial](../verification/compact-v2/size-study/measurements.json), 32 of the 80 remaining links involved probe or selector nets. Five were on MUX_A0–A2. B eliminates those signals, while the other connections still need routing. The earlier trial was also 1 mm taller.

### A · Same electronics in smaller packages

- **U33 first.** The [MCP23017-E/ML](https://ww1.microchip.com/downloads/en/DeviceDoc/20001952C.pdf#page=28) uses a 6 × 6 mm QFN. A trial 7.2 × 7.2 mm box recovers about 50.6 mm² on the front by itself. The I²C programming model stays the same. Rework the pin map, exposed pad and paste pattern.
- **U20, U21 and U22.** The [TLV9004 RUC](https://www.ti.com/product/TLV9004), [TMUX1208 RSV](https://www.ti.com/product/TMUX1208) and [ADS1115 RUG](https://www.ti.com/product/ADS1115) use much smaller packages. Trial boxes were 3.3 × 3.3, 3.2 × 3.9 and 3.25 × 3.0 mm respectively. These are provisional assembly allowances. A 0.4 mm pitch with 0.2 mm wide lands leaves exactly the project's 0.2 mm copper clearance along a row. Verify corner spacing, fan-out, solder mask and assembly rules before selecting these packages. See the TI examples for [U20](https://www.ti.com/lit/ds/symlink/tlv9004.pdf#page=108) and [U21](https://www.ti.com/lit/ds/symlink/tmux1208.pdf#page=32).

### B · Replace the separate channel selector and ADC

Use the smaller U20 and U33 from A. Replace the TMUX1208 and ADS1115 with **one [TI ADS112C14](https://www.ti.com/product/ADS112C14)**, a 16-bit I²C converter with an internal input selector. Reserve 4.5 × 4.5 mm for the 3 × 3 mm WQFN and three local 0603 capacitors. The [TI data sheet](https://www.ti.com/lit/gpn/ADS112C14) covers supply bypass, reference stability and the shared AIN7/DRDY pin.

- Four tank levels, inlet, two excitation monitors and bias consume all eight inputs. Use bias as the negative signal input for differential samples, use the internal voltage reference and poll conversion status. Check switching and settling at the actual probe impedances. The present U22 also has a separate tank-drive monitoring path. Preserve that diagnostic in the sampling schedule.
- Two ICs, three selector pulls R106–R108, R109, R114 and two local bypasses give nine current parts. One converter and three capacitors give four in the proposed circuit. That saves **five placements** and releases three ESP32 selector GPIOs if no extra filtering or buffers are required. R109 currently pulls up an ADC ready pin that does not reach the processor.
- Retain U20's bias and excitation drivers. Revisit the old mux buffer and R110–R113/C110–C113 filters before committing to a count. Keep electrode current limiting, DC blocking, clamps and cable protection. Compare wet/dry thresholds, simultaneous wet probes, open or shorted leads, long cables, stale samples, reference faults and relay interference with V2.2.

### Supply and cost check

These are indicative distributor snapshots in USD, excluding freight and assembly. They do not establish JLC assembly inventory or a saving on the whole board.

| Item | What the listings showed |
|---|---|
| U33, quantity one | [SSOP](https://www.lcsc.com/product-image/C506653.html) $1.8421 versus [QFN](https://www.lcsc.com/product-image/C639770.html?whichImg=pcb) $2.0650. About $0.22 extra. |
| U22, quantity one | [Current ADS1115](https://www.lcsc.com/product-image/C37593.html) $1.40 versus [RUG](https://www.lcsc.com/product-image/C2651328.html) $2.00. |
| U21 and B | [Small TMUX1208](https://www.lcsc.com/product-image/C2673274.html) showed zero stock. [ADS112C14IRTER](https://www.digikey.com/en/products/detail/texas-instruments/ADS112C14IRTER/29715145) was listed at $6.16 for one and zero stock. [JLC C53283826](https://jlcpcb.com/partdetail/TexasInstruments-ADS122C14IRTER/C53283826) is the 24-bit ADS122C14 variant. Check stock and data format separately. |

### Other ways to combine parts

| Candidate | Possible reduction | Engineering decision |
|---|---:|---|
| [SN74LVC2G17DCKR](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf), [LCSC](https://www.lcsc.com/product-image/C50714.html) | 2 placements | Combine U35/U36 and two bypasses into one dual Schmitt buffer with one local bypass. They are about 25 mm apart today. Check the longer sensitive signal path and common fault behaviour. |
| [TPSM828214SILR](https://www.ti.com/product/TPSM82821/part-details/TPSM828214SILR) | 1 | Combines U2 and L1 with a fixed 3.3 V, 1 A module. Keep RECOM U1 and verify the 2.4–5.5 V input range, startup, bypassing and heat. [LCSC](https://www.lcsc.com/product-image/C2876792.html?whichImg=sch) showed zero stock. |
| [STM6822SWY6F](https://www.st.com/resource/en/datasheet/stm6822.pdf#page=23) | 2 | Could combine U30/U32 and their bypasses. Keep the independent devices for now. The reset release time differs, and a shared failure can affect both functions. Requalify watchdog, STOP, brownout and re-arm before any switch. |
| [ADE9112](https://www.analog.com/en/products/ade9112.html) | Two major ICs become one | Replaces U10/U11 with an isolated ADC and isolated power. It loses the existing meter's register-level measurements. Requires RMS computation, new clock and analog scaling, calibration, EMI and isolation review. Its current channel accepts only ±31.25 mV peak. [ADI data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ade9103-ade9112-ade9113.pdf#page=24) |

**Feedback finding.** The [BOM](../hardware/v2/compact-main/bom.csv) describes U35 as sensing actual coil supply. The [PCB](../hardware/v2/compact-main/pump-direct.kicad_pcb) and [relay net checks](../tools/check_relay_revision.py) show R86 sensing STOP_RETURN at J32.2 upstream of Q50. The resulting INTERLOCK_OK indicates permission. It cannot confirm K1 coil voltage, contact position or motor rotation. Keep the original STOP and overload path independent. Leaving out the CT removes one way of independently checking the motor load.

**Scope.** The screen used KiCad courtyard bounding boxes, or footprint bounds where unavailable. Rectangular approximations can intersect even when exact shapes pass DRC, as C20 and U33 do by 0.015 mm in the baseline boxes. Alternatives used assumed package allowances and a 0.25 mm search grid for neighbouring parts. They have no routed PCB, verified isolation, demonstrated enclosure fit or production approval. Actual current, inrush and thermal capacity still require testing in the intended installation.

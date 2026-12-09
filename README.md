# Hello Fairy two-wire data protocol

A reverse-engineered description of the data sent from a **Hello Fairy** Bluetooth controller to its
addressable fairy-light bulbs, decoded from logic-analyzer captures of the controller's output.

**Summary:** the line idles high at about 25 V. Data is sent by pulling it low briefly, and the length
of each high carries the bit (200 µs = `0`, 400 µs = `1`), MSB first. Frames either set the whole string
to one colour (`1B RR GG BB`) or set one bulb (`33 3F AA RR GG BB`). There is no checksum. Effects and
custom patterns are rendered by the controller and streamed to the bulbs one bulb at a time.

This covers only the wire between the controller and the bulbs. For the Bluetooth side (phone or Home
Assistant to controller), see [Related](#related).

## Contents

- [Hardware](#hardware)
- [How it was captured](#how-it-was-captured)
- [Bits](#bits)
- [Groups, framing and padding](#groups-framing-and-padding)
- [Frame types](#frame-types)
- [Worked example: `1B FF 00 00`](#worked-example-1b-ff-00-00-full-red)
- [How the controller uses the frames](#how-the-controller-uses-the-frames)
- [Chained strands](#chained-strands)
- [Open questions](#open-questions)
- [Repository layout](#repository-layout)
- [Related](#related)

## Hardware

- **Controller:** a Hello Fairy BLE controller (the small inline box between the power supply and the
  lights, controlled from the Hello Fairy phone app or from Home Assistant).
- **Lights:** a 50-bulb strand of addressable RGB "fairy light" bulbs on a **two-wire** cable. The same
  two wires carry both power and data: there is no separate data line.
- **Signal:** the controller's output idles at about **25 V DC**. Data is sent by pulling the line down
  from that level for a few tens of microseconds at a time.

## How it was captured

The line was tapped with a resistor divider into a cheap 24 MHz fx2lafw-class USB logic analyzer, on
channel D0, recorded with `sigrok-cli` on a laptop.

> **Warning:** do not connect a logic analyzer straight to the light string. The line sits at about
> 25 V, and a typical 3.3 V / 5 V logic analyzer input will be damaged. Use a divider like the one
> below and measure its output with a multimeter before connecting the analyzer.

```
  controller output (+, ~25 V idle) ──┬────────────── to the bulbs
                                      │
                                    [47k]
                                      │
                                      ├────────────── analyzer D0  (~2.7 V idle)
                                      │
                                    [5.6k]    (optional: 1 nF across the 5.6k, see below)
                                      │
  controller output (−)  ─────────────┴────────────── analyzer GND ── to the bulbs
```

25 V × 5.6k / (47k + 5.6k) ≈ 2.66 V, which reads as a clean logic high.

- **Sample rate:** 4 MHz for the first two captures and 2 MHz for the third. The bits are hundreds of
  microseconds long, so even 1 MHz would be plenty.
- **Glitches:** every edge has sub-microsecond ringing. The decoders deglitch in software by merging
  any pulse shorter than 1.5 µs into the segment before it. A 1 nF capacitor across the 5.6k resistor
  would filter this in hardware (a time constant of about 5 µs, still far below the bit timing).

Capture and export commands are in [tools/README.md](tools/README.md).

## Bits

The line is high when idle. Each bit is a high followed by a short drop low, and the length of the
high carries the value:

| Bit | High | Low | Total |
|---|---|---|---|
| `0` | ~165 µs | ~35 µs | 200 µs |
| `1` | ~376 µs | ~24 µs | 400 µs |

Measured highs fall in 158-168 µs and 365-380 µs, and drops in about 20-40 µs, so the decoders simply
call any high of 270 µs or more a `1`. Bytes are sent MSB first.

## Groups, framing and padding

Frames are sent in **groups**:

1. **Start marker:** a low of about 65-130 µs opens the group. (Ordinary bit drops are under 45 µs.)
2. **Frames:** one or more frames, back to back. Between two frames in the same group the line stays
   high for about 770 µs, then gives the usual ~30 µs drop, so a separator takes about 800 µs (four
   200 µs units).
3. **Padding:** after the last frame come 4-7 `0` bits.
4. The line then returns to idle high until the next group.

**Padding rule.** The number of padding zeros is chosen so that

> (number of `1` bits in the group's frames + padding zeros) ≡ 3 (mod 4)

Counting a `0` as one 200 µs unit and a `1` as two, the group's bit length in 200 µs units is therefore
always 3 mod 4. Frames are 32 or 48 bits (multiples of 4) and separators are 4 units, so neither changes
the count. A plausible reading is that the start marker takes the remaining 200 µs slot, so that a
whole group fills a whole number of 800 µs slots, but the reason for the rule isn't known. Because 4-7
covers each remainder mod 4 exactly once, the padding length is always fully determined by the frame
contents.

The rule held on all 771 complete groups across the three captures, with padding of 4 (210 groups),
5 (113), 6 (163) and 7 (285), and no exceptions.

**There is no checksum.** Every bit of a frame is accounted for by the fields below.

## Frame types

### Whole-string colour: `1B RR GG BB` (32 bits)

Sets every bulb to one colour. Brightness is applied before sending: the controller scales the RGB
values, and there is no separate brightness field. For example, red at full brightness is
`1B FF 00 00`, at about half brightness it is `1B 7F 00 00`, and at about 10% it is `1B 16 00 00`.

On a plain colour change the controller sends single-frame groups 5 times in a row (occasionally 6),
about 20 ms apart. Seen in the captures:

| Frame | Colour | Padding zeros |
|---|---|---|
| `1B 00 00 FF` | blue | 7 |
| `1B FF FF FF` | white | 7 |
| `1B FF 00 00` | red | 7 |
| `1B 00 FF 00` | green | 7 |
| `1B 7F 00 00` | red, ~50% brightness | 4 |
| `1B 16 00 00` | red, ~10% brightness | 4 |
| `1B 00 00 00` | off / black | 7 |

### Per-bulb colour: `33 3F AA RR GG BB` (48 bits)

Sets one bulb. `AA` is the bulb address, `00`-`31` hex (0-49) on a 50-bulb strand. `33 3F` was the same
in every frame seen; what `3F` means is an [open question](#open-questions). Example: `33 3F 00 16 00 00`
sets bulb 0 to dim red.

## Worked example: `1B FF 00 00` (full red)

Frame bits, MSB first:

```
1B        FF        00        00        padding
00011011  11111111  00000000  00000000  0000000
```

- Ones in the frame: 4 (in `1B`) + 8 (in `FF`) = 12.
- Padding: 12 + p ≡ 3 (mod 4) with p in 4-7 gives p = 7.
- Length: 20 zeros + 7 padding zeros = 27 units, plus 12 ones × 2 = 24 units, 51 units in total
  (51 ≡ 3 mod 4).

Timing on the wire:

| Part | Bits | Time |
|---|---|---|
| Start marker | (low) | ~65 µs |
| `1B` | 0 0 0 1 1 0 1 1 | 4 × 200 + 4 × 400 = 2,400 µs |
| `FF` | 1 1 1 1 1 1 1 1 | 8 × 400 = 3,200 µs |
| `00` | 0 0 0 0 0 0 0 0 | 8 × 200 = 1,600 µs |
| `00` | 0 0 0 0 0 0 0 0 | 8 × 200 = 1,600 µs |
| Padding | 0 0 0 0 0 0 0 | 7 × 200 = 1,400 µs |
| **Total** | | **about 10.27 ms** |

The captured red groups measured 10.27-10.33 ms from first to last edge. Drawn out, the start looks
like this:

```
idle ‾‾‾|_|‾‾‾‾165‾‾‾‾|_|‾‾‾‾165‾‾‾‾|_|‾‾‾‾165‾‾‾‾|_|‾‾‾‾‾‾‾‾‾‾376‾‾‾‾‾‾‾‾‾‾|_| ...
       65us  bit 0         bit 0         bit 0         bit 1
```

## How the controller uses the frames

**Plain colour or brightness change:** whole-string frames, as above.

**Effects** are rendered by the controller and streamed as per-bulb frames. The bulbs don't run effects
themselves.

- **Xmas:** one single-frame group every 20 ms on a 2 s cycle. Even bulbs get red and odd bulbs green
  (alternating `RR 00 00` / `00 GG 00`, addresses counting up), then everything is turned off.
- **Candy Cane:** steps every 60 ms. Each step is one bulb address sent 3 times, 20 ms apart, sweeping
  outward from `19` (bulb 25): `19`, `18`, `1A`, `17`, `1B` ... out to `00` / `31`.

**Custom string patterns** (a colour list per bulb, set from the app or from Home Assistant) are
streamed as groups of 5 per-bulb frames, one group about every 65 ms, with the frames about 13-15 ms
apart. The controller cycles through addresses `00`..`31` about 7-8 times (each bulb is sent 7 or 8
times), then stops sending. The address counter carries over between patterns: one pattern started at
`00`, but the next picked up at `14` where the previous stream had left off. Examples:

- `red, green, blue, off × 47` → bulb `00` = `FF0000`, `01` = `00FF00`, `02` = `0000FF`, all the rest
  `000000`.
- A 10-hue rainbow stretched over the string → 5 bulbs per hue: `00`-`04` `FF0000`, `05`-`09` `FF2A05`,
  `0A`-`0E` `CCFF00`, `0F`-`13` `33FF00`, `14`-`18` `00FF66`, `19`-`1D` `00FFFF`, `1E`-`22` `0066FF`,
  `23`-`27` `2A00FF`, `28`-`2C` `CC00FF`, `2D`-`31` `FF0099`.

## Chained strands

With a second 50-bulb strand chained after the first on the same controller, the controller still only
sent addresses `00`-`31` (no address of `32` or above appears in any capture), and the second strand
mirrored the first exactly. Bulb addresses appear to be fixed per strand, so two chained strands can't be
addressed separately. Showing different patterns on two strands needs two controllers.

## Open questions

- Do the bulbs ever reply on the wire? Nothing in these captures looks like a reply, but the tap would
  only show one if a bulb pulled the line down in a gap.
- What does the `3F` byte mean? It might be a command code or a group ID. Every per-bulb frame used
  `33 3F`.
- Would addresses above `31` reach bulbs on a longer strand (or on a strand from a longer kit)? The
  controller never sent one here, so it hasn't been tried.
- Why the mod-4 padding rule?

Contributions welcome: captures from other kits or strand lengths would help answer these.

## Repository layout

- [`tools/`](tools/): the Python decoders used to produce these results, plus capture and export
  commands.
- [`captures/`](captures/): the raw sigrok captures (`.sr`) and the decoder output for each.

## Related

- [nzrutman/hello_fairy_ble](https://github.com/nzrutman/hello_fairy_ble): a Home Assistant integration
  for the Bluetooth side of the Hello Fairy controller. It is what drove the controller during these
  captures (plain colours, brightness, effects and custom string patterns).

## License

[MIT](LICENSE).

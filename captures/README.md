# Captures

Raw logic-analyzer captures of the controller's output line, taken through the resistor divider
described in the [main README](../README.md#how-it-was-captured), on channel D0. The `.sr` files are
sigrok session files (open them in PulseView or with `sigrok-cli`). The `.txt` files are the output of
the decoders in [`tools/`](../tools/).

| Capture | Sample rate | Length | What was sent | Decoder output |
|---|---|---|---|---|
| `hf-20261208-204734.sr` | 4 MHz | 10 s | Plain colours, one after another: blue, white, red, green | `hf-20261208-204734-analysis.txt` (`analyse_vcd.py`) |
| `hf-20261208-204943.sr` | 4 MHz | 23.7 s | Red at full, ~50% and ~10% brightness, then the Xmas effect | `hf-20261208-204943-bursts.txt` (`decode_frames.py`), `hf-20261208-204943-frames.txt` (the same bursts grouped into runs of identical frames) |
| `hf-20261208-205516.sr` | 2 MHz | about 24 s | The tail of the Candy Cane effect, plain red, then two custom string patterns: `red, green, blue, off × 47` and a 10-hue rainbow stretched over the string. Taken with a second 50-bulb strand chained after the first. | `hf-20261208-205516-frames.txt` (`decode_stream.py`), `hf-20261208-205516-sections.txt` (per-section summary: frame types, address order, final colour per address) |

In `hf-20261208-205516-sections.txt` the two custom patterns are labelled "pattern 2" and "pattern 3".

## Regenerating the VCD files

The decoders read VCD, which is large (3-4 MB per capture), so the VCD exports aren't checked in.
Recreate them with:

```sh
for f in hf-*.sr; do sigrok-cli -i "$f" -O vcd -o "${f%.sr}.vcd"; done
```

libsigrok picks the VCD timescale from the sample rate: the 4 MHz captures come out as
`$timescale 10 ns` and the 2 MHz one as `$timescale 100 ns`. Check the `$timescale` line in the header
before running a decoder (see [`tools/README.md`](../tools/README.md)).

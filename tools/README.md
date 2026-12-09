# Tools

Small, single-purpose Python 3 scripts (standard library only) that decode a sigrok VCD export of the
line. All of them deglitch in software (pulses shorter than 1.5 µs are merged into the segment before
them) and call a high of 270 µs or more a `1`.

## Capturing

With an fx2lafw-compatible USB logic analyzer on the divider output (D0) and ground (see the
[main README](../README.md#how-it-was-captured); **never connect the analyzer straight to the 25 V
line**):

```sh
# 10 seconds at 4 MHz on channel D0
sigrok-cli -d fx2lafw --config samplerate=4m --channels D0 --time 10s -o capture.sr

# Export to VCD for the decoders
sigrok-cli -i capture.sr -O vcd -o capture.vcd

# Check the timescale the export used
grep timescale capture.vcd
```

Start the capture, then change the lights from the app (or Home Assistant) while it runs.

## `decode_stream.py`: frame by frame (the most useful one)

```sh
python3 decode_stream.py capture.vcd UNIT T0 T1
# e.g.
python3 decode_stream.py ../captures/hf-20261208-205516.vcd 1e-7 0 30
```

`UNIT` is the VCD timescale in seconds (`1e-8` for 10 ns, `1e-7` for 100 ns). `T0` and `T1` bound the
window in seconds. Prints one line per frame: time (ms), the separator before it (`L` = start-marker
low, `H` = in-group separator or idle high, with its width in µs), the bit count, hex and bits. It splits
frames on a low over 90 µs or a high over 600 µs, so multi-frame groups come out as separate lines. The
hex includes any trailing padding zeros.

## `decode_frames.py`: one line per burst

```sh
python3 decode_frames.py capture.vcd END_SECONDS
```

A burst is a run of edges with gaps under 1 ms. Prints the start time, duration, bit count, hex and bits
of each burst, plus any unexpected high widths (`ODD-H`) and long lows (`LONG-L`, normally the start
marker). Assumes a 10 ns timescale (edit `UNIT` at the top otherwise). It doesn't split multi-frame
groups.

## `analyse_vcd.py`: first look

```sh
python3 analyse_vcd.py capture.vcd
```

The script used to work out the bit timing. Prints pulse-width histograms before and after deglitching,
the burst timing, and the bits of each burst. Assumes a 10 ns timescale and a 10 s capture (edit `UNIT`
and `END` at the top otherwise).

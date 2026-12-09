"""Decode a Hello Fairy line capture frame by frame (sigrok VCD export).

Usage: python3 decode_stream.py CAPTURE.vcd UNIT T0 T1

UNIT is the VCD timescale in seconds (1e-8 for "$timescale 10 ns",
1e-7 for "$timescale 100 ns"). T0 and T1 bound the window in seconds.
Frames are split on a low over 90 us (start marker) or a high over 600 us
(in-group separator or idle). Each line shows the time in ms, the separator
that preceded the frame (L = low, H = high, width in us), the bit count, hex
(including any trailing padding zeros) and the bits.
"""
import sys, collections
UNIT=float(sys.argv[2]); t0=float(sys.argv[3]); t1=float(sys.argv[4]); ev=[]; cur=0.0
for line in open(sys.argv[1]):
    line=line.strip()
    if line.startswith('#'):
        p=line[1:].split(); cur=int(p[0])*UNIT
        for v in p[1:]: ev.append((cur,int(v[0])))
    elif line[:1] in '01' and line.endswith('!'): ev.append((cur,int(line[0])))
e=[ev[0]]
for t,v in ev[1:]:
    if v!=e[-1][1]: e.append((t,v))
seg=[(e[i][1],e[i][0],(e[i+1][0]-e[i][0])*1e6) for i in range(len(e)-1) if t0<=e[i][0]<=t1]
out=[]
for l,t,w in seg:
    if out and w<1.5: out[-1][2]+=w; continue
    if out and out[-1][0]==l: out[-1][2]+=w; continue
    out.append([l,t,w])
frames=[]; f=None
for l,t,w in out:
    if (l==0 and w>90) or (l==1 and w>600):
        if f and f['bits']: frames.append(f)
        f=dict(t=t,sep=('L' if l==0 else 'H')+str(round(w)),bits='')
        continue
    if f is None: continue
    if l==1 and w>100: f['bits']+='1' if w>=270 else '0'
if f and f['bits']: frames.append(f)
for f in frames:
    b=f['bits']; hx=' '.join(f"{int(b[i:i+8].ljust(8,'0'),2):02X}" for i in range(0,len(b),8))
    print(f"{f['t']*1e3:10.2f} {f['sep']:>6} n{len(b):3d} | {hx} | {b}")

"""Decode each burst of a Hello Fairy line capture (sigrok VCD export).

Usage: python3 decode_frames.py CAPTURE.vcd END_SECONDS

A burst is a run of edges with gaps under 1 ms. Prints one line per burst:
start time, duration, bit count, hex (including the trailing padding zeros),
the bits, and any unexpected high widths (ODD-H) or long lows (LONG-L, the
start marker). Assumes a 10 ns VCD timescale. Does not split multi-frame groups.
"""
import sys, collections
UNIT=10e-9; END=float(sys.argv[2])
ev=[]; cur=0.0
for line in open(sys.argv[1]):
    line=line.strip()
    if line.startswith('#'):
        p=line[1:].split(); cur=int(p[0])*UNIT
        for v in p[1:]: ev.append((cur,int(v[0])))
    elif line[:1] in '01' and line.endswith('!'): ev.append((cur,int(line[0])))
e=[ev[0]]
for t,v in ev[1:]:
    if v!=e[-1][1]: e.append((t,v))
hi=sum(((e[i+1][0] if i+1<len(e) else END)-t) for i,(t,v) in enumerate(e) if v)
print(f"initial {e[0][1]} edges {len(e)-1} highfrac {hi/END:.4f} end {END:.3f}s")
edges=e[1:]; bursts=[]; c=[edges[0]]
for a in edges[1:]:
    if a[0]-c[-1][0]>1e-3: bursts.append(c); c=[a]
    else: c.append(a)
bursts.append(c)
def segs(b): return [(b[i][1],(b[i+1][0]-b[i][0])*1e6) for i in range(len(b)-1)]
def dg(ws,thr=1.5):
    out=[]
    for l,w in ws:
        if out and w<thr: out[-1]=(out[-1][0],out[-1][1]+w); continue
        if out and out[-1][0]==l: out[-1]=(l,out[-1][1]+w); continue
        out.append((l,w))
    return out
rows=[]
odd=collections.Counter()
for b in bursts:
    d=dg(segs(b))
    highs=[w for l,w in d if l==1 and w>100]
    bits=''.join('1' if w>=270 else '0' for w in highs)
    other=[round(w) for l,w in d if l==1 and (w<=100 or 200<w<330 or w>420)]
    lows=[round(w) for l,w in d if l==0 and w>45]
    rows.append((b[0][0],(b[-1][0]-b[0][0])*1e3,len(b),bits,other,lows))
print(f"bursts {len(bursts)}")
for t,dur,n,bits,other,lows in rows:
    hx=' '.join(f"{int(bits[i:i+8].ljust(8,'0'),2):02X}" for i in range(0,len(bits),8))
    print(f"{t*1e3:9.1f} ms dur {dur:6.2f} edges {n:4d} nbits {len(bits):2d} {hx:16s} | {bits} |" + (f" ODD-H {other}" if other else "") + (f" LONG-L {lows}" if lows else ""))

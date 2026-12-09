"""First-look analysis of a Hello Fairy line capture (sigrok VCD export).

Usage: python3 analyse_vcd.py CAPTURE.vcd

Prints pulse-width histograms before and after deglitching, burst timing,
and the decoded bits of each burst. Assumes a 10 ns VCD timescale and a
10 s capture (edit UNIT and END below for other captures).
"""
import sys, collections
UNIT=10e-9  # timescale 10 ns
END=10.0
cur_t=0.0
ev=[]
for line in open(sys.argv[1]):
    line=line.strip()
    if line.startswith('#'):
        parts=line[1:].split(); cur_t=int(parts[0])*UNIT
        for v in parts[1:]: ev.append((cur_t,int(v[0])))
    elif line[:1] in ('0','1') and line.endswith('!'):
        ev.append((cur_t,int(line[0])))
# collapse duplicates
e=[ev[0]]
for t,v in ev[1:]:
    if v!=e[-1][1]: e.append((t,v))
init=e[0][1]
# time high
hi=0.0
for i,(t,v) in enumerate(e):
    tn=e[i+1][0] if i+1<len(e) else END
    if v: hi+=tn-t
print(f"initial level {init}; edges {len(e)-1}; high fraction {hi/END:.4f}")
edges=e[1:]
bursts=[]; cur=[edges[0]]
for a in edges[1:]:
    if a[0]-cur[-1][0]>1e-3: bursts.append(cur); cur=[a]
    else: cur.append(a)
bursts.append(cur)
print(f"bursts: {len(bursts)}")
for b in bursts: print(f"  start {b[0][0]*1e3:9.3f} ms  dur {(b[-1][0]-b[0][0])*1e3:8.3f} ms  edges {len(b)}")
def widths(lst, prev_level):
    out=[]  # (level, width_us) for segments between consecutive edges
    for i in range(len(lst)-1):
        out.append((lst[i][1], (lst[i+1][0]-lst[i][0])*1e6))
    return out
def hist(ws,lvl):
    c=collections.Counter(round(w*4)/4 for l,w in ws if l==lvl)
    return ' '.join(f"{k:g}:{n}" for k,n in sorted(c.items()))
allw=[]
for b in bursts: allw+=widths(b,None)
print("overall HIGH widths us:count ->", hist(allw,1)[:1500])
print("overall LOW widths us:count  ->", hist(allw,0)[:1500])
w1=widths(bursts[0],None)
print("burst1 HIGH ->", hist(w1,1)); print("burst1 LOW ->", hist(w1,0))
print("burst1 first 200:", ' '.join(f"{'H' if l else 'L'}{w:g}" for l,w in w1[:200]))
# burst spacing
print("burst start deltas ms:", ' '.join(f"{(bursts[i+1][0][0]-bursts[i][0][0])*1e3:.1f}" for i in range(len(bursts)-1)))
# deglitch: drop pulses shorter than 1.5 us (merge glitch + following segment into previous)
def deglitch(ws,thr=1.5):
    out=[]
    for l,w in ws:
        if out and (w<thr or out[-1][0]==l):
            if w<thr:
                out[-1]=(out[-1][0],out[-1][1]+w); continue
            out[-1]=(l,out[-1][1]+w); continue
        out.append((l,w))
    # second pass: merge equal-level neighbours
    m=[]
    for l,w in out:
        if m and m[-1][0]==l: m[-1]=(l,m[-1][1]+w)
        else: m.append((l,w))
    return m
def hist2(ws,lvl,step=1):
    c=collections.Counter(int(w//step)*step for l,w in ws if l==lvl)
    return ' '.join(f"{k}:{n}" for k,n in sorted(c.items()))
dg=deglitch(w1)
print("DEGLITCHED burst1 segments:", len(dg))
print("DG burst1 HIGH (1us bins):", hist2(dg,1)); print("DG burst1 LOW (1us bins):", hist2(dg,0))
print("DG burst1 first 120:", ' '.join(f"{'H' if l else 'L'}{w:.2f}" for l,w in dg[:120]))
dall=[]
for b in bursts: dall+=deglitch(widths(b,None))
print("DG overall HIGH (5us bins):", hist2(dall,1,5)); print("DG overall LOW (2us bins):", hist2(dall,0,2))
for i,b in enumerate(bursts[:6]): print(i, "DG segs", len(deglitch(widths(b,None))))
print("BITS (H<270us=0, H>=270us=1), per burst:")
for i,b in enumerate(bursts):
    d=deglitch(widths(b,None))
    bits=''.join('1' if w>=270 else '0' for l,w in d if l==1 and w>100)
    print(f"  {i:2d} t={b[0][0]*1e3:8.1f}ms n={len(bits)} {bits}")

# Win share (x fair) of the --vs style, pooled by player count, with what it did with salvage: python3 sim/style_share.py run.json [...]
import json,sys,math,collections
for f in sys.argv[1:]:
  d=json.load(open(f)); g=collections.defaultdict(list)
  for x in d['games']: g[len(x['styles'])].append(x)
  for n,L in sorted(g.items()):
    I=[x['styles'].index(d['vs']) for x in L]; p=sum(x['winner']==i+1 for x,i in zip(L,I))/len(L); S=[x['sal'][i] for x,i in zip(L,I)]; m=lambda k:sum(s[k] for s in S)/len(S)
    print(f"{d['vs']:32s} {n}p {len(L):3d} wins {p*n:.2f} +-{1.96*n*math.sqrt(p*(1-p)/len(L)):.2f}  min {sum(x['minutes'] for x in L)/len(L):3.0f}  own scored {m('ownKept'):.1f}  others scored {m('kept'):.1f}  same ship {sum(q.get('self',0) for q in S)/len(S):.1f}  points {sum(x['pts'][i] for x,i in zip(L,I))/len(L):.1f}  {d['variants'][0]}")

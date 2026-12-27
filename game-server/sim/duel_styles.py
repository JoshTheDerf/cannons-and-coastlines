# Win share (x fair) of the --vs style in each run: python3 sim/duel_styles.py run.json [...]
import json,sys,math,collections
for f in sys.argv[1:]:
  d=json.load(open(f)); g=collections.defaultdict(list)
  for x in d['games']:
    i=x['styles'].index(d['vs']); g[x['variant'],x['scenario']].append((x['winner']==i+1, len(x['styles'])))
  for (v,s),L in g.items():
    n=L[0][1]; p=sum(a for a,_ in L)/len(L); print(f"{d['vs']:34s} {s:13s} {p*n:.2f} +-{1.0*n*math.sqrt(p*(1-p)/len(L)):.2f}  {v}")

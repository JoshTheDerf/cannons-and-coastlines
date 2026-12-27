# What got bought, over saved runs: python3 sim/coins.py run.json [...]
import json,collections,sys
g=collections.defaultdict(list)
for f in sys.argv[1:]:
  for x in json.load(open(f))['games']: g[x['scenario'],x['variant']].append(x)
O=['brace','fullsail','evasive','gunner','repair','boarding']
print('scenario      buys/pl/game  '+' '.join(f'{o[:7]:>7s}' for o in O)+'  held  left  max/pl(95%)  table/pl(95%)  variant')
for (s,v),L in sorted(g.items()):
  n=len(L[0]['factions']);c=collections.Counter()
  for x in L: c.update(x['buys'])
  t=max(1,sum(c.values()));q=lambda k:sorted(x[k] for x in L)[int(.95*(len(L)-1))]
  m=lambda k:sum(x[k] for x in L)/len(L)
  print(f"{s:13s} {t/len(L)/n:6.1f}        "+' '.join(f'{100*c[o]/t:6.0f}%' for o in O)+f"  {m('held'):4.1f}  {m('left'):4.1f}  {q('heldMax'):6d}  {q('tableMax')/n:10.1f}      {v}")

# Who picks up what, and what happens to it, per game and by style: python3 sim/salvage.py run.json [...]
import json,collections,sys,math
g=collections.defaultdict(list)
for f in sys.argv[1:]:
  for x in json.load(open(f))['games']: g[x['variant'],len(x['factions'])].append(x)
print('players  n   min  not done  halfway leader wins | per player: own pieces picked up, of those scored, others\' picked up, of those scored | final points from own pieces')
for (v,n),L in sorted(g.items(),key=lambda k:(k[0][1],k[0][0])):
  S=[s for x in L for s in x['sal']]; m=lambda k:sum(s[k] for s in S)/len(S)
  h=[x['halfLeaderWon'] for x in L if x['halfLeaderWon'] is not None]
  print(f"{n}p {len(L):4d} {sum(x['minutes'] for x in L)/len(L):5.1f} {100*sum(x['capped'] for x in L)/len(L):4.0f}% {100*sum(h)/len(h):4.0f}% | {m('own'):.2f} {m('ownKept'):.2f} {m('other'):.2f} {m('kept'):.2f} | {100*sum(s['ownKept'] for s in S)/max(1,sum(sum(x['pts']) for x in L)):3.0f}%  {v}")

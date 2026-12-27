# Table-feel report over saved runs: python3 sim/rep.py run.json [...]
import json,collections,sys
g=collections.defaultdict(list)
for f in sys.argv[1:]:
  for x in json.load(open(f))['games']: g[x['scenario'],x['variant']].append(x)
def m(L,k):
  q=[x[k] for x in L if x.get(k) is not None]; return sum(q)/max(1,len(q))
print(f"{'scenario':16s} n   sail >3ft  rnds min 1stHit quiet hits/pl acc flags flips picks lead halfLd wait  out dead cap  s1  fleets (x fair)   variant")
S=dict(queens_fleet='Q',corsairs='C',treasure_fleet='T',stone_fleet='St',shadow_fleet='Sh',industry='In',islanders='Is')
for (s,v),L in sorted(g.items(),key=lambda k:(k[0][0],k[0][1]!='baseline')):
  F=collections.defaultdict(lambda:[0,0]);n=len(L[0]['factions'])
  for x in L:
    for i,f in enumerate(x['factions']): F[f][0]+= x['winner']==i+1; F[f][1]+=1/n
  r=sorted((a/b,S[f]) for f,(a,b) in F.items())
  p=lambda k:100*m(L,k)
  print(f"{s:16s}{len(L):3d} {m(L,'sailed'):5.0f} {p('half'):3.0f}% {m(L,'rounds'):5.1f} {m(L,'minutes'):3.0f} {m(L,'firstHit'):5.1f} {100*sum(x['quietRounds']/x['rounds'] for x in L)/len(L):4.0f}% {m(L,'hits')/n:5.1f}  {100*m(L,'hits')/max(.01,m(L,'shots')):3.0f}% {m(L,'flagsPer'):4.1f} {m(L,'flips'):4.1f} {m(L,'picks')/n:5.1f} {m(L,'leadChanges'):4.1f} {p('halfLeaderWon'):4.0f}% {m(L,'wait'):4.0f}s {p('outShare'):3.0f}% {p('deadShare'):3.0f}% {p('capped'):3.0f}% {100*sum(x['winner']==1 for x in L)/len(L):3.0f}% "+' '.join(f"{f}{a:.1f}" for a,f in r)+"  "+v)

"""How often wrecks, boarding, capturing and scuttling happen. python3 sim/acts.py run.json..."""
import json, sys, collections
g = collections.defaultdict(list)
for f in sys.argv[1:]:
    for x in json.load(open(f))['games']:
        if 'boards' in x and x['variant'] != 'baseline': g[x['scenario'], x['variant']].append(x)
print(f"{'':16s}   n wreck hull  cap resc scut board  sum3 any% | capturer won, ahead/behind at capture | halfLd  min lead last%")
for (s, v), L in sorted(g.items()):
    n = len(L); m = lambda k: sum(x[k] for x in L) / n
    a = [(x['winner'] == p) for x in L for p, d in x['capLog'] if d > 0]; b = [(x['winner'] == p) for x in L for p, d in x['capLog'] if d <= 0]
    pc = lambda q: f"{100*sum(q)/len(q):3.0f}% ({len(q)})" if q else '  -'
    H = [x['halfLeaderWon'] for x in L if x['halfLeaderWon'] is not None]
    t = m('caps') + m('scuttles') + m('boards')
    print(f"{s:16s} {n:3d} {m('wrecks'):4.1f} {m('hulls'):4.1f} {m('caps'):4.2f} {m('rescues'):4.2f} {m('scuttles'):4.2f} {m('boards'):4.2f} {t:5.1f} {100*sum(x['caps']+x['scuttles']+x['boards']>0 for x in L)/n:3.0f}% | {pc(a)} / {pc(b)} | {100*sum(H)/len(H):3.0f}% {m('minutes'):4.0f} {m('leadChanges'):.1f} {100*sum(x['reason']=='last' for x in L)/n:3.0f}%  {v}")

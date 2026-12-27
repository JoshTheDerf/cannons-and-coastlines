"""Fleet win shares (x fair) pooled by player count. python3 sim/fleets.py run.json..."""
import json, sys, collections, math
g = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0])); S = collections.defaultdict(lambda: collections.Counter())
for f in [a for a in sys.argv[1:] if a != '-s']:
    for x in json.load(open(f))['games']:
        n = len(x['factions']); S[x['variant'], x['scenario']][x['winner']] += 1
        for i, k in enumerate(x['factions']): c = g[x['variant'], n][k]; c[0] += x['winner'] == i + 1; c[1] += 1 / n; c[2] += 1
N = dict(queens_fleet='Q', corsairs='C', treasure_fleet='T', stone_fleet='St', shadow_fleet='Sh', industry='In', islanders='Is')
for (v, n), F in sorted(g.items()):
    r = {N[k]: a / b for k, (a, b, m) in F.items()}; sp = math.sqrt(sum((q - 1) ** 2 for q in r.values()) / len(r))
    print(f"{n}p", ' '.join(f"{k} {r[k]:.2f}" for k in ('Q', 'C', 'T', 'St', 'Sh', 'In', 'Is') if k in r), f"spread {sp:.2f}", v[-70:])
if '-s' not in sys.argv:
    for k, c in sorted(S.items()): n = sum(c.values()); print(k[1], [round(100 * c[i] / n) for i in range(1, 7) if c[i]], k[0][-50:])

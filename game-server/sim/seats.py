"""Win share per seat. Usage: python3 sim/seats.py result.json..."""
import json, sys, collections
c = collections.defaultdict(collections.Counter)
for f in sys.argv[1:]:
    for x in json.load(open(f))['games']:
        c[x['scenario'], x['variant']][x['winner']] += 1
for k in sorted(c):
    n = sum(c[k].values())
    print(k, n, {i: round(100 * v / n) for i, v in sorted(c[k].items(), key=lambda t: str(t[0]))})

"""What a sliced plate uses, from its G-code.

  python3 measure.py PLATE.gcode.3mf [...]          grams by filament, split into cards, interface and wipe tower
  python3 measure.py --sets 5 PLATE.gcode.3mf       the same per player set
"""
import json, re, sys, zipfile
import yaml
from collections import Counter
from pathlib import Path

CFG = yaml.safe_load((Path(__file__).parent / 'cards.yml').read_text())
PROFILE = {f['profile']: n for n, f in CFG['filaments'].items()}


def measure(path):
    path = Path(path); z = zipfile.ZipFile(path)
    info = z.read('Metadata/slice_info.config').decode()
    used = {int(i) - 1: float(g) for i, g in re.findall(r'<filament id="(\d+)"[^>]*used_g="([\d.]+)"', info)}
    per = {int(i) - 1: float(g) / float(m) / 1000 for i, m, g in re.findall(r'<filament id="(\d+)"[^>]*used_m="([\d.]+)" used_g="([\d.]+)"', info) if float(m)}
    heads = path.with_name(path.name.replace('.gcode.3mf', '.heads')).read_text().split()
    names = [PROFILE.get(h, h) for h in heads]
    tool, kind, obj, e, changes = 0, '', '', Counter(), 0
    for line in z.read('Metadata/plate_1.gcode').decode().splitlines():
        if line[:2] in ('G1', 'G0', 'G2', 'G3'):
            i = line.find(' E')
            if i > 0:
                e[obj, tool, kind] += float(line[i + 2:].split()[0].split(';')[0])
        elif line[:6] == ';TYPE:':
            kind = line[6:]
        elif line[:20] == 'EXCLUDE_OBJECT_START':
            obj = line.split('NAME=')[1]
        elif line[:18] == 'EXCLUDE_OBJECT_END':
            obj = ''
        elif re.fullmatch(r'T\d', line.strip()):
            tool = int(line.strip()[1])
        elif line.startswith('; toolchange #'):
            changes += 1
    grams, objects = Counter(), Counter()                      # (what, filament), and by card
    for (o, t, k), v in e.items():
        card = re.sub(r'_x\d+.*|_id_.*', '', o).replace('_', '-')
        levels = int((re.search(r'_x(\d+)', o) or [0, 1])[1])
        between = CFG['interface']['sails' if 'sails' in card else 'default']; between = next((f for f in between if f in names), '') if isinstance(between, list) else between
        what = 'tower' if k == 'Prime tower' else 'start' if not o else 'interface' if levels > 1 and names[t] == between else 'cards'
        grams[what, names[t]] += v * per.get(t, 0)
        if o:
            objects[card, what] += v * per.get(t, 0)
    side = path.with_name(path.name.replace('.gcode.3mf', '.sheets'))
    if side.exists():                                          # what stack.py put between the levels, by volume
        dens = {n: float(json.loads((Path(__file__).parent / 'u1' / f"filament_{f['profile']}.json").read_text()).get('filament_density', ['1.27'])[0]) for n, f in CFG['filaments'].items()}
        for (w, n) in [k for k in grams if k[0] == 'interface']:
            grams['cards', n] += grams.pop((w, n))
        for f in json.loads(side.read_text()).values():
            for n, v in f.items():
                g = v * dens.get(n, 1.31) / 1000; grams['interface', n] += g; grams['cards', n] -= g
    return dict(name=path.name.replace('.gcode.3mf', ''), grams=grams, total=sum(used.values()), used={names[i]: g for i, g in used.items()},
                hours=int(re.search(r'prediction" value="(\d+)"', info)[1]) / 3600, changes=changes, objects=objects)


def summary(m, sets=1):
    part = lambda w: sum(g for (k, _), g in m['grams'].items() if k == w) / sets
    cards, iface, tower = part('cards'), part('interface'), part('tower') + part('start')
    total = cards + iface + tower
    return dict(name=m['name'], cards=cards, interface=iface, tower=tower, total=total, waste=100 * (total - cards) / total, hours=m['hours'] / sets, changes=m['changes'] / sets)


if __name__ == '__main__':
    a, sets = sys.argv[1:], 1
    if a[0] == '--sets':
        sets = int(a[1]); a = a[2:]
    print(f'{"plate":26}{"cards g":>9}{"interf g":>9}{"tower g":>9}{"total g":>9}{"waste":>8}{"hours":>8}{"changes":>9}')
    for f in a:
        m = measure(f); s = summary(m, sets)
        print(f'{s["name"]:26}{s["cards"]:9.2f}{s["interface"]:9.2f}{s["tower"]:9.2f}{s["total"]:9.2f}{s["waste"]:7.0f}%{s["hours"]:8.2f}{s["changes"]:9.1f}   slicer says {m["total"]/sets:.1f} g ' + ' '.join(f'{k} {v/sets:.1f}' for k, v in m['used'].items()))

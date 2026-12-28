"""Exports the masts with a flag slot and the press-out flag and mast cards for the base set.

  cd KITCARDS/tools/kitcards && python3 THIS_FILE SITE/assets/stls/base-set

KITCARDS is a checkout of the kit-card-parts branch, whose cards.yml and make_cards.py have the design.
"""
import sys, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); OUT = sys.argv[1]
import trimesh, stack
from fit import standing_mast


def save(name, parts):
    m = trimesh.boolean.union(parts, engine='manifold'); m.merge_vertices()
    m.export(f'{OUT}/{name}.stl')
    m = trimesh.load(f'{OUT}/{name}.stl')
    print(f'{name}: {m.extents.round(2)}, {len(m.faces)} faces, {"closed" if m.is_watertight else "OPEN"}, {len(m.split(only_watertight=False))} body')


# Standing up where the paper-flag masts stand, so everything that places a mast still works
for name, long, x in (('mast', 93, 0), ('mast-short', 78, 10)):
    m = standing_mast(long, 'card-one-color-masts', ('Solid',)); m.apply_translation((x, 0, 0)); save(name, [m])
for name, card in (('mast-card', 'masts'), ('flag-card-queens-fleet', 'flags-queens'), ('flag-card-corsairs', 'flags-corsairs'), ('flag-card-blank', 'flags-blank')):
    save(name, [b for *_, m in stack.load(f'card-one-color-{card}')['parts'] for b in m.split(only_watertight=False)])

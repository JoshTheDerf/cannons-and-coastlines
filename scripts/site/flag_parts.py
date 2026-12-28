"""Exports the press-out flags and the masts they slot into, for render_site.py.

  cd KITCARDS/tools/kitcards && python3 THIS_FILE SITE/scripts/blender/flags

KITCARDS is a checkout of the kit-card-parts branch, whose flag_shape.py and card-test-flags have the design.
"""
import sys,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'.'); O=sys.argv[1]
import numpy as np,trimesh,stack,flag_shape as FS
card=stack.load('card-test-flags'); W=[m for a,_,m in card['parts'] if a=='Solid'][0].split(only_watertight=False)
print([tuple(p.extents.round(1)) for p in W])
R=np.array([[0,0,-1,0],[0,1,0,0],[1,0,0,0],[0,0,0,1.]])
for name,lo,hi in(('mast',90,95),('mast-short',74,82)):
    m=[p for p in W if lo<p.extents[0]<hi and p.extents[1]<6][0].copy(); m.apply_translation(-np.array([m.bounds[0][0],m.bounds.mean(0)[1],m.bounds.mean(0)[2]])); m.apply_transform(R); print(name,m.bounds.round(2).tolist()); m.export(f'{O}/{name}.stl')
ext=lambda g,h:trimesh.util.concatenate([trimesh.creation.extrude_polygon(p,h) for p in getattr(g,'geoms',[g])])
X=trimesh.transformations.rotation_matrix(np.pi/2,(1,0,0))
for f,n in(('queens','queens-fleet'),('corsairs','corsairs')):
    b,e=FS.flag(f); print(n,b.bounds,FS.flags.CFG['flags']['fleets'][f])
    for g,k in((b.difference(e),'field'),(e,'emblem')):
        q=ext(g,.8); q.apply_translation((0,0,-.4)); q.apply_transform(X); q.export(f'{O}/{n}-{k}.stl')

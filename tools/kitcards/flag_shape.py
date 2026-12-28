"""The waving swallowtail flag and the half-lap that holds it. The mast's middle is x = 0 and the mast's top is y = 0.

  python3 flag_shape.py OUT.png       draws one of each fleet

The flag is drawn flat, then waved. It narrows where it meets the mast, so its top edge ends level with the mast's.
"""
import sys
import numpy as np, shapely
from shapely import affinity
from shapely.geometry import MultiPolygon, Polygon, box
from shapely.ops import unary_union
import flags

K = flags.CFG['flags']
THICK = K['layers'] * K['layer']
H, DF, BEHIND = K['height'], K['flag_slot'], K['behind']
FW, MW = K['mast'] + K['loose'], THICK + K['loose']            # how wide the slots in the flag and the mast are
DM = H - DF + K['deeper']                                      # the two slots together are the flag's height at the mast
SHAPE = dict(top=[(0,0),(8,0),(18,.1),(27,.6),(36,2.0)], fly=[(36,2.0),(31.5,-1.6),(27.2,-4.4),(25,-7),(27,-9.8),(31,-12.6),(35,-16.6)],
                bot=[(0,-H),(4,-H-.4),(10,-H-2.3),(18,-H-3.1),(27,-H-3.7),(35,-16.6)], amp=3.0,lam=25,hang=.03,em=(14.2,-7.3,12.2),r=.75)
CLOTH = K.get('cloth', 1)                                      # the size of the cloth past the mast. The height at the mast stays


def sized(s, k):
    """The same flag with its cloth k times as big."""
    if k == 1: return s
    m = FW / 2; y = lambda v: (v + H / 2) * k - H / 2
    def edge(p, at):                                           # it eases from the mast's height to the cloth's
        return [(x if x <= m else m + (x - m) * k, at + (v - at) * k + 0) for x, v in p]
    top, bot = edge(s['top'], 0), edge(s['bot'], -H)
    a, b = s['fly'][0], s['fly'][-1]; hi, lo = top[-1][1], bot[-1][1]
    fly = [(m + (x - m) * k, lo + (v - b[1]) / (a[1] - b[1]) * (hi - lo)) for x, v in s['fly']]
    ex, ey, et = s['em']; mid = lambda q: np.interp(m + (ex - m) * k, *zip(*q))
    old = (np.interp(ex, *zip(*s['top'])) + np.interp(ex, *zip(*s['bot']))) / 2
    return {**s, 'top': top, 'bot': bot, 'fly': fly, 'amp': s['amp'] * k, 'lam': s['lam'] * k, 'em': (m + (ex - m) * k, (mid(top) + mid(bot)) / 2 + (ey - old) * k, et * K.get('art', k))}


SHAPE = sized(SHAPE, CLOTH)


def curve(pts, n=14):
    """A smooth line through points."""
    P=np.array([2*np.array(pts[0])-pts[1],*pts,2*np.array(pts[-1])-pts[-2]],float); out=[]
    for a,b,c,d in zip(P,P[1:],P[2:],P[3:]):
        for t in np.linspace(0,1,n,endpoint=False):
            out.append(tuple(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)))
    return out+[tuple(P[-2])]


def flat():
    s=SHAPE; t,f,b=curve(s['top']),curve(s['fly']),curve(s['bot']); g=Polygon(t+f+b[::-1]).buffer(0); r=s['r']
    g=g.buffer(-r,quad_segs=16).buffer(r,quad_segs=16).buffer(1,quad_segs=16).buffer(-1,quad_segs=16)
    x=-FW/2-BEHIND; hem=box(x,-H,4,-.02).buffer(-2.6).buffer(2.6,quad_segs=16)       # the block behind the mast
    return unary_union([g.intersection(box(FW/2,-99,99,99)),g.intersection(box(-.1,-H+DF,FW/2+.01,99)),hem.buffer(0)]).buffer(.01)
def wave():
    s=SHAPE
    def f(p):
        x,y=p[:,0],p[:,1]; u=np.clip(x-FW/2,0,None); ramp=1-np.exp(-u/9)
        a=s['amp']*(.45+.55*ramp); return np.c_[x-.25*a*np.sin(2*np.pi*u/s['lam'])*np.minimum(1,u/6),y-a*(1-np.cos(2*np.pi*u/s['lam']))/2-s['hang']*u]
    return f
def flag(fleet):
    w=wave(); d=lambda g,l=.35: shapely.transform(shapely.segmentize(g,l),w); body=d(flat()).buffer(0)
    body=body.difference(box(-FW/2,-H-3,FW/2,-H+DF))
    foot=box(FW/2-.1,-H-2,5,-H+1.2); body=body.difference(foot).union(body.intersection(box(FW/2,-H-4,9,-H+3)).buffer(-.7).buffer(.7).intersection(foot))
    f=K['fleets'][fleet]; e=flags.emblem(f['emblem']) if f.get('emblem') else Polygon(); cx,cy,tall=SHAPE['em']; q=.2
    tall*=f.get('size', .92 if f.get('emblem')!='lion' else 1); cy+=f.get('up',0); e=affinity.translate(affinity.scale(e,tall,tall,origin=(0,0)),cx,cy)
    if f.get('emblem')=='lion': e=e.buffer(.09)                # its thin tail needs help at this size
    if f.get('steady'):                                        # a round one looks dented if it bends with the flag, so it only moves
        at=w(np.array([[cx,cy]]))[0]; e=affinity.translate(shapely.segmentize(e,.15),at[0]-cx,at[1]-cy)
    else: e=d(e,.15)
    e=e.buffer(-q).buffer(q).buffer(q).buffer(-q).intersection(body.buffer(-.7))      # nothing thinner than a line, in it or between it
    e=MultiPolygon([p for p in getattr(e,'geoms',[e]) if p.area>.3])
    body=body.buffer(.01); body=max(getattr(body,'geoms',[body]),key=lambda g:g.area)
    return body.simplify(.015),e.simplify(.02)
def slot_in_mast(top):
    """What to cut from a mast lying down with its top at y = top: the slot, and everything outside a rounded end."""
    w, r, m = MW / 2, 1.7, .4
    end = box(-2.76, top - 12, 2.76, top).buffer(-r).buffer(r, quad_segs=16)
    slot = Polygon([(-w, top - DM), (w, top - DM), (w, top - m), (w + m, top + .01), (w + m, top + 6), (-w - m, top + 6), (-w - m, top + .01), (-w, top - m)])
    return unary_union([box(-5, top - 6, 5, top + 5).difference(end), slot])


if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    f, ax = plt.subplots(1, 2, figsize=(16, 7))
    for a, n in zip(ax, ('queens', 'corsairs')):
        b, e = flag(n); k = flags.CFG['flags']['fleets'][n]
        for g, c in ((b, k['field']), (e, k['color'])):
            for p in getattr(g, 'geoms', [g]):
                a.fill(*p.exterior.xy, color=flags.CFG['filaments'][c]['rgb'])
                for q in p.interiors: a.fill(*q.xy, color=flags.CFG['filaments'][k['field']]['rgb'])
        a.set_aspect('equal'); a.set_facecolor('#cfe0ee'); a.set_title(f'{n}, {b.area:.0f} mm2, {b.bounds}')
    plt.tight_layout(); plt.savefig(sys.argv[1], dpi=60)

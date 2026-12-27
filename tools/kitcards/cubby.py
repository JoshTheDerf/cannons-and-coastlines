"""Reads and writes parts in the Cannons and Coastlines workspace on cubbycad.com, through a signed-in browser tab.

  python3 cubby.py get part-coins part-mast ...     saves them in build/kitcards/cad
  python3 cubby.py put card-masts ...               uploads build/kitcards/cad/card-masts.cubby and makes it private

It only ever writes parts named card-* and part-sail-torn, so the originals can't be overwritten from here. The tab is any
https://cubbycad.com page in the browser on 127.0.0.1:9222 (set CUBBY_TAB to a tab id to pick one).
"""
import json, os, sys, urllib.request
from pathlib import Path
import websocket

WORKSPACE = 'b90628ad-708f-4e8d-91e8-e470cfad2506'
URL = f'https://cubbycad.com/cubby/workspaces/{WORKSPACE}/parts'
CAD = Path(__file__).resolve().parents[2] / 'build/kitcards/cad'


def run(js):
    want = os.environ.get('CUBBY_TAB', '')
    tabs = json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list'))
    tab = next(t for t in tabs if t['type'] == 'page' and t['url'].startswith('https://cubbycad.com') and t['id'].startswith(want))
    ws = websocket.create_connection(tab['webSocketDebuggerUrl'], suppress_origin=True, timeout=60)
    ws.send(json.dumps(dict(id=1, method='Runtime.evaluate', params=dict(expression=js, awaitPromise=True, returnByValue=True))))
    while True:
        r = json.loads(ws.recv())
        if r.get('id') == 1:
            ws.close()
            if 'exceptionDetails' in r['result']:
                raise RuntimeError(json.dumps(r['result']['exceptionDetails'])[:500])
            return r['result']['result'].get('value')


def get(name):
    t = run(f"fetch({json.dumps(URL + '/file?path=' + name + '.cubby')},{{credentials:'include'}}).then(async r=>r.ok?await r.text():'')")
    return json.loads(t) if t else None


def put(name, scene):
    if not name.startswith('card-') and name != 'part-sail-torn':
        raise SystemExit(f'{name} is not a card')
    path = name + '.cubby'
    old = get(name)
    if old:
        scene['id'] = old['id']
    js = f"""fetch({json.dumps(URL + '/file?path=' + path)},{{method:'PUT',credentials:'include',headers:{{'Content-Type':'application/json'}},body:{json.dumps(json.dumps(scene))}}})
      .then(async r=>{{if(!r.ok)return r.status+' '+await r.text();
        const v=await fetch({json.dumps(URL + '/visibility')},{{method:'PATCH',credentials:'include',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{path:{json.dumps(path)},is_private:true}})}});
        return 'saved, visibility '+v.status}})"""
    return run(js)


if __name__ == '__main__':
    CAD.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:]:
        if sys.argv[1] == 'get':
            (CAD / f'{n}.cubby').write_text(json.dumps(get(n)))
            print(n)
        else:
            print(n, put(n, json.loads((CAD / f'{n}.cubby').read_text())))

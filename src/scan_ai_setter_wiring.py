"""Offline catalogue (Claude 16.11.2026): which story scenes switch native AI on/off for the local car, and over
which event route. Read-only on the game files; extracts only the affected EBX assets to the es-x20 analysis folder.

Risk rule: AIControlSetter EnableAIControl* reached by a Networked/Server-side route (arrives on EVERY client),
but DisableAIControl only from a client-local source (a Sequence/EventSync/trigger that may not run on the GAST)
-> 'asymmetric': the GAST can keep native AI (car stands/drives itself) after the scene.
Usage: python -I scan_ai_setter_wiring.py [--out outputs/ai-setter-wiring.json]
"""
import argparse, contextlib, io, json, re, sys
from pathlib import Path
import os   # 26.11. (Review Befund 1): no absolute account path in packaged sources; NFS_ESX20_ROOT overrides
root = Path(os.environ.get('NFS_ESX20_ROOT') or Path.home() / 'Documents' / 'Codex' / '2026-10-28' / 'es-x20' / 'work' / 'the-run')
sys.path.insert(0, str(root / 'frostbite-scripts/frostbite2'))
import dbo, noncas, ebx

GAME = Path(r'X:\EA Games\Need for Speed The Run\Need for Speed The Run')
OUT = root / 'local/cinematic-assets'
EVENTS = {0xF5CD8ECB: 'EnableAIControl', 0xDFC3863E: 'DisableAIControl', 0x2C667533: 'EnableAIControlStop',
          0x65663E92: 'EnableAIControl(autopilot)'}
NAMES = {0xFB35AD6C: 'OnEnter', 0xB8DEB0A5: 'OnStarted', 0x0DB4B330: 'Reset', 0x8BA423E4: 'Enable', 0xF90216B1: 'Disable'}
CONN = re.compile(r'EventConnection\n\t+Source (\S+)\n\t+Target (\S+)\n\t+SourceEvent::EventSpec\n\t+Id (-?\d+)\n'
                  r'\t+TargetEvent::EventSpec\n\t+Id (-?\d+)\n\t+TargetType (\S+)')
ENTITY = re.compile(r'^(\w+) ([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})', re.M)


def h(v): return int(v) & 0xFFFFFFFF


def extract(stream, asset):
    path = OUT / (asset.name + '.ebx'); path.parent.mkdir(parents=True, exist_ok=True)
    txt = path.with_suffix('.txt')
    if not txt.exists():
        pos = stream.tell(); stream.seek(asset.offset); data = stream.read(asset.size); stream.seek(pos)
        path.write_bytes(data)
        with contextlib.redirect_stdout(io.StringIO()):
            ebx.Dbx(str(path), str(OUT)).dump(str(txt))
    return txt.read_text(errors='replace')


def scan_level(level_dir):
    lv = level_dir.name; toc = level_dir / (lv + '.toc')
    setters, texts = {}, {}
    with toc.with_suffix('.sb').open('rb') as s:
        assets = {}
        for e in dbo.readToc(str(toc)).get('bundles', []):
            s.seek(e.get('offset')); b = noncas.Bundle(s)
            for a in b.ebxEntries:
                if a.name.startswith('_c4/levels/') and a.size == a.originalSize: assets.setdefault(a.name, a)
        hits = []
        for name, a in assets.items():
            pos = s.tell(); s.seek(a.offset); raw = s.read(a.size); s.seek(pos)
            if b'AIControlSetter' in raw: hits.append(name)
        parents = {n.rsplit('/', 1)[0] for n in hits} | set(hits)
        for n in sorted(parents):
            if n in assets: texts[n] = extract(s, assets[n])
    types = {}
    for t in texts.values():
        for m in ENTITY.finditer(t): types[m.group(2)] = m.group(1)
    for n, t in texts.items():
        for m in ENTITY.finditer(t):
            if m.group(1).startswith('AIControlSetter'): setters[m.group(2)] = n
    rows = []
    for n, t in texts.items():
        conns = [m.groups() for m in CONN.finditer(t)]
        for sid, layer in setters.items():
            ins = [(src, h(se), h(te), tt.split('_')[-1]) for src, dst, se, te, tt in conns if dst.endswith(sid)]
            if not ins: continue
            on = [x for x in ins if x[2] in (0xF5CD8ECB, 0x2C667533, 0x65663E92)]
            off = [x for x in ins if x[2] == 0xDFC3863E]
            def describe(x):
                return dict(source=types.get(x[0].split('/')[-1], '?'), source_id=x[0].split('/')[-1][:8],
                            event=NAMES.get(x[1], '%08x' % x[1]), action=EVENTS.get(x[2], '%08x' % x[2]), route=x[3])
            networked_on = any(x[3] != 'Client' for x in on)
            local_only_off = bool(off) and all(x[3] == 'Client' for x in off)
            rows.append(dict(level=lv, scene=n.split('/', 3)[-1], setter=sid[:8], on=[describe(x) for x in on],
                             off=[describe(x) for x in off],
                             risk='asymmetric' if networked_on and (local_only_off or not off) else
                                  ('no-off' if on and not off else 'symmetric')))
    return rows


def main():
    p = argparse.ArgumentParser(); p.add_argument('--out', type=Path, default=Path('outputs/ai-setter-wiring.json'))
    args = p.parse_args()
    rows = []
    for d in sorted((GAME / 'Data/Win32/_c4/Levels').iterdir()):
        if not (d / (d.name + '.toc')).exists(): continue
        r = scan_level(d); rows += r; print(d.name, len(r), 'setter wirings', flush=True)
    args.out.write_text(json.dumps(rows, indent=1), encoding='utf-8')
    for r in rows:
        if r['risk'] != 'symmetric':
            print('%-10s %-28s %-48s on=%s off=%s' % (r['risk'], r['level'][:28], r['scene'][:48],
                  [(x['action'], x['route'], x['source'][:14]) for x in r['on']], [(x['route'], x['source'][:14], x['event']) for x in r['off']]))
    print('written', args.out)


if __name__ == '__main__':
    main()

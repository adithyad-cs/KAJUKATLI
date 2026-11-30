"""Build a Markdown results table from benchmark JSON (no hand transcription). Usage: python3 -I bench_table.py OUT.md in1.json in2.json ..."""
import json, sys
out, ins = sys.argv[1], sys.argv[2:]
rows = []
for f in ins:
    tag = f.split('/')[-1].replace('.json', '')
    for d in json.load(open(f)):
        d['_run'] = tag; rows.append(d)
L = ["| Run | Engine | Mode | Grid (voxels) | Data gen ms | Upload+first frame ms | Mean frame ms | p95 ms | JS heap MB | Extra |", "|---|---|---|---|---|---|---|---|---|---|"]
for d in rows:
    if d.get('test') == 'context-switch':
        L.append(f"| {d['_run']} | three→vtk.js | context switch | 128×128×48 | – | – | – | – | " + ' → '.join(str(s.get('heapMB')) for s in d['steps']) + f" | steps(ms): " + ', '.join(f"{s['step']}={s['ms']}" for s in d['steps']) + f"; contextLost={d['steps'][1].get('contextLostEvent')}; canvases={d.get('canvasesInDom')}; errors={len(d['errors'])} |")
        continue
    extra = []
    if d.get('isoTriangles') is not None: extra.append(f"MC extract {d['isoExtractMs']} ms, {d['isoTriangles']} tris")
    if d.get('pickMeanMs') is not None: extra.append(f"pick mean {d['pickMeanMs']} ms / p95 {d['pickP95Ms']} ms ({d['picks']} picks)")
    if d.get('errors'): extra.append('ERR ' + '; '.join(d['errors'])[:80])
    g = d.get('dims', '?').replace('x', '×')
    L.append(f"| {d['_run']} | {d.get('engine')} | {d.get('mode')} | {g} ({d.get('voxels', 0):,}) | {d.get('dataGenMs')} | {d.get('uploadAndFirstFrameMs')} | {d.get('meanFrameMs')} | {d.get('p95FrameMs')} | {d.get('heapUsedMB')} | {'; '.join(extra)} |")
open(out, 'w').write('\n'.join(L) + '\n')
print(len(rows), 'rows')

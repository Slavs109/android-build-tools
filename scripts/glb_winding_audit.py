"""Find inside-out parts in GLB files. Usage: python3 scripts/glb_winding_audit.py model.glb [...]

Blender's viewport and Cycles draw both sides of a face, so inverted parts look fine there and turn hollow or
black in Godot, which culls back faces. Every closed connected component must enclose a positive volume.
Open cloth, single-sided cards and double-sided materials are not judged. Standard library only; exit code 1 on findings.
"""
import array, json, struct, sys
FMT = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def inverted_components(pos, idx):
    key, ids = {}, []
    for i in range(0, len(pos), 3):
        ids.append(key.setdefault(tuple(round(c, 5) for c in pos[i:i + 3]), len(key)))
    parent = list(range(len(key)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    edges = {}
    for t in range(0, len(idx), 3):
        a, b, c = (ids[idx[t + k]] for k in range(3))
        parent[find(a)] = find(b); parent[find(b)] = find(c)
        for e in ((a, b), (b, c), (c, a)):
            k = (min(e), max(e)); edges[k] = edges.get(k, 0) + 1
    opened = {find(k[0]) for k, n in edges.items() if n == 1}
    volume = {}
    for t in range(0, len(idx), 3):
        p, q, r = (pos[idx[t + k] * 3:idx[t + k] * 3 + 3] for k in range(3)); f = find(ids[idx[t]])
        volume[f] = volume.get(f, 0) + p[0] * (q[1] * r[2] - q[2] * r[1]) - p[1] * (q[0] * r[2] - q[2] * r[0]) + p[2] * (q[0] * r[1] - q[1] * r[0])
    return sum(1 for f, v in volume.items() if f not in opened and v < -1e-9)

def audit(path):
    raw = open(path, 'rb').read()
    if raw[:4] != b'glTF': raise ValueError(f'{path}: not a GLB')
    n = struct.unpack('<I', raw[12:16])[0]; doc = json.loads(raw[20:20 + n]); body = raw[28 + n:]
    def accessor(i):
        a = doc['accessors'][i]; v = doc['bufferViews'][a['bufferView']]; w = WIDTH[a['type']]; x = array.array(FMT[a['componentType']])
        size = w * x.itemsize; stride = v.get('byteStride', size); o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        x.frombytes(b''.join(body[o + k * stride:o + k * stride + size] for k in range(a['count'])) if stride != size else body[o:o + size * a['count']]); return x
    found = []
    for mesh in doc.get('meshes', []):
        for p in mesh['primitives']:
            if p.get('mode', 4) != 4 or 'indices' not in p: continue
            mat = doc.get('materials', [{}])[p['material']] if 'material' in p else {}
            if mat.get('doubleSided'): continue
            bad = inverted_components(accessor(p['attributes']['POSITION']), accessor(p['indices']))
            if bad: found.append((mesh.get('name', '?'), mat.get('name', '?'), bad))
    return found

if __name__ == '__main__':
    failed = False
    for path in sys.argv[1:]:
        for mesh, material, n in audit(path):
            failed = True; print(f'{path}: {mesh} / {material}: {n} inside-out part(s)')
    print('FAIL' if failed else 'OK'); sys.exit(failed)

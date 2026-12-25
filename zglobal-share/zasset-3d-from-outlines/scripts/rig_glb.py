"""Write a car body as a GLB on the rig of the car the game uses now: same node names, wheel centres and wheel meshes."""
import json
import struct

import numpy as np


def linear(hexa):
    c = np.array([int(hexa[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def primitives(t, n, m):
    """Per material: vertices with normals, and indices."""
    for name in sorted(set(m)):
        k = m == name
        v = np.concatenate([t[k].reshape(-1, 3), n[k].reshape(-1, 3)], 1)
        _, first, idx = np.unique(np.round(np.concatenate([v[:, :3] * 2e4, v[:, 3:] * 100], 1)).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        yield name, v[first].astype('<f4'), idx.ravel()


def spread(t, step=.012):
    """Points all over the triangles, at most `step` apart."""
    parts = [t.reshape(-1, 3)]
    n = np.clip(np.ceil(np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) / step), 1, 200).astype(int)
    for k in np.unique(n[n > 1]):
        i, j = (v[np.add(*np.mgrid[:k + 1, :k + 1]) <= k] for v in np.mgrid[:k + 1, :k + 1])
        parts.append(np.einsum('ab,tbc->tac', np.stack([i, j, k - i - j], 1) / k, t[n == k]).reshape(-1, 3))
    return np.concatenate(parts)


def rig_report(t, tyres, wheelbase=2.65, track=1.555, lock=34):
    """Room round each tyre, measured on the finished body as tools/vehicles/rig_vehicle.py does (the tests read these)."""
    p = spread(t[t[:, :, 1].min(1) < .85].astype(float))
    inside, above, turned = {}, {}, {}
    for w, (centre, half, r) in tyres.items():
        s = 1 if centre[0] > 0 else -1
        q, side = p - centre, s * p[:, 0]
        beside = (np.abs(q[:, 2]) < 1.2 * r) & (q[:, 1] >= 0) & (q[:, 1] <= r + .1)
        inside[w] = round(float(side[beside].max() - s * centre[0] - half), 4)
        k = (side >= s * centre[0] + half - .005) & (q[:, 1] > 0) & (np.abs(q[:, 2]) < .7 * r)
        above[w] = round(float(np.hypot(q[k, 1], q[k, 2]).min() - r), 4)
        if w[0] == 'F':
            reach = 0.0                                                      # how deep the body gets into the tyre at full lock, either way
            for way in (1, -1):
                a = way * np.arctan(wheelbase / (wheelbase / np.tan(np.radians(lock)) - way * s * track / 2))
                x, f = np.cos(a) * q[:, 0] - np.sin(a) * q[:, 2], np.sin(a) * q[:, 0] + np.cos(a) * q[:, 2]
                rr = np.hypot(f, q[:, 1])[np.abs(x) < half - .004]
                rr = rr[rr > .5 * r]
                reach = max(reach, r - float(rr.min()))
            turned[w] = round(reach, 4)
    return dict(
        bodyEnvelopeWidthM=round(float(2 * np.abs(p[p[:, 1] < .8, 0]).max()), 4),
        tyreInsideBodyM=inside, tyreInsideBodyMethod='Outer face of the tyre (hub decoration left out) to the outermost body surface beside its upper half, within 1.2 tyre radii fore and aft.',
        tyreArchClearanceM=above, tyreArchClearanceMethod='Least radial gap over the tyre to the body surface level with or outside its outer face, within 0.7 tyre radii fore and aft.',
        fullLockOverlapM=turned, fullLockOverlapMethod=f'How deep any body surface lies inside the turned front tyre at {lock} degrees of road-wheel steer (Ackermann), both ways. 0 = the tyre turns freely.',
        sampling='Points at most 12 mm apart on every body triangle.')


def export(pieces, path, wheels, colour, rough, generator, alpha={}, spec=None):
    """pieces: (triangles, normals, material names); `alpha` lists see-through materials; spec: the car's numbers (kit/views.py). Returns triangles per material."""
    b = wheels.read_bytes()
    size = struct.unpack_from('<I', b, 12)[0]
    old, raw = json.loads(b[20:20 + size]), b[28 + size:]
    t, n, m = (np.concatenate([p[i] for p in pieces]) for i in range(3))
    doc = dict(asset=dict(version='2.0', generator=generator), scene=0, scenes=[dict(nodes=[0])], nodes=[], materials=[], meshes=[], bufferViews=[], accessors=[])
    blob, count = b'', {}

    def add(a, kind, comp, **k):
        nonlocal blob
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=34963 if kind == 'SCALAR' else 34962))
        doc['accessors'].append(dict(bufferView=len(doc['bufferViews']) - 1, componentType=comp, count=a.size if kind == 'SCALAR' else len(a), type=kind, **k))
        blob += a.tobytes() + b'\0' * (-a.nbytes % 4)
        return len(doc['accessors']) - 1

    def primitive(v, idx, material):
        small = len(v) < 65536
        return dict(attributes=dict(POSITION=add(v[:, :3], 'VEC3', 5126, min=v[:, :3].min(0).tolist(), max=v[:, :3].max(0).tolist()), NORMAL=add(v[:, 3:], 'VEC3', 5126)),
                    indices=add(idx.astype('<u2' if small else '<u4'), 'SCALAR', 5123 if small else 5125), material=material)
    body = []
    for name, v, idx in primitives(t, n, m):
        doc['materials'].append(dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[*linear(colour[name]).tolist(), alpha.get(name, 1)], metallicFactor=0, roughnessFactor=rough.get(name, .42)), **(dict(alphaMode='BLEND') if name in alpha else {})))
        body.append(primitive(v, idx, len(doc['materials']) - 1))
        count[name] = len(idx) // 3
    doc['meshes'].append(dict(name='Body', primitives=body))

    def acc(i):
        a, v = old['accessors'][i], old['bufferViews'][old['accessors'][i]['bufferView']]
        k = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        return np.frombuffer(raw, {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']], a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    at = {x['name']: x for x in old['nodes']}
    used, tyres = {}, {}
    count['wheels'] = 0
    doc['nodes'] = [dict(name='Vehicle', children=[1, 2, 3, 4, 5]), dict(name='Body', mesh=0)]
    for w in ('FL', 'FR', 'RL', 'RR'):
        parts = []
        for q in old['meshes'][at[f'Wheel_{w}']['mesh']]['primitives']:
            if q['material'] not in used:
                doc['materials'].append(old['materials'][q['material']])
                used[q['material']] = len(doc['materials']) - 1
            v = np.concatenate([acc(q['attributes']['POSITION']), acc(q['attributes']['NORMAL'])], 1).astype('<f4')
            idx = acc(q['indices']).ravel()
            count['wheels'] += len(idx) // 3
            if old['materials'][q['material']]['name'] == 'rubber':
                tyres[w] = np.array(at[f'Steer_{w}']['translation']), float(np.abs(v[:, 0]).max()), float(np.hypot(v[:, 1], v[:, 2]).max())
            parts.append(primitive(v, idx, used[q['material']]))
        doc['meshes'].append(dict(name=f'Wheel_{w}', primitives=parts))
        doc['nodes'].append(dict(name=f'Steer_{w}', translation=at[f'Steer_{w}']['translation']))
    for i, w in enumerate(('FL', 'FR', 'RL', 'RR')):
        doc['nodes'].append(dict(name=f'Wheel_{w}', mesh=1 + i))
        doc['nodes'][2 + i]['children'] = [6 + i]
    if len(tyres) < 4:
        raise SystemExit(f"{wheels.name}: no material named 'rubber' on some wheels, so the tyre room cannot be measured")
    doc['asset']['extras'] = dict(rig=dict(source=f'vehicle-art/experiments/{generator}', **rig_report(t, tyres, **({} if spec is None else dict(wheelbase=spec['wheelbase'], track=spec['track_front'], lock=spec['lock'])))), wheels=old['asset'].get('extras', {}).get('wheels'))
    doc['buffers'] = [dict(byteLength=len(blob))]
    j = json.dumps(doc, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    path.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x004E4942) + blob)
    return count

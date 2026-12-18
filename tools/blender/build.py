import bpy, bmesh, json, math, struct, sys
from mathutils import Matrix, Vector

import os
D = os.path.dirname(os.path.abspath(__file__)) + '/'
data = json.load(open(D + 'shapes.json'))
POLE = {'glaive', 'spear', 'scythe', 'axe'}
PARTS = ['hips', 'torso', 'uaL', 'uaR', 'faL', 'faR', 'thL', 'thR', 'shL', 'shR']
only = [x for x in sys.argv[sys.argv.index('--') + 1:] if not x.startswith('--')] if '--' in sys.argv else []


def part_of(q, a):
    x, y, z = q
    X = abs(x); s = 'L' if x > 0 else 'R'
    sh = a['sh']; hx = -(6.9 + (sh - 1) * 1.3) - .3
    if a['wp'] in POLE and x < 0 and abs(x - hx) < 1.1 and (z > 2.6 or z < -1.4 or y < 19.5): return 'faR'
    if a['wp'] == 'bazooka' and x < -5.3 and y > 35.6: return 'torso'
    if z < -3.4 and y > 18: return 'torso'
    if X < .95 and z < -2.5 and y < 26: return 'hips'
    if X >= 5.3 and y < 37.5: return ('ua' if y >= 25.8 else 'fa') + s
    if y < 21.5: return ('th' if y >= 15.3 else 'sh') + s
    if y < 26: return 'hips'
    return 'torso'


def pivots(a):
    sh = a['sh']; ax = 6.9 + (sh - 1) * 1.28
    return {'hips': (0, 22.3, 0), 'torso': (0, 26, 0), 'uaL': (ax, 32.5, 0), 'uaR': (-ax, 32.5, 0),
            'faL': (ax + .1, 26.6, 0), 'faR': (-ax - .1, 26.6, 0), 'thL': (2.6, 22.3, .2), 'thR': (-2.6, 22.3, .2),
            'shL': (2.6, 15.3, .4), 'shR': (-2.6, 15.3, .4)}


def colmat(s):
    m = s['m']  # column-major THREE matrix
    return Matrix(((m[0], m[4], m[8], m[12]), (m[1], m[5], m[9], m[13]), (m[2], m[6], m[10], m[14]), (0, 0, 0, 1)))


def add_shape(bm, s, cidx):
    """append one primitive into bm, return list of new faces"""
    tmp = bmesh.new()
    t = s['t']
    if t == 0 or t == 4:
        hx, hy, hz = s['h']
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.scale(tmp, vec=(hx * 2, hy * 2, hz * 2), verts=tmp.verts)
        if t == 4:
            kx, kz = s['k']
            for vv in tmp.verts:
                if vv.co.y > 0: vv.co.x *= kx; vv.co.z *= kz
        off = min(.34, .2 * min(hx, hy, hz) * 2)
        md = 2 * min(hx, hy, hz)
        if off > .02 and md >= .2:
            bmesh.ops.bevel(tmp, geom=tmp.edges[:] + tmp.verts[:], offset=off, segments=2 if md >= .45 else 1, profile=.5, affect='EDGES', clamp_overlap=True)
        bmesh.ops.translate(tmp, vec=s['p'], verts=tmp.verts)
    elif t == 1:
        bmesh.ops.create_uvsphere(tmp, u_segments=16, v_segments=10, radius=1.0)
        bmesh.ops.scale(tmp, vec=s['r'], verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=s['p'], verts=tmp.verts)
    elif t == 2:
        a = Vector(s['a']); d = Vector(s['d']); r = s['r']; L = d.length
        seg = 10 if r > .3 else 8
        if L > 1e-4:
            bmesh.ops.create_cone(tmp, cap_ends=False, segments=seg, radius1=r, radius2=r, depth=L)
            rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
            bmesh.ops.transform(tmp, matrix=Matrix.Translation(a + d / 2) @ rot, verts=tmp.verts)
        for e in (a, a + d):
            sp = bmesh.new(); bmesh.ops.create_uvsphere(sp, u_segments=seg, v_segments=6, radius=r)
            bmesh.ops.translate(sp, vec=e, verts=sp.verts)
            me = bpy.data.meshes.new('t'); sp.to_mesh(me); sp.free(); tmp.from_mesh(me); bpy.data.meshes.remove(me)
    else:
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=20, radius1=s['r'], radius2=s['r'], depth=s['hh'] * 2)
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 4, 'X'), verts=tmp.verts)
        rim = [e for e in tmp.edges if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < .5]
        off = min(.3, .25 * s['hh'] * 2)
        if off > .02 and rim:
            bmesh.ops.bevel(tmp, geom=rim, offset=off, segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
        bmesh.ops.translate(tmp, vec=s['p'], verts=tmp.verts)
    bmesh.ops.transform(tmp, matrix=colmat(s), verts=tmp.verts)
    for f in tmp.faces:
        f.material_index = cidx
        f.smooth = True
    me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free()
    bm.from_mesh(me); bpy.data.meshes.remove(me)


def build(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PV = pivots(a)
    keys = sorted(a['cols'].keys(), key=int)
    cindex = {k: i for i, k in enumerate(keys)}
    glow = set(a['glow'])
    groups = {}
    fr = None
    for s in a['shapes']:
        if a['id'] == 'bat' and s['t'] == 2 and abs(s['r'] - .12) < 1e-6:
            fr = s['c']; continue  # membrane strands -> real membrane below
        p = part_of(s['ctr'], a); g = int(s['c']) in glow
        groups.setdefault((p, g), []).append(s)
    objs = {}
    for (p, g), lst in groups.items():
        bm = bmesh.new()
        for s in lst: add_shape(bm, s, cindex[str(s['c'])])
        if fr is not None and (p, g) == ('torso', False):
            for sd in (-1, 1):
                A = (3, 34, -4.6); C = (11, 38, -6); Bs = [(15, 30, -6.6), (12, 22, -6), (7, 25, -5.2)]
                pts = [A, C] + Bs
                for off in (-.06, .06):
                    vs = [bm.verts.new((sd * x, y, z + off)) for (x, y, z) in pts]
                    tris = [(0, 1, 2), (0, 2, 3), (0, 3, 4)]
                    for t in tris:
                        f = bm.faces.new([vs[i] for i in (t if (off > 0) == (sd > 0) else t[::-1])])
                        f.material_index = cindex[str(fr)]; f.smooth = False
        bmesh.ops.translate(bm, vec=[-v for v in PV[p]], verts=bm.verts)
        me = bpy.data.meshes.new(f'{a["id"]}_{p}_{int(g)}'); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(ob)
        ob.location = PV[p]
        for k in keys:  # materials (for blender renders)
            mn = f'{a["id"]}_c{k}'
            mat = bpy.data.materials.get(mn)
            if not mat:
                mat = bpy.data.materials.new(mn); mat.use_nodes = True
                h = a['cols'][k].lstrip('#'); rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
                lin = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
                bsdf = mat.node_tree.nodes['Principled BSDF']
                bsdf.inputs['Base Color'].default_value = (*lin, 1)
                bsdf.inputs['Metallic'].default_value = .35; bsdf.inputs['Roughness'].default_value = .38
                if int(k) in glow:
                    bsdf.inputs['Emission Color'].default_value = (*lin, 1); bsdf.inputs['Emission Strength'].default_value = 6
            me.materials.append(mat)
        wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.mode = 'FACE_AREA'; wn.weight = 100; wn.keep_sharp = False
        objs[(p, g)] = ob
    return objs, keys


def export(a, objs, keys, out):
    dg = bpy.context.evaluated_depsgraph_get()
    pal = [a['cols'][k] for k in keys]
    out += struct.pack('<B', len(a['id'])) + a['id'].encode()
    out += struct.pack('<B', len(pal))
    for h in pal: out += bytes(int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
    out += struct.pack('<B', len(objs))
    nv = 0
    for (p, g), ob in objs.items():
        ev = ob.evaluated_get(dg); me = ev.to_mesh()
        me.calc_loop_triangles()
        cn = me.corner_normals
        vmap = {}; P = []; N = []; C = []; I = []
        for tri in me.loop_triangles:
            ci = tri.material_index
            for li in tri.loops:
                vi = me.loops[li].vertex_index; co = me.vertices[vi].co; n = cn[li].vector
                key = (round(co.x * 256), round(co.y * 256), round(co.z * 256), round(n.x * 127), round(n.y * 127), round(n.z * 127), ci)
                idx = vmap.get(key)
                if idx is None:
                    idx = len(P); vmap[key] = idx; P.append(key[:3]); N.append(key[3:6]); C.append(ci)
                I.append(idx)
        ev.to_mesh_clear()
        name = p.encode()
        out += struct.pack('<B', len(name)) + name + struct.pack('<BII', int(g), len(P), len(I))
        for q in P: out += struct.pack('<hhh', *q)
        for q in N: out += struct.pack('<bbb', *q)
        out += bytes(C)
        if len(P) > 65535:
            out += struct.pack(f'<{len(I)}I', *I)
        else:
            out += struct.pack(f'<{len(I)}H', *I)
        nv += len(P)
    return nv


def render(path, ids):
    pass


if __name__ == '__main__':
    out = bytearray(b'AXM1') + struct.pack('<H', len([a for a in data if not only or a['id'] in only]))
    tot = 0
    for a in data:
        if only and a['id'] not in only: continue
        objs, keys = build(a)
        nv = export(a, objs, keys, out)
        tot += nv
        if '--blend' in sys.argv or only:
            bpy.ops.wm.save_as_mainfile(filepath=D + a['id'] + '.blend')
        print(a['id'], 'verts', nv, flush=True)
    open(D + ('mechs.bin' if not only else 'test.bin'), 'wb').write(out)
    print('total verts', tot, 'bytes', len(out))

"""Ayudas para modelar piezas sencillas en Blender y exportarlas a GLB. Medidas en metros, z hacia arriba."""
import bpy, math
MATS = {}; PARTS = []

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear(); PARTS.clear()

def mat(name, color, rough=.5, metal=0, emis=0, alpha=1):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    lin = [((c/255)/12.92 if c/255 <= .04045 else ((c/255+.055)/1.055)**2.4) for c in ((color>>16)&255, (color>>8)&255, color&255)]
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emis:
        b.inputs['Emission Color'].default_value = (*lin, 1); b.inputs['Emission Strength'].default_value = emis
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    MATS[name] = m; return m

def _fin(o, m, rot=None, smooth=True):
    o.data.materials.append(m)
    if rot: o.rotation_euler = rot
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    PARTS.append(o); return o

def _apply(o):
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)

def box(w, d, h, x, y, z, m, bevel=.02, seg=2, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z+h/2)); o = bpy.context.object
    o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = min(bevel, min(w, d, h)*.45)
    if b > 0:
        md = o.modifiers.new('b', 'BEVEL'); md.width = b; md.segments = seg; md.harden_normals = False
        wn = o.modifiers.new('n', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; _smooth(o); _apply(o)
    return _fin(o, m, rot)

def _smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def soft(w, d, h, x, y, z, m, puff=.35, rot=None):
    """Cojín: caja con las esquinas muy redondeadas y las caras algo hinchadas."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z+h/2)); o = bpy.context.object
    o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    md = o.modifiers.new('b', 'BEVEL'); md.width = min(w, d, h)*puff; md.segments = 2
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = 1; _apply(o)
    for v in o.data.vertices:
        u, t = 2*v.co.x/w, 2*v.co.y/d
        v.co.z += h*.16*max(0, 1-u*u)*max(0, 1-t*t)*(1 if v.co.z > 0 else -.3)
    return _fin(o, m, rot)

def cyl(r, h, x, y, z, m, r2=None, seg=24, rot=None, bevel=.0):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, location=(x, y, z+h/2)); o = bpy.context.object
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'
    md = o.modifiers.new('e', 'EDGE_SPLIT'); md.split_angle = math.radians(40); _apply(o)
    return _fin(o, m, rot)

def ball(r, x, y, z, m, scale=(1, 1, 1), seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(6, seg//2), radius=r, location=(x, y, z)); o = bpy.context.object
    o.scale = scale; return _fin(o, m)

def tube(pts, r, m, seg=8, cyclic=False, smooth=True):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = max(1, seg//4); c.resolution_u = 6; c.use_fill_caps = True
    s = c.splines.new('NURBS' if smooth else 'POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    if smooth: s.use_endpoint_u = True; s.order_u = min(4, len(pts))
    s.use_cyclic_u = cyclic
    o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH'); return _fin(bpy.context.object, m)

def lathe(prof, x, y, z, m, seg=28):
    vs, fs = [], []; n = len(prof)
    for i in range(seg):
        a = 2*math.pi*i/seg
        vs += [(r*math.cos(a), r*math.sin(a), h) for r, h in prof]
    for i in range(seg):
        j = (i+1) % seg
        fs += [(i*n+k, j*n+k, j*n+k+1, i*n+k+1) for k in range(n-1)]
    me = bpy.data.meshes.new('l'); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new('l', me); o.location = (x, y, z); bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    md = o.modifiers.new('e', 'EDGE_SPLIT'); md.split_angle = math.radians(50); _apply(o)
    return _fin(o, m)

def extrude(pts, h, x, y, z, m, bevel=.02, rot=None):
    n = len(pts); vs = [(px, py, 0) for px, py in pts]+[(px, py, h) for px, py in pts]
    fs = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    me = bpy.data.meshes.new('x'); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new('x', me); o.location = (x, y, z); bpy.context.collection.objects.link(o)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'
    md = o.modifiers.new('e', 'EDGE_SPLIT'); md.split_angle = math.radians(35); _apply(o)
    return _fin(o, m, rot)

def join(name):
    """Une todo lo creado desde el último join en una sola pieza con ese nombre."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in PARTS: o.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join(); o = bpy.context.object; o.name = name; o.data.name = name; PARTS.clear(); return o

def export(path):
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True, export_texcoords=False, export_animations=False)
    tris = sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print('GLB', path, tris, 'triangulos')

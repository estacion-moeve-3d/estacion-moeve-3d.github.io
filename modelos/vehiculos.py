"""Coches y árbol de la estación. Uso: blender -b --python modelos/vehiculos.py   →  modelos/vehiculos.glb
   El morro mira hacia -y (en la web, +z). La pintura se llama «pintura» y la web le pone el color de cada coche."""
import sys, os, math, bpy, random
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
from b3d import *
import b3d
reset(); pi = math.pi
paint = mat('pintura', 0xffffff, .28, .3); glass = mat('cristal', 0x141b26, .08, .4); dark = mat('plastico', 0x1b1d21, .6); tire = mat('rueda', 0x17181a, .85)
rim = mat('llanta', 0xc4c8cd, .3, .85); head = mat('faro', 0xfff6dd, .2, 0, 1); tail = mat('piloto', 0xe0281c, .3, 0, 1); plate = mat('matricula', 0xf2f2ee, .5)

def curva(p, y):
    """interpola suave una lista de (y, valor)"""
    if y <= p[0][0]: return p[0][1]
    for (a, u), (b, v) in zip(p, p[1:]):
        if y <= b: k = (y-a)/(b-a); k = k*k*(3-2*k); return u+(v-u)*k
    return p[-1][1]

def loft(y0, y1, bajo, alto, ancho, mats, elegir, n=44, m=36, e=.42, cierre=0):
    vs, fs = [], []
    for i in range(n+1):
        y = y0+(y1-y0)*i/n; b, a, w = curva(bajo, y), curva(alto, y), curva(ancho, y)
        for j in range(m):
            t = 2*pi*j/m; c, s = math.cos(t), math.sin(t)
            z = (a+b)/2+(a-b)/2*math.copysign(abs(s)**e, s); r = (z-b)/(a-b) if a > b else 0
            vs.append((w*math.copysign(abs(c)**e, c)*(1-cierre*r), y, z))
    for i in range(n): fs += [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for j in range(m)]
    fs += [tuple(range(m))[::-1], tuple(range(n*m, n*m+m))]
    me = bpy.data.meshes.new('loft'); me.from_pydata(vs, [], [f[::-1] for f in fs]); me.update()
    o = bpy.data.objects.new('loft', me); bpy.context.collection.objects.link(o)
    for q in mats: me.materials.append(q)
    for p in me.polygons:
        p.use_smooth = True; c = p.center; b, a = curva(bajo, c.y), curva(alto, c.y); p.material_index = elegir(c, (c.z-b)/max(.01, a-b), p.normal)
    b3d.PARTS.append(o); return o

def coche(nombre, L, W, capo, techo, cab, maletero, alto_bajo=.24, rueda=.34, batalla=.31):
    h = L/2; f, r = -h, h
    loft(f, r, [(f, alto_bajo+.12), (f+.25, alto_bajo), (r-.25, alto_bajo+.02), (r, alto_bajo+.16)],
         [(f, capo-.24), (f+.3, capo-.07), (cab[0], capo), (cab[1], capo+.03), (r-.25, maletero), (r, maletero-.16)],
         [(f, W*.40), (f+.35, W*.485), (0, W*.5), (r-.35, W*.49), (r, W*.42)], [paint, dark], lambda c, k, n: 1 if k < .16 else 0)
    p1, p2, q2, q1 = cab  # base del parabrisas, base de la luna, techo atrás, techo delante
    pilar = [q1-.03, (q1+q2)/2+.02, q2-.08]
    loft(p1, p2, [(p1, capo-.12), (p2, capo-.1)], [(p1, capo+.0), (q1, techo), ((q1+q2)/2, techo+.03), (q2, techo-.02), (p2, maletero-.01)],
         [(p1, W*.40), (q1, W*.455), (q2, W*.45), (p2, W*.40)], [glass, paint], lambda c, k, n: 1 if (k > .9 and q1-.04 < c.y < q2+.06) or any(abs(c.y-u) < .045 and abs(n.x) > .5 for u in pilar) else 0, n=60, e=.5, cierre=.2)
    for sy in (-1, 1):
        y = sy*L*batalla+(.02 if sy > 0 else -.06)
        for s in (-1, 1):
            x = s*(W*.5-.1)
            cyl(rueda+.055, .1, 0, 0, 0, dark, rot=(0, pi/2, 0), seg=28); b3d.PARTS[-1].location = (s*(W*.5-.045), y, rueda+.02)
            cyl(rueda, .22, 0, 0, 0, tire, rot=(0, pi/2, 0), seg=28, bevel=.03); b3d.PARTS[-1].location = (x+s*.03, y, rueda)
            cyl(rueda*.66, .03, 0, 0, 0, rim, rot=(0, pi/2, 0), seg=20, bevel=.008); b3d.PARTS[-1].location = (x+s*.145, y, rueda)
            for k in range(5): box(.012, .05, rueda*.56, x+s*.165, y+math.sin(k*2*pi/5)*rueda*.33, rueda+math.cos(k*2*pi/5)*rueda*.33-rueda*.28, dark, 0, rot=(-k*2*pi/5, 0, 0))
    zf = capo-.24; zt = maletero-.24
    for s in (-1, 1):
        box(W*.2, .16, .085, s*W*.32, f+.1, zf-.02, head, .03, rot=(0, 0, s*.32)); box(W*.2, .14, .09, s*W*.34, r-.07, zt-.02, tail, .03, rot=(0, 0, -s*.28))
        box(.07, .16, .1, s*(W*.445), p1+.34, capo-.03, paint, .03)
    box(W*.42, .05, .1, 0, f+.01, zf-.17, dark, .02); box(.5, .03, .1, 0, r+.005, zt-.2, plate, .008); box(.5, .03, .09, 0, f-.012, zf-.28, plate, .008)
    join(nombre)

coche('berlina', 4.5, 1.86, .86, 1.42, (-.95, 1.72, .75, -.18), .93)
coche('compacto', 3.95, 1.8, .88, 1.47, (-.92, 1.9, 1.35, -.28), 1.02)
coche('suv', 4.55, 1.94, 1.02, 1.68, (-1.0, 2.15, 1.62, -.32), 1.12, .32, .38)

random.seed(4); hoja = mat('hoja', 0x6a9f4e, .95); hoja2 = mat('hoja2', 0x86b95e, .95); tronco = mat('tronco', 0x74533a, .9)
tube([(0, 0, 0), (.03, .02, .8), (-.03, 0, 1.6), (.02, .02, 2.4)], .13, tronco, 8); tube([(0, 0, 1.3), (.35, .1, 1.8), (.55, .15, 2.2)], .06, tronco, 6); tube([(0, 0, 1.4), (-.3, -.2, 1.9), (-.45, -.3, 2.2)], .055, tronco, 6)
for i, (x, y, z, r) in enumerate(((0, 0, 2.75, .95), (.62, .2, 2.45, .68), (-.55, -.32, 2.5, .7), (.1, -.62, 2.35, .6), (-.2, .62, 2.55, .64), (.25, .1, 3.4, .62), (-.35, .15, 3.15, .55))):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, z)); o = bpy.context.object
    for v in o.data.vertices: v.co *= 1+.1*math.sin(v.co.x*9+i)*math.sin(v.co.y*8+i*2)*math.sin(v.co.z*9)+random.uniform(-.045, .045)
    b3d._fin(o, hoja2 if i in (1, 5, 4) else hoja, smooth=False)
join('arbol')
export(os.path.join(D, 'vehiculos.glb'))
if 'foto' in sys.argv:
    from mathutils import Vector
    sc = bpy.context.scene; obs = {o.name: o for o in sc.objects}
    for n, x, c in (('berlina', -3.4, (.02, .15, .3)), ('compacto', 0, (.7, .06, .03)), ('suv', 3.4, (.02, .3, .28)), ('arbol', 6.4, None)):
        obs[n].location.x = x
    MATS['pintura'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.02, .28, .27, 1)
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat('suelo', 0xb0aca6, .8))
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 3; l.angle = .1; lo = bpy.data.objects.new('s', l); lo.rotation_euler = (.7, .3, .5); sc.collection.objects.link(lo)
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.8, .85, .95, 1); sc.world = w
    c = bpy.data.cameras.new('c'); c.lens = 45; co = bpy.data.objects.new('c', c); co.location = (-4.5, -12, 5.5); co.rotation_euler = (Vector((1.3, 0, .9))-co.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(co); sc.camera = co
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 1500; sc.render.resolution_y = 700; sc.render.filepath = '/private/tmp/claude-502/s/997569160576/scratchpad/coches.png'; bpy.ops.render.render(write_still=True)

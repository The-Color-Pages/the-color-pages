"""Color Pages cartridge meshes. Dimensions are millimetres, front +Z, top +Y.

build_cartridge adds its meshes to the active collection and returns them. The
shell is 57 by 65 mm. The front label spans 42 by 36 mm, centred at (0,-5),
with 2 mm corner radii and a printed surface at Z=3.33 mm.
"""
import math
from pathlib import Path

import bpy


LABEL_WIDTH, LABEL_HEIGHT = 42.0, 36.0
LABEL_Y, LABEL_Z = -5.0, 3.33
FRONT_Z, BACK_Z = 3.66, -3.93


def linear_color(value):
    rgb = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb) + (1,)


def material(name, color, roughness, metallic=0, coat=0, coat_roughness=.22, transmission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = linear_color(color)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    for key, value in {'Base Color': mat.diffuse_color, 'Roughness': roughness,
                       'Metallic': metallic, 'Coat Weight': coat, 'Coat Roughness': coat_roughness,
                       'Transmission Weight': transmission, 'IOR': 1.49}.items():
        shader.inputs[key].default_value = value
    return mat


def microtexture(mat, frequency, strength, height_metres):
    """Fine molded texture in Blender; glTF retains numeric surface roughness.

    The renderer scales each model-space millimetre to .001 scene units.
    The Noise field uses original local millimetres; Bump uses world metres.
    """
    tree = mat.node_tree
    coord = tree.nodes.new('ShaderNodeTexCoord')
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.label = 'Fine grain in the mold'
    noise.inputs['Scale'].default_value = frequency
    noise.inputs['Detail'].default_value = 1.5
    noise.inputs['Roughness'].default_value = .58
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = height_metres
    tree.links.new(coord.outputs['Object'], noise.inputs['Vector'])
    tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], tree.nodes.get('Principled BSDF').inputs['Normal'])


def rounded_rect(x, y, width, height, radius, steps=8):
    rx, ry = width / 2 - radius, height / 2 - radius
    points = []
    for quadrant, (a, b) in enumerate(((rx, ry), (-rx, ry), (-rx, -ry), (rx, -ry))):
        for i in range(steps + 1):
            theta = (quadrant + i / steps) * math.pi / 2
            points.append((x + a + radius * math.cos(theta), y + b + radius * math.sin(theta)))
    return points


def disc(x, y, rx, ry=None, steps=64):
    ry = rx if ry is None else ry
    return [(x + rx * math.cos(2 * math.pi * i / steps),
             y + ry * math.sin(2 * math.pi * i / steps)) for i in range(steps)]


def round_corners(points, amount=.56):
    # Quadratic arcs preserve the small guide-rail steps in the top silhouette.
    out = []
    for i, (x, y) in enumerate(points):
        prev, nxt = points[i - 1], points[(i + 1) % len(points)]
        dist = min(amount, math.dist((x,y),prev)*.42, math.dist((x,y),nxt)*.42)
        a = tuple(c + (p-c) * dist / math.dist((x,y),prev) for c,p in zip((x,y),prev))
        b = tuple(c + (n-c) * dist / math.dist((x,y),nxt) for c,n in zip((x,y),nxt))
        for j in range(6):
            t = j / 5
            out.append(tuple((1-t)**2*v + 2*(1-t)*t*c + t*t*w for v,c,w in zip(a,(x,y),b)))
    return out


# The Color-only casing has rounded upper corners and both shoulders remain
# intact. The bottom corners are almost square around the connector rails.
OUTLINE = round_corners([(-27.8,-32.5), (27.8,-32.5), (28.5,-31.8),
    (28.5,29.4), (28.32,30.76), (27.66,31.8), (26.32,32.5),
    (-26.32,32.5), (-27.66,31.8), (-28.32,30.76), (-28.5,29.4), (-28.5,-31.8)])


def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if mat:
        data.materials.append(mat)
    return obj


def prisms(name, profiles, z0, z1, mat=None):
    verts, faces = [], []
    for outline in profiles:
        offset, n = len(verts), len(outline)
        verts += [(x,y,z) for z in (z0,z1) for x,y in outline]
        lower = list(range(offset,offset+n)); upper = list(range(offset+n,offset+2*n))
        faces += [lower[::-1],upper]
        faces.extend((lower[i],lower[(i+1)%n],upper[(i+1)%n],upper[i]) for i in range(n))
    return mesh(name,verts,faces,mat)


def ring(name, profiles, mat, close=True):
    """Bridge consecutive rings. Profiles are ordered outwards to inwards on +Z."""
    n = len(profiles[0]); verts = [p for row in profiles for p in row]
    faces = []
    for j in range(len(profiles) if close else len(profiles)-1):
        a,b = j*n, ((j+1)%len(profiles))*n
        faces.extend((a+i,a+(i+1)%n,b+(i+1)%n,b+i) for i in range(n))
    return mesh(name,verts,faces,mat)


def at_z(poly,z):
    return [(x,y,z) for x,y in poly]


def bevel(obj, width, segments=3):
    if width <= 0:
        return obj
    edge = obj.modifiers.new('Molded edge radius','BEVEL')
    edge.width = width
    edge.segments = segments
    edge.limit_method = 'ANGLE'
    edge.harden_normals = True
    normal = obj.modifiers.new('Weighted planar normals','WEIGHTED_NORMAL')
    normal.keep_sharp = True
    return obj


def freeze(obj):
    if obj.modifiers:
        graph = bpy.context.evaluated_depsgraph_get()
        baked = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph,
                                                preserve_all_data_layers=True)
        old = obj.data
        obj.modifiers.clear()
        obj.data = baked
        if old.users == 0:
            bpy.data.meshes.remove(old)
    return obj


def cut(obj, cutters):
    for tool in cutters:
        mod = obj.modifiers.new('Mold cavity','BOOLEAN')
        mod.operation = 'DIFFERENCE'; mod.solver = 'EXACT'; mod.object = tool
    freeze(obj)
    for tool in cutters:
        data = tool.data
        bpy.data.objects.remove(tool, do_unlink=True)
        if not data.users:
            bpy.data.meshes.remove(data)


def one(name, shape, z0, z1, mat=None):
    return prisms(name,[shape],z0,z1,mat)


def oval_profile(cx,cy,rx,ry,power=2.55,steps=96):
    points=[]
    for i in range(steps):
        a=2*math.pi*i/steps; u,v=math.cos(a),math.sin(a)
        points.append((cx+rx*math.copysign(abs(u)**(2/power),u),cy+ry*math.copysign(abs(v)**(2/power),v)))
    return points


def imprint(name, phrase, x,y,z, height, mat):
    curve=bpy.data.curves.new(name,'FONT'); curve.body=phrase; curve.align_x='CENTER'; curve.align_y='CENTER'
    curve.size=height; curve.space_character=1.18; curve.extrude=.075
    curve.bevel_depth=.025; curve.bevel_resolution=2; curve.resolution_u=6
    obj=bpy.data.objects.new(name,curve); bpy.context.collection.objects.link(obj)
    obj.location=(x,y,z); curve.materials.append(mat)
    graph=bpy.context.evaluated_depsgraph_get()
    baked=bpy.data.meshes.new_from_object(obj.evaluated_get(graph),depsgraph=graph)
    loc=obj.location.copy(); bpy.data.objects.remove(obj,do_unlink=True); bpy.data.curves.remove(curve)
    result=bpy.data.objects.new(name,baked);bpy.context.collection.objects.link(result); result.location=loc
    return result


def printed_label(name, label_path):
    mat = material(name+' | printed satin label','#faf6ec',.55,coat=.06,coat_roughness=.34)
    tree = mat.node_tree
    tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value = .20
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(Path(label_path).resolve()),check_existing=True)
    tex.image.colorspace_settings.name='sRGB'; tex.extension='EXTEND'
    uv = tree.nodes.new('ShaderNodeUVMap'); uv.uv_map='Label UV'
    tree.links.new(uv.outputs['UV'],tex.inputs['Vector'])
    tree.links.new(tex.outputs['Color'],tree.nodes.get('Principled BSDF').inputs['Base Color'])
    shape=rounded_rect(0,LABEL_Y,LABEL_WIDTH,LABEL_HEIGHT,2,14)
    obj=mesh(name+' | printed label',at_z(shape,LABEL_Z),[list(range(len(shape)))],mat)
    data=obj.data; uvs=data.uv_layers.new(name='Label UV')
    for loop in data.loops:
        x,y,z=data.vertices[loop.vertex_index].co
        uvs.data[loop.index].uv=(.5+x/LABEL_WIDTH,.5+(y-LABEL_Y)/LABEL_HEIGHT)
    return obj


def build_cartridge(slug,spec,label_path):
    """Build one centered cartridge from finishes.json and its trimmed label PNG."""
    name=spec['title']
    body=material(name+' | '+spec['finish'],spec['shell'],spec['roughness'],spec['metallic'],
                  spec['coat'],spec['coat_roughness'],spec['transmission'])
    edge=material(name+' | molding shadow',spec['edge'],min(.55,spec['roughness']+.065),
                  spec['metallic'],spec['coat']*.6,spec['coat_roughness'],spec['transmission']*.46)
    polished = None
    if slug == 'cypher-grid-zero' and not spec['clear_shell']:
        microtexture(body, 8.5, .32, .000030)
    elif slug == 'prism-sudoku':
        microtexture(body, 10.2, .16, .000013)
        polished = material(name+' | polished rim',spec['shell'],.09,.0,.45,.10,spec['transmission'])
    elif slug == 'excitebird' and not spec['clear_shell']:
        pearl = body.node_tree.nodes.get('Principled BSDF')
        pearl.inputs['Thin Film Thickness'].default_value = 255.0
        pearl.inputs['Thin Film IOR'].default_value = 1.30
    stamp=material(name+' | secondary ink',spec['accent'],.34,coat=.08)
    steel=material(name+' | nickel screw','#8e8c85',.31,.83)
    # glTF material extras let the viewer switch finishes without fetching a second model.
    opaque = spec['solid']
    for shell_mat, color, roughness in ((body, opaque['shell'], opaque['roughness']),
                                        (edge, opaque['edge'], min(.55, opaque['roughness']+.065)),
                                        (polished, opaque['shell'], .09)):
        if shell_mat:
            shell_mat['opaqueColor'] = color
            shell_mat['opaqueRoughness'] = roughness
            shell_mat['opaqueMetallic'] = opaque['metallic']
            shell_mat['opaqueCoat'] = opaque['coat'] * (.6 if shell_mat == edge else 1)
            shell_mat['opaqueCoatRoughness'] = opaque['coat_roughness']
    output=[]
    def solid(title,shape,z0,z1,surface,edge_width=0):
        obj=one(name+' | '+title,shape,z0,z1,surface)
        output.append(bevel(obj,edge_width)); return obj
    def blank(shape,z0,z1):
        return one('Temporary die',shape,z0,z1)
    # One true hollow cavity per half leaves a 1.1–1.4 mm injection-molded wall.
    front=one(name+' | front shell',OUTLINE,.105,FRONT_Z,body)
    cavity=rounded_rect(0,.35,53.6,60.7,2.35,8)
    tail=rounded_rect(0,-31.2,48.4,10.0,.72,6)
    cut(front,[blank(cavity,-.5,2.51), blank(tail,-.5,1.86),
               blank(rounded_rect(0,-34.08,48.45,5.25,.85,6),-.5,4.3),
               blank(rounded_rect(0,LABEL_Y,43.66,37.65,2.66,12),3.12,4.6)])
    output.append(bevel(front,.22,4))
    rear=one(name+' | back shell',OUTLINE,BACK_Z,-.105,body)
    cut(rear,[blank(cavity,-2.72,.5),blank(tail,-1.96,.5),
              blank(disc(0,-19.85,2.85),-4.6,-3.11),
              blank(rounded_rect(0,9,40.4,25.0,2.6),-4.6,-3.64)])
    output.append(bevel(rear,.22,4))
    if polished:
        for half in (front,rear):
            half.data.materials.append(polished)
            half.modifiers['Molded edge radius'].material = 1

    # A low-relief foundry signature sits inside the recessed reverse tablet.
    # A half-turn about Y places each normal and printed glyph toward the back.
    for text, y, size in [('THE COLOR PAGES', 10.5, 2.9), (spec['series'].upper(), 6.8, 1.50)]:
        letter = imprint(name+' | reverse '+text.title(),text,0,y,-3.682,size,body)
        letter.rotation_euler.y = math.pi
        output.append(letter)

    # Tongue inside the visible shell seam, interrupted at the open connector.
    outer=[(x*.985,y*.986) for x,y in OUTLINE]; inner=[(x*.945,y*.947) for x,y in OUTLINE]
    seam=ring(name+' | joining tongue',[at_z(outer,-.17),at_z(outer,.17),at_z(inner,.17),at_z(inner,-.17)],edge)
    cut(seam,[blank(tail,-.5,.5)]);output.append(bevel(seam,.05,2))
    hardware = spec['hardware']
    if hardware:
        from mapper_boards import build_board
        pcb = build_board(hardware['mapper'], game=hardware)
    else:
        # With no declared hardware, only the exposed edge is identified.
        mask = material(name+' | connector substrate','#365344',.42)
        gold = material(name+' | contact plating','#DBAE54',.24,.78)
        tongue = one(name+' | edge connector',rounded_rect(0,-29.3,47.3,5.84,.27),-.52,.51,mask)
        fingers = [rounded_rect((i-15.5)*1.46,-29.92,1.04,4.29,.13,4) for i in range(32)]
        pcb = [tongue, prisms(name+' | contacts',fingers,.514,.55,gold)]

    # Stepped well with actual depth and a separate adhesive/stock edge.
    solid('label adhesive edge',rounded_rect(0,LABEL_Y,LABEL_WIDTH,LABEL_HEIGHT,2,14),3.117,3.324,edge,.055)
    output.append(printed_label(name,label_path))
    # A softly crowned lozenge replaces the manufacturer's oval. Its flat inner
    # landing carries the low molded imprint and the two special-edition tampos.
    cy=22.20
    crown_rows=[(22.0,6.78,3.594),(21.83,6.64,3.74),(21.40,6.21,3.92),
                (20.84,5.68,4.035),(20.15,5.04,4.09),(19.3,4.45,4.06)]
    crown=ring(name+' | raised oval crown', [at_z(oval_profile(0,cy,rx,ry),z) for rx,ry,z in crown_rows],polished or body,False)
    for poly in crown.data.polygons: poly.use_smooth=True
    output.append(crown)
    solid('oval landing',oval_profile(0,cy,19.31,4.46),3.76,4.065,body)
    output.append(imprint(name+' | molded imprint','THE COLOR PAGES',.0,cy+.02,4.081,2.66,body))

    special = spec.get('series')=='Special Features'
    if special:
        star=[]
        for i in range(16):
            a=2*math.pi*i/16+math.pi/2;r=1.45 if i%2==0 else .51
            star.append((-16.3+r*math.cos(a),cy+r*math.sin(a)))
        solid('eight-point feature star',star,4.066,4.146,edge,.025)
    else:
        around=disc(-16.3,cy,1.15,steps=48);inside=disc(-16.3,cy,.87,steps=48)
        output.append(ring(name+' | press registration ring',[at_z(around,4.065),at_z(around,4.145),at_z(inside,4.145),at_z(inside,4.065)],edge))
        cross=[rounded_rect(-16.3,cy,3.16,.15,.06,2), rounded_rect(-16.3,cy,.15,3.16,.06,2)]
        output.append(prisms(name+' | press registration cross',cross,4.066,4.147,edge))
    if slug=='lefty-taxi':
        checks=[rounded_rect(15.5+i*.78,cy+(j-.5)*.78,.78,.78,.035,2) for j in range(2) for i in range(4) if (i+j)%2==0]
        output.append(prisms(name+' | two-row checker tampo',checks,4.067,4.077,stamp))
    elif slug=='excitebird':
        # Long stripes follow the curved crown, so the ink never floats across its shoulder.
        stripe_rows=[]
        for x in (15.3,17.05):
            path=[]
            for side in (1,-1):
                for rx,ry,z in (crown_rows if side==1 else crown_rows[::-1]):
                    corners=[]
                    for xx in (x-.37,x+.37):
                        yy=cy+side*ry*(1-(abs(xx)/rx)**2.55)**(1/2.55)
                        corners.append((xx,yy,z+.036))
                    path.append(corners)
            vv=[p for row in path for p in row]
            ff=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(path)-1)]
            stripe_rows.append((vv,ff))
        for i,(vv,ff) in enumerate(stripe_rows):
            output.append(mesh(name+' | vermilion racing stripe '+str(i+1),vv,[tuple(reversed(f)) for f in ff],stamp))
    # A grip pad on either shoulder has four understated rounded horizontal flutes.
    ribs=[]
    for sign in (-1,1):
        for i in range(4):
            y=18.50+i*1.66
            cx=sign*24.72
            ribs.append(rounded_rect(cx,y,4.18-(i==3)*.6,.55,.255,6))
    output.append(bevel(prisms(name+' | thumb flutes',ribs,3.62,3.895,body),.1,3))
    # A low triangular insertion mark stays clear of the printed image.
    triangle=round_corners([(-2.24,-26.0),(0,-28.32),(2.24,-26.0)],.13)
    solid('insertion arrow',triangle,3.637,3.84,body,.064)
    # Hardware sits inside an actual rear counterbore. A recessed three-wing
    # tool socket is cut into the nickel head with a single contoured die.
    screw=one(name+' | recessed nickel fastener',disc(0,-19.85,1.89),-3.69,-3.16,steel)
    socket=[]
    for j in range(3):
        angle=2*math.pi*j/3
        for offset,r in [(-.46,.49),(-.2,1.03),(.19,.94),(.43,.40)]:
            socket.append((r*math.cos(angle+offset),-19.85+r*math.sin(angle+offset)))
    cut(screw,[blank(socket,-3.82,-3.43)]);output.append(bevel(screw,.11,3))
    # Two rear guide runners stop short of both the printed well and connector.
    rails=[rounded_rect(x,-1.0,1.24,48.0,.55,7) for x in (-24.9,24.9)]
    output.append(bevel(prisms(name+' | rear runners',rails,-4.09,-3.91,body),.07,2))
    for obj in output:
        obj['cpPart'] = 'case'
        freeze(obj)
    for obj in pcb:
        obj['cpPart'] = 'board'
    return [*output, *pcb]

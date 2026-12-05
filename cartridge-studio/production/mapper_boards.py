"""Illustrative Game Boy cartridge boards. Model units are mm, component face +Z.

build_board(mapper, game=None) returns unparented mesh objects, including a
single board and its 32 front contact fingers. For game configurations, pass
header_type (integer or hexadecimal string), rom_bytes and ram_bytes. The
photographed reference arrangements are adapted to one cartridge envelope;
routing and marking artwork is illustrative and is not fabrication data.
"""
import math
import random
import tempfile
from dataclasses import dataclass
from pathlib import Path

import bpy
from PIL import Image, ImageDraw, ImageFont

# Outlines, coordinates and parts are drawn directly in the model footprint.
# Front mask, rear mask and device legend are generated from the same layout.
PX = 22
X0, Y1 = -26, 31
SIZE = (52 * PX, 64 * PX)
Z = .47
KEYS = ('mbc1','mbc2','mbc3','mbc5','mbc6','mbc7','mmm01','m161',
        'huc1','huc3','mbc1m','ems','wisdom-tree','tama5','rom-only')

@dataclass
class Device:
    name: str
    x: float
    y: float
    w: float
    h: float
    legs: int
    form: str
    marking: str
    sub: str = ''
    ref: str = ''

def _header(value):
    return int(value,16) if isinstance(value,str) else value

def _capacity(n):
    if not n: return ''
    return f'{n // 1048576} MiB' if n%1048576 == 0 else f'{n//1024} KiB'

def _layout(key, game):
    chips, extras = [], []
    game = game or {}
    cart_type = _header(game.get('header_type'))
    has_ram = (game.get('ram_bytes',0)>0) if cart_type is not None else key in ('mbc1','mbc3','mbc6','mmm01','huc1','huc3','ems')
    battery = cart_type in (3,6,9,13,15,16,19,27,30,255,254) if cart_type is not None else key in ('mbc1','mbc2','mbc3','mbc6','mmm01','huc1','huc3','tama5','ems')
    rtc = cart_type in (15,16,254) if cart_type is not None else key in ('mbc3','huc3','tama5')
    rumble = cart_type in (28,29,30)
    def put(name,x,y,w,h,legs,form,mark,sub=''):
        chips.append(Device(name,x,y,w,h,legs,form,mark,sub,f'U{len(chips)+1}'))
    def rom(x,y,w=12,h=16,form='x',pins=32):
        put('program ROM',x,y,w,h,pins,form,'ROM',_capacity(game.get('rom_bytes')) or 'PROGRAM')
    def ram(x,y,w=10.8,h=15.5):
        if has_ram: put('save SRAM',x,y,w,h,28,'x','SRAM',_capacity(game.get('ram_bytes')) or 'SAVE RAM')
    def cell(x,y,r=7.3):
        if battery: extras.append(('cell',x,y,r))
    def crystal(x,y):
        if rtc: extras.append(('crystal',x,y,0))
    def supervisor(x,y):
        if battery: put('supply supervisor',x,y,3.8,2.75,6,'y','SUP')
    if key=='mbc1':
        rom(12,-11);put('mapper',-12,6,12.5,6.4,24,'y','MBC1');ram(-12,-11)
        cell(11,13);supervisor(-17,19)
    elif key=='mbc2':
        rom(12,-11);put('mapper with internal nibble RAM',-12,-2,12.8,8.1,28,'y','MBC2','512 × 4')
        cell(10,13);supervisor(-12,12)
    elif key=='mbc3':
        rom(13,-10);put('mapper and clock',-10,8.4,8,8,32,'q','MBC3','RTC' if rtc else '')
        ram(-12,-11);cell(13,13,8.1);crystal(-20.1,17);supervisor(-3.2,19)
    elif key=='mbc5':
        if not (has_ram or battery or rumble):
            rom(-12,1,13,20);put('mapper',10,7.3,8.5,8.5,32,'q','MBC5')
        else:
            rom(12,-10);put('mapper',-12,6.5,8.3,8.3,32,'q','MBC5')
            ram(-12,-11);cell(12,14,7.2);supervisor(-2.2,17.2)
            if rumble: extras.append(('motor',-15.4,19.8,4.4))
    elif key=='mbc6':
        rom(-15,-12,10.4,16);put('mapper',11,13.5,10.2,10,48,'q','MBC6')
        put('rewritable flash',4.1,-.1,17,7.6,40,'x','FLASH','1 MiB')
        put('save SRAM',10.6,-13.1,15.1,7.4,28,'y','SRAM','32 KiB')
        cell(-12.4,13.7,6.3);supervisor(-19,.7)
    elif key=='mbc7':
        rom(-11,-7.3,11,17.2);put('mapper',12,-9.0,9.2,9.2,48,'q','MBC7')
        put('accelerometer',-10.5,16.3,8.7,6.1,14,'y','ADXL202','X / Y')
        put('serial EEPROM',10.4,4.9,4.7,4.3,8,'y','93LC56')
    elif key=='mmm01':
        rom(13.2,-10.5);put('multicart mapper',-12.4,7.8,8.5,8.5,32,'q','MMM01')
        ram(-12,-11.0);cell(12.1,14,8);supervisor(-17.1,19.3)
    elif key=='m161':
        rom(14,11,11.2,16);put('binary counter used as latch',-11.1,-13,6.6,9.1,16,'x','74HC161A','LATCH')
    elif key=='huc1':
        rom(-13.1,-10.3);put('IR mapper',1.5,16.4,8.2,8.2,32,'q','HuC-1')
        ram(14.3,-11.9,9.7,14.1);cell(13.4,5.2,6.7);supervisor(-17,5)
        extras.extend([('ir-rx',-16.5,24.5,0),('ir-tx',17.0,24.5,0)])
    elif key=='huc3':
        rom(-6.7,-13.1,9.6,12.3);put('RTC and IR mapper',-6.6,14.0,7.7,7.7,32,'q','HuC-3')
        ram(12.9,-15.2,12,6.6);cell(14,9.9,6.8);crystal(-19,9)
        put('hex inverter',-9.0,1.8,5.4,3.2,14,'y','LVX04')
        supervisor(13,-4.1);extras.extend([('ir-rx',-17,24.5,0),('ir-tx',16,24.5,0),('piezo',-12.8,7.5,8.0)])
    elif key=='mbc1m':
        rom(10.8,-8.4,14,18);put('MBC1 multicart wiring',-12,8,10,7.5,24,'y','MBC1')
    elif key=='ems':
        put('program flash',-12.1,-7.8,13,16.2,48,'x','FLASH','64 Mbit')
        put('bank logic',11.4,3.1,8.8,8.8,44,'q','BANK','LOGIC')
        put('save SRAM',-12.4,14.8,10,10.8,28,'x','SRAM','SAVE RAM')
        cell(14.3,-12.7,5.8);extras.append(('usb',12.9,24.1,0))
    elif key=='wisdom-tree':
        rom(11,-6.5,13.8,18.4);put('octal latch',-12,4.2,7.5,12,20,'x','74LS377','OCTAL LATCH')
    elif key=='tama5':
        rom(-11.5,-12.4,10.7,14.1);put('mapper',13.1,-12.4,10.0,13.1,28,'x','TAMA5')
        put('microcontroller',13.3,6.4,8.6,12.1,28,'x','TAMA6','MCU')
        put('real-time clock',-12.8,4.8,8.1,8.7,16,'x','TC8521','RTC')
        supervisor(1.2,5);crystal(-.8,14.3);extras.append(('cell-back',0,16.7,8.3))
    elif key=='rom-only':
        rom(9,8.0,12.3,12.3,'q',32)
    return chips,extras

def _xy(x,y): return (round((x-X0)*PX),round((Y1-y)*PX))

def _path(draw, points, color, width=.17):
    draw.line([_xy(x,y) for x,y in points], fill=color, width=max(1,round(width*PX)),joint='curve')

def _disc(draw,x,y,r,color):
    draw.ellipse([_xy(x-r,y+r),_xy(x+r,y-r)],fill=color)

def _text(draw,xy,word,height,color,limit=100):
    if not word: return
    # Capital height in PIL is about 75% of the em. The lettering on every
    # package is our functional ID, not a facsimile of a vendor date code.
    size=int(height*PX*1.33)
    while size>6:
        font=ImageFont.load_default(size=size)
        if draw.textlength(word,font=font)<=limit*PX: break
        size-=1
    draw.text(_xy(*xy),word,font=font,fill=color,anchor='mm',stroke_width=0)

def _textures(key,chips,extras):
    rng=random.Random(0x8897 + sum(map(ord,key)))
    light = key=='mbc7'
    front_color='#D5DEDA' if light else '#17694F'
    trace='#A6B8AE' if light else '#438567'
    shade='#CAD5CE' if light else '#205F4D'
    ink='#374B49' if light else '#F4EBC6'
    via='#A88757' if light else '#B6A56B'
    front=Image.new('RGB',SIZE,front_color)
    rear=Image.new('RGB',SIZE,'#CCD6D0' if light else '#226550')
    marks=Image.new('RGB',SIZE,'#272A2B')
    fd,rd,md=map(ImageDraw.Draw,(front,rear,marks))
    # Fan out around the screw aperture. The geometry is drawn at an
    # illustrative trace pitch; printed routing does not encode a netlist.
    for face_index,draw in enumerate((fd,rd)):
        trace_color=trace if face_index==0 else ('#A7BAB0' if light else '#549177')
        for i in range(32):
            x=(i-15.5)*1.46
            sign=1 if x>=0 else -1
            mid_y=-23.2+(i%8)*.50
            lane=sign*(3.85+(abs(i-15.5)%8)*.60)
            if abs(x)>9:lane=x-sign*(1.2+(i%4)*.28)
            end_y= -5.2+(i%8)*3.7 if face_index else -7.8+(i%6)*1.55
            end_x=lane+sign*(1.8+((i+face_index)%4)*.70)
            pts=[(x,-28),(x,mid_y),(lane,mid_y+abs(lane-x)),(lane,end_y),
                 (end_x,end_y+abs(end_x-lane))]
            _path(draw,pts,shade,.32)
            _path(draw,pts,trace_color,.13)
            _disc(draw,*pts[-1],.30,via);_disc(draw,*pts[-1],.13,'#24463B')
        # Additional side runs and daisy-chained vias above the ROM;
        # an asymmetric short M161 board has much less routing area.
        for side in (-1,1):
            for k in range(8):
                x=side*(23.0-k*.45)
                top=19.1-(k//2)*1.43
                pts=[(x,-12.5+k*.8),(x,top-4.2),(x-side*4.2,top),
                     (side*(4.2+k*.50),top)]
                _path(draw,pts,trace_color,.14)
                _disc(draw,*pts[-1],.35,via);_disc(draw,*pts[-1],.15,'#203F35')
        for k in range(20):
            x=rng.choice([-1,1])*rng.uniform(3.5,22.5);y=rng.uniform(-19,21)
            _disc(draw,x,y,.27,via);_disc(draw,x,y,.12,'#1C4238')
    # Pads and registration marks. The gold finger tops sit on these necks.
    for idx,dev in enumerate(chips):
        x,y,w,h=dev.x,dev.y,dev.w,dev.h
        for sx,sy in [(-1,1),(1,-1)]:
            xx=x+sx*(w/2+1.1); yy=y+sy*(h/2+1)
            _path(fd,[(xx-sx*1.15,yy),(xx,yy),(xx,yy-sy*.9)],ink,.12)
        _text(fd,(x,y-h/2-1.5),dev.ref,.78,ink)
        _text(md,(x,y+(.84 if dev.sub else 0)),dev.marking,min(2.4,h*.25), '#E1E1D0', w-.8)
        if dev.sub: _text(md,(x,y-1.64),dev.sub,min(.85,h*.12),'#BFC9C2',w-.7)
        _disc(md,x-w*.38,y+h*.36,min(.32,w*.045),'#9DADA4')
    edge_title={'mbc7':'SENSOR  /  X Y','huc1':'OPTICAL I/O','huc3':'OPTICAL I/O',
                'mbc1m':'MULTI  /  A18 NC','ems':'USB  /  FLASH','m161':'MULTI',
                'wisdom-tree':'LATCH'}.get(key,'')
    if edge_title:
        _text(fd,(-9,25.7),edge_title,.9,ink,20)
    for n in range(0,32,4):
        _text(fd,((n-15.5)*1.46+.5,-25.72),str(n+1),.63,ink)
    for x,y in [(-22.6,21),(21.7,20.9),(-22.6,-23.0),(22.2,-23.0)]:
        _disc(fd,x,y,.66,'#CEB779');_disc(fd,x,y,.32,'#254E3F')
    return front,rear,marks

def _surface(name, shade, roughness, metal=0, image=None):
    from cartridge_model import material
    mat=material(name,shade,roughness,metal)
    if image is not None:
        with tempfile.TemporaryDirectory() as temp:
            png=Path(temp)/'surface.png'
            image.save(png,'PNG')
            tex=bpy.data.images.load(str(png),check_existing=False)
            tex.pack()
        tex.name=name+' art'
        tex.filepath_raw='//'+name.replace('/','_')+'.png'
        tex.colorspace_settings.name='sRGB'
        nd=mat.node_tree.nodes.new('ShaderNodeTexImage');nd.image=tex;nd.extension='EXTEND'
        mat.node_tree.links.new(nd.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    return mat

class Batch:
    """Combine the repeated molded and plated details by material."""
    def __init__(self):
        self.v=[];self.f=[]
    def shape(self,xy,z0,z1):
        first=len(self.v);n=len(xy)
        self.v += [(x,y,z) for z in (z0,z1) for x,y in xy]
        self.f += [tuple(range(first+n-1,first-1,-1)),tuple(range(first+n,first+2*n))]
        self.f += [(first+j,first+(j+1)%n,first+n+(j+1)%n,first+n+j) for j in range(n)]
    def box(self,x,y,w,h,lo,hi):
        self.shape([(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)],lo,hi)
    def disk(self,x,y,r,z0,z1,n=48):
        self.shape([(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n)) for i in range(n)],z0,z1)
    def shell(self,x,y,w,h,z_low=.57,z_high=1.72):
        # The small step after the lead frame catches a highlight on dark epoxy.
        start=len(self.v);layers=[(w-.35,h-.35,z_low),(w,h,z_low+.23),
                                   (w,h,z_high-.17),(w-.32,h-.32,z_high)]
        for ww,hh,z in layers:
            self.v += [(x+dx*ww/2,y+dy*hh/2,z) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.f += [(start+3,start+2,start+1,start)]
        self.f += [(start+4*i+j,start+4*i+(j+1)%4,start+4*i+4+(j+1)%4,start+4*i+4+j)
                   for i in range(3) for j in range(4)]
        self.f += [(start+12,start+13,start+14,start+15)]
    def lead(self,x,y,direction,transverse,width):
        # Stamped gull-wing leg with two actual bends above its solder land.
        prof=[(-.12,1.01),(.19,1.01),(.42,.59),(.86,.59),(.86,.70),
              (.49,.70),(.28,1.13),(-.12,1.13)]
        first=len(self.v);n=len(prof)
        for across in (-width/2,width/2):
            self.v.extend([(x+direction[0]*d+transverse[0]*across,
                            y+direction[1]*d+transverse[1]*across,z) for d,z in prof])
        # Standard cross profile is CCW in d-z plane. Reverse side winding
        # automatically for leads whose right-hand basis is reflected.
        faces=[tuple(range(n))[::-1],tuple(range(n,n*2))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        orientation=direction[0]*transverse[1]-direction[1]*transverse[0]
        self.f.extend([tuple(first+i for i in (f[::-1] if orientation>0 else f)) for f in faces])
    def finish(self,name,mat):
        from cartridge_model import mesh
        return mesh(name,self.v,self.f,mat)

def _uv(obj):
    uvs=obj.data.uv_layers.new(name='Board artwork')
    for loop in obj.data.loops:
        x,y,_=obj.data.vertices[loop.vertex_index].co
        uvs.data[loop.index].uv=((x-X0)/52,(y+33)/64)

def _cell_legend(name,x,y,r,rear,mat):
    curve=bpy.data.curves.new(name,'FONT')
    curve.body='3V\nLITHIUM';curve.align_x='CENTER';curve.align_y='CENTER'
    curve.size=min(1.62,r*.23);curve.space_line=.93;curve.resolution_u=3
    temp=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(temp)
    scene=bpy.context.evaluated_depsgraph_get()
    data=bpy.data.meshes.new_from_object(temp.evaluated_get(scene),depsgraph=scene)
    bpy.data.objects.remove(temp,do_unlink=True);bpy.data.curves.remove(curve)
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj)
    obj.location=(x-.40,y-r*.36,-2.224 if rear else 2.224)
    if rear: obj.rotation_euler.y=math.pi
    data.materials.append(mat);return obj

def _board(key,face,back,edge):
    from cartridge_model import cut, round_corners
    top=27.8 if key in ('huc1','huc3','tama5','ems') else 26.9
    if key=='m161':
        profile=[(-23.5,-32.1),(23.5,-32.1),(24.75,-29.7),(24.75,24.4),
                 (4.8,24.4),(3.8,23.6),(3.8,17.8),(8.5,17.8),(8.5,8),
                 (-23.5,8),(-24.75,6.7),(-24.75,-26)]
    else:
        profile=[(-23.6,-32.1),(23.6,-32.1),(23.6,-26.9),(24.75,-25.6),
                 (24.75,top-1.55),(23.4,top),(17.85,top),(17.3,top-.7),
                 (-16.8,top-.7),(-17.45,top),(-23.6,top),(-24.75,top-1.4),(-24.75,-25.6),(-23.6,-26.9)]
    if key=='tama5': # A narrower top extension carries the original pack's auxiliary connections.
        profile=[(-23.6,-32.1),(23.6,-32.1),(24.65,-27),(24.65,12.8),
                 (19.4,12.8),(19.4,top),(-15.2,top),(-15.2,16),(-22.7,16),(-24.65,13),(-24.65,-27)]
    base=Batch();base.shape(round_corners(profile,.24),-Z,Z)
    board=base.finish(key+' | fiberglass laminate',edge)
    die=Batch();die.disk(0,-19.85,2.83,-1.3,1.3,64)
    for x,y in ([(12,21.4),(-21,4.9)] if key=='m161' else [(-21.5,top-2.4),(21.3,-24)]):
        die.disk(x,y,.65,-1.3,1.3,28)
    cut(board,[die.finish('Temporary board drills',None)])
    board.data.materials.append(face);board.data.materials.append(back)
    for poly in board.data.polygons:
        if poly.normal.z>.98: poly.material_index=1
        if poly.normal.z<-.98: poly.material_index=2
    _uv(board)
    return board

def build_board(mapper, *, game=None):
    """Build and return a representative populated board and its contact edge."""
    key=mapper.lower().replace('_','-')
    if key not in KEYS: raise ValueError('Unknown cartridge mapper '+str(mapper))
    from cartridge_model import rounded_rect
    chips,extras=_layout(key,game)
    front,back,marks=_textures(key,chips,extras)
    prefix=key+' | '
    mask=_surface(prefix+'front mask','#31694F',.38,.05,front)
    back_mask=_surface(prefix+'rear mask','#37674D',.40,.06,back)
    legend=_surface(prefix+'package legends','#282928',.51,0,marks)
    substrate=_surface(prefix+'cut fiberglass','#9C9B64',.68)
    metal=_surface(prefix+'tinned metal','#C2C7C4',.26,.73)
    gold=_surface(prefix+'gold plating','#DCB462',.24,.72)
    epoxy=_surface(prefix+'black package molding','#242B2B',.47)
    ceramic=_surface(prefix+'ceramic components','#BFA47B',.48)
    amber=_surface(prefix+'battery insulation','#C99622',.4)
    optical=_surface(prefix+'IR optical filter','#211C32',.25,.08)
    board=_board(key,mask,back_mask,substrate);out=[board]
    leads,lands,pads,caps,black,foil,ins,ir,glass,copper=[Batch() for _ in range(10)]
    # One single-sided 32-finger contact field. On the reverse, the solder mask
    # covers the copper fanout as on the photographed PCBs.
    for i in range(32):
        x=(i-15.5)*1.46
        pads.shape(rounded_rect(x,-29.58,1.18,4.68,.11,3),.475,.52)
    for dev in chips:
        x,y,w,h=dev.x,dev.y,dev.w,dev.h
        body=Batch();body.shell(x,y,w,h)
        obj=body.finish(prefix+dev.ref+' '+dev.name,epoxy)
        obj.data.materials.append(legend);obj.data.polygons[-1].material_index=1
        _uv(obj);out.append(obj)
        for axis in ('x','y') if dev.form=='q' else (dev.form,):
            num=dev.legs//(4 if dev.form=='q' else 2)
            across=(h if axis=='x' else w)-1.22
            pitch=across/num
            pin_w=min(.42,pitch*.54)
            for sign in (-1,1):
                for i in range(num):
                    d=(i+.5-num/2)*pitch
                    ox,oy=(x+sign*w/2,y+d) if axis=='x' else (x+d,y+sign*h/2)
                    direction=(sign,0) if axis=='x' else (0,sign)
                    transverse=(0,1) if axis=='x' else (1,0)
                    leads.lead(ox,oy,direction,transverse,pin_w)
                    px,py=ox+direction[0]*.61,oy+direction[1]*.61
                    ww,hh=(1.11,pin_w+.15) if axis=='x' else (pin_w+.15,1.11)
                    lands.box(px,py,ww,hh,.475,.55)
    # Mount the optional parts on the reference face. The piezo is on the rear
    # of the assembly, electrically separate from Hudson's clock/alarm IC.
    for part,x,y,r in extras:
        if part in ('cell','cell-back'):
            z0,z1=(.53,2.18) if part=='cell' else (-2.18,-.53)
            ins.disk(x,y,r+.26,z0,z1)
            foil.disk(x,y,r-.34,z0-.035,z1+.035)
            zz=2.235 if part=='cell' else -2.325
            # Rectangular welded terminal and the small embossed polarity mark.
            foil.shape(rounded_rect(x+r*.55,y,r+2.45,1.6,.30,5),zz,zz+.075)
            out.append(_cell_legend(prefix+'cell engraving',x,y,r,part=='cell-back',
                                    _surface(prefix+'etched nickel','#74756C',.49,.48)))
            if part=='cell':
                black.box(x-r*.4,y+r*.43,1.36,.15,2.22,2.23)
                black.box(x-r*.4,y+r*.43,.15,1.36,2.22,2.23)
        elif part=='crystal':
            foil.shape(rounded_rect(x,y,2.45,7.8,1.18,9),.63,1.81)
            for dx in (-.58,.58):leads.box(x+dx,y-4.15,.25,1.25,.50,.65)
        elif part in ('ir-rx','ir-tx'):
            # Two top-facing optical windows; the lens extends toward the top edge.
            ir.shape(rounded_rect(x,y,2.55,4.4,.92,8),.56,2.26)
            for dx in (-.66,.66):leads.box(x+dx,y-2.39,.30,1.39,.51,.65)
            if part=='ir-tx': glass.shape(rounded_rect(x,y+.8,1.82,1.60,.45,5),2.255,2.31)
        elif part=='piezo':
            copper.disk(x,y,r,-1.38,-.57)
            caps.disk(x,y,r*.71,-1.45,-1.39)
            leads.box(x+r*.68,y,2.0,1.15,-1.44,-1.38)
        elif part=='motor':
            foil.disk(x,y,r,.54,2.27)
            foil.disk(x,y,r*.84,2.27,2.30)
            black.box(x,y+.6,3.2,.24,2.302,2.314)
            black.box(x,y-.1,2.0,.20,2.302,2.313)
            for j in (-1,1):
                black.shape([(x+r-.6,y+j*.7),(x+r+1.8,y+j*.7),
                             (x+r+2.8,y-1.2+j*.7),(x+r+2.8,y-1+j*.7),
                             (x+r+1.8,y+j*.7+.23),(x+r-.6,y+j*.7+.23)],.53,.75)
        elif part=='usb':
            # Compact mini-B socket at the top edge, opening toward +Y.
            foil.box(x,y-1.6,8.2,3.0,.54,2.34)
            foil.box(x-3.81,y+1.22,.58,2.7,.54,2.34)
            foil.box(x+3.81,y+1.22,.58,2.7,.54,2.34)
            foil.box(x,y+1.20,8.2,2.74,2.15,2.34)
            black.box(x,y+1.0,6.8,2.5,.8,1.26)
            for i in range(5):pads.box(x+(i-2)*.63,y+1.4,.35,1.75,1.25,1.33)
    # Keep passives in the open areas between the verified major packages.
    for j,(x,y) in enumerate([(-21.6,17.2),(-19.5,17.2),(-20,10),(-18.3,.1),
                                 (2.1,14),(2.0,11),(1.4,7.2),(-2.0,-2.2),
                                 (21,-5.5),(20.9,-19.9),(-20,-19.6),(-6.7,23.1)]):
        if key=='m161' and x<7 and y>6: continue
        if key=='tama5' and x<-14 and y>13: continue
        if any(abs(x-d.x)<d.w/2+1.7 and abs(y-d.y)<d.h/2+1.1 for d in chips):continue
        if any(abs(x-a)<(rad+1.5 if rad else 2) and abs(y-b)<(rad+1 if rad else 4.6) for _,a,b,rad in extras):continue
        lands.box(x,y,1.88,.89,.48,.56)
        (caps if j%3 else black).box(x,y,1.16,.77,.55,.92)
        for dx in (-.74,.74):leads.box(x+dx,y,.34,.79,.54,.90)
    for group,name,mat in [(leads,'formed pin leads',metal),(lands,'solder lands',metal),
                          (pads,'gold fingers and contacts',gold),(caps,'ceramic elements',ceramic),
                          (black,'discrete bodies and marks',epoxy),(foil,'battery and metal fittings',metal),
                          (ins,'cell insulation',amber),(ir,'infrared optics',optical),
                          (glass,'emitter lens',_surface(prefix+'emitter lens','#322847',.18,.17)),
                          (copper,'piezo brass',gold)]:
        if group.f: out.append(group.finish(prefix+name,mat))
    for item in out: item['mapper']=key
    return out

import sys, math, random
import bpy
from mathutils import Vector
B='/home/al/Projects/Specialists/blender_maker'; OUT=sys.argv[sys.argv.index('--')+1]
sys.path[:0]=[B+'/inside',B]; sys.dont_write_bytecode=True
import kit, builders
for k,v in kit.EVERYTHING.items(): setattr(builders,k,v)
globals().update(kit.EVERYTHING)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene
def put(fn,x,y,turn=0,*a,z=0,**k):
    before=set(sc.objects); fn(*a,**k)
    e=bpy.data.objects.new('g',None); sc.collection.objects.link(e)
    for o in set(sc.objects)-before-{e}:
        if o.parent is None: o.parent=e
    e.location=(x,y,z); e.rotation_euler=(0,0,math.radians(turn)); return e
def lamp(at,power,color,size=.12):
    l=bpy.data.lights.new('l','POINT'); l.energy=power; l.color=color; l.shadow_soft_size=size
    o=bpy.data.objects.new('l',l); o.location=at; sc.collection.objects.link(o)
random.seed(8); R=random.uniform
W='#6b4528'; D='#3f2817'; PL='#cdb68c'
# shell
x=-5.2
while x<5.2:
    y=-6-R(0,2)
    while y<5.2:
        l=R(1.8,3); box((.335,l-.015,.08),(x+.17,y+l/2,-.04),color=shade('#7a5030',R(-.2,.14)),bevel=.008,rough=.55); y+=l
    x+=.345
box((10.8,.2,3.6),(0,5.1,1.8),color=PL,bevel=0); box((.2,12,3.6),(-5.3,0,1.8),color=PL,bevel=0); box((.2,12,3.6),(5.3,0,1.8),color=PL,bevel=0); box((10.8,.2,3.6),(0,-6,1.8),color=PL,bevel=0)
box((10.8,12,.1),(0,0,3.62),color='#8a6a48',bevel=0)
for y in (-4,-2,0,2,4): box((10.6,.26,.28),(0,y,3.42),color=shade(D,R(0,.25)),bevel=.03)
for x in (-5.15,-3.6,.45,5.15): box((.24,.16,3.5),(x,4.95,1.75),color=D,bevel=.02)
for s in(-1,1):
    for y in(-2.6,0,2.6): box((.16,.24,3.5),(s*5.15,y,1.75),color=D,bevel=.02)
    for i in range(34): box((.06,.325,1.05),(s*5.18,-5.8+i*.33,.52),color=shade(W,R(-.12,.1)),bevel=.01)
for i in range(31): box((.325,.06,1.05),(-5+i*.33,4.98,.52),color=shade(W,R(-.12,.1)),bevel=.01)
# fireplace, back wall
fx=-1.6
for r in range(9):
    for i in range(7):
        px=fx-1.2+i*.4+(r%2)*.0; pz=.14+r*.27
        if abs(px-fx)<.75 and pz<1.25: continue
        box((.385,.6,.255),(px+R(-.01,.01),4.72+R(-.03,.02),pz),color=shade('#8a857c',R(-.2,.14)),bevel=.035)
box((1.6,.1,1.4),(fx,4.97,.7),color='#1c1512',bevel=0); box((2.8,.85,.16),(fx,4.6,2.55),color=W,bevel=.03); box((2.1,1,.95),(fx,4.85,3.1),color='#8d877d',bevel=.03)
for i,(a,b) in enumerate(((-.35,.35),(-.3,.4),(-.4,.2))): beam((fx+a,4.55+i*.1,.12+i*.09),(fx+b,4.68-i*.08,.14+i*.1),.15,color='#3a2416')
for i in range(13):
    h=R(.3,.75); cone(R(.06,.13),h,(fx+R(-.38,.38),4.62+R(-.1,.1),.25+h/2),(R(-10,10),R(-10,10),0),random.choice(('#ff8a1e','#ffb52e','#ff6a12')),8,glow=R(.7,1.3))
lamp((fx,4.2,.65),150,(1,.5,.17),.25)
for x,c in((-.9,'#c9a24a'),(-.5,'#8a3a2a'),(.75,'#c9a24a')): cylinder(.09,.26,(fx+x,4.45,2.76),color=c,metal=.5,rough=.4,top_radius=.06)
cylinder(.42,.07,(fx,4.22,3.0),(80,0,0),'#8a2e26'); cylinder(.12,.12,(fx,4.17,3.0),(80,0,0),'#d0b050',metal=.8,rough=.3)
for s in (-1,1): box((.05,.02,1.15),(fx,4.26,3.0),(0,45*s,0),'#c8ccd2',metal=.8,rough=.3)
# bar
for i in range(11): box((.33,.1,1.02),(1.15+i*.36,2.6,.51),color=shade(W,R(-.15,.12)),bevel=.015)
box((4.3,.75,.1),(3.1,2.75,1.07),color='#8a5a32',bevel=.03,rough=.35); box((4.1,.06,.08),(3.1,2.53,.12),color=D)
for z in (1.35,1.95,2.55):
    box((3.9,.32,.06),(3.0,4.78,z),color=W,bevel=.01)
    x=1.25
    while x<4.8:
        k=random.random(); c=random.choice(('#3f6b4a','#7a3a22','#b98a35','#4a5f7a','#6a2a3a'))
        if k<.62: cylinder(.065,.24,(x,4.75,z+.15),color=c,rough=.15); cylinder(.025,.12,(x,4.75,z+.32),color=c,rough=.15)
        elif k<.85: cylinder(.08,.17,(x,4.75,z+.12),color='#9a8a70',rough=.4)
        else: ball(.2,(x,4.75,z+.12),color='#a8663a',rough=.4)
        x+=R(.17,.27)
def keg():
    put(builders.barrel,0,0,0,.75,builders.WOODS['oak'],'closed',5)
for i,x in enumerate((1.5,2.3)):
    e=put(builders.barrel,x,4.95,0,.72,builders.WOODS['oak'],'closed',5+i,z=.52); e.rotation_euler=(math.radians(90),0,0); cylinder(.03,.14,(x,4.12,.36),(90,0,0),'#c9a24a',metal=.8,rough=.3)
def mug(x,y,z):
    cylinder(.07,.17,(x,y,z+.085),color='#9a6a3a'); cylinder(.073,.02,(x,y,z+.05),color='#50545a',metal=.7); cylinder(.062,.03,(x,y,z+.175),color='#fff4d8'); ring(.05,.018,(x+.085,y,z+.085),(90,0,0),'#7a5030')
def candle(x,y,z,p=9):
    cylinder(.09,.02,(x,y,z+.01),color='#8a7a50',metal=.6); cylinder(.03,.13,(x,y,z+.08),color='#f2e8cc',glow=.35); cone(.016,.06,(x,y,z+.18),color='#ffd060',glow=2.2,sides=8); lamp((x,y,z+.26),p,(1,.66,.32),.04)
for x in(1.7,2.1,3.9): mug(x,2.7,1.12)
candle(4.6,2.75,1.12); candle(1.35,2.8,1.12,6)
# people
def head(z,skin,hair,beard=None,hat=None,cap='#444444',ears=False):
    ball((.31,.31,.36),(0,0,z),color=skin); ball((.35,.33,.3),(0,.05,z+.07),color=hair)
    for e in(-.06,.06): ball(.045,(e,-.148,z+.015),color='#f4eee0',detail=2); ball(.026,(e,-.166,z+.015),color='#20160f',detail=2); box((.07,.02,.016),(e,-.158,z+.075),color=hair,bevel=.004)
    ball((.055,.09,.07),(0,-.165,z-.035),color=shade(skin,-.06)); box((.085,.02,.013),(0,-.146,z-.092),color='#8a4a3a',bevel=.004)
    for e in(-1,1):
        if ears: cone(.04,.17,(e*.19,0,z+.03),(0,e*65,0),skin,8)
        else: ball((.04,.07,.09),(e*.155,0,z),color=skin,detail=2)
    if beard: ball((.28,.2,.24),(0,-.07,z-.16),color=beard,lumpy=.2)
    if hat=='cap': cylinder(.2,.07,(0,.02,z+.16),color=cap); ball((.37,.37,.2),(0,.03,z+.19),color=cap)
    if hat=='hood': ball((.43,.4,.46),(0,.085,z+.03),color=cap)
def torso(c,z0,h,apron=None):
    cylinder(.23,h,(0,0,z0+h/2),color=c,top_radius=.17); ball((.44,.28,.2),(0,0,z0+h-.03),color=c); ring(.22,.05,(0,0,z0+.1),color='#3a2416',height=.07); cylinder(.07,.1,(0,0,z0+h+.06),color='#d8a880')
    if apron: box((.34,.04,h*.95),(0,-.2,z0+h*.42),(-4,0,0),apron,bevel=.015)
def arm(c,skin,s,elbow,hand,z):
    a=(s*.21,0,z); beam(a,elbow,.13,.11,c); ball(.12,elbow,color=c); beam(elbow,hand,.105,.085,c); ball(.11,hand,color=skin)
def stander(c,skin,hair,apron=None,hold=None,**k):
    def f():
        for s in(-1,1): cylinder(.08,.85,(s*.1,0,.42),color='#3a2c22'); box((.13,.26,.1),(s*.1,-.05,.05),color='#2a1c12',bevel=.03)
        torso(c,.78,.62,apron); head(1.66,skin,hair,**k)
        arm(c,skin,-1,(-.32,-.06,1.1),(-.22,-.34,1.12),1.34); arm(c,skin,1,(.32,-.06,1.1),(.2,-.36,1.16),1.34)
        if hold=='mug': mug(.2,-.44,1.1)
        if hold=='tray':
            cylinder(.23,.03,(0,-.45,1.17),color='#8a5a32')
            for a,b in((-.09,-.42),(.08,-.5),(.07,-.36)): mug(a,b,1.185)
    return f
def sitter(c,skin,hair,pose=0,**k):
    def f():
        cylinder(.19,.05,(0,0,.47),color=W)
        for a,b,_ in around(3,.13): beam((a,b,.46),(a*1.4,b*1.4,0),.05,color=D)
        for s in(-1,1): beam((s*.1,0,.56),(s*.12,-.4,.54),.17,.13,'#3d3026'); beam((s*.12,-.4,.54),(s*.12,-.42,.06),.13,.1,'#33261c'); box((.12,.25,.1),(s*.12,-.47,.05),color='#2a1c12',bevel=.03)
        torso(c,.5,.58); head(1.33,skin,hair,**k)
        arm(c,skin,-1,(-.32,-.16,.83),(-.14,-.44,.88),1.03)
        if pose: arm(c,skin,1,(.34,-.22,.95),(.2,-.42,1.14),1.03); mug(.2,-.5,1.06)
        else: arm(c,skin,1,(.32,-.16,.83),(.16,-.44,.88),1.03)
    return f
def table(r=.62):
    cylinder(r,.07,(0,0,.8),color='#80532f',rough=.4,sides=32); cylinder(.08,.75,(0,0,.4),color=D); cylinder(.32,.06,(0,0,.04),color=D,top_radius=.2)
S1,S2,S3='#e0b088','#c98f66','#8a5a3c'
tx,ty=-2.5,.55; put(table,tx,ty); candle(tx,ty+.05,.835); mug(tx+.3,ty-.25,.835)
put(sitter('#7a3a30',S1,'#8a4a22',1,beard='#8a4a22'),tx-.85,ty+.35,62); put(sitter('#41603f',S2,'#2a1c14',0,hat='cap',cap='#5a4a30'),tx+.2,ty+1,-8); put(sitter('#59507a',S1,'#c9a860',0,ears=True),tx+1,ty+.25,-72)
cylinder(.17,.03,(tx-.2,ty-.28,.85),color='#b8a888'); ball((.2,.15,.12),(tx-.2,ty-.28,.9),color='#a8642e'); ball((.1,.1,.08),(tx-.1,ty-.2,.89),color='#d8b84a')
tx,ty=2.6,.1; put(table,tx,ty); candle(tx-.05,ty,.835); mug(tx-.35,ty+.1,.835)
put(sitter('#2f3b4c',S3,'#1a1410',0,hat='hood',cap='#26303e'),tx+.45,ty+.92,-25); put(sitter('#8a6a35',S2,'#777777',1,beard='#8c8880'),tx-.75,ty+.65,48)
for i in range(4): box((.1,.15,.006),(tx+.15+i*.07,ty-.3+i*.03,.84+i*.002),(0,0,i*14),'#efe4c8',bevel=0)
put(stander('#d8ccb0',S2,'#4a2c18',apron='#e8e0cc',hold='mug',beard='#4a2c18'),1.75,3.5,8)
put(stander('#8a3f4c',S1,'#b8622a',apron='#efe6d2',hold='tray'),.15,2.0,12)
for x in(1.7,3.9): 
    cylinder(.2,.06,(x,2.05,.72),color=W); [beam((x+a,2.05+b,.7),(x+a*1.5,2.05+b*1.5,0),.05,color=D) for a,b,_ in around(4,.13)]
# stairs up to the rooms, left wall
for i in range(11): box((1.1,.36,.07),(-4.6,1.0+i*.34,.22+i*.27),color=shade(W,R(-.08,.1)),bevel=.01); box((1.1,.05,.24),(-4.6,.85+i*.34,.09+i*.27),color=shade(D,.2),bevel=0)
beam((-4.02,.85,1.05),(-4.02,4.4,3.85),.09,color=D)
for i in range(9): cylinder(.03,.85,(-4.02,1.0+i*.34,.65+i*.27),color=D,sides=8)
cylinder(.08,1.25,(-4.02,.82,.62),color=D); ball(.16,(-4.02,.82,1.28),color=W)
# notice board and window on right wall, left wall shield
box((.06,1.5,1.05),(5.04,1.25,1.95),color='#8a6238'); 
for b in(-.78,.78): box((.1,.08,1.2),(5.02,1.25+b,1.95),color=D)
for b,z,w,h in((-.45,2.1,.36,.45),(.05,2.0,.3,.4),(.48,2.12,.32,.4),(-.15,1.62,.36,.22)): box((.02,w,h),(4.99,1.25+b,z),(R(-5,5),0,0),shade('#efe2bd',R(-.08,.05)),bevel=0)
box((.1,1.1,1.1),(-5.16,-1.3,1.95),color=D); box((.06,.95,.95),(-5.1,-1.3,1.95),color='#4a6a9a',glow=.35,rough=.2)
for q in(0,): box((.08,.05,.95),(-5.07,-1.3,1.95),color=D); box((.08,.95,.05),(-5.07,-1.3,1.95),color=D)
put(builders.barrel,4.55,-1.0,0,.95,builders.WOODS['oak'],'closed',3); put(builders.crate,-4.5,-.1,12,.75,builders.WOODS['pale'],'braced',4)
# chandelier
ring(.62,.09,(.2,.3,2.72),color=D,height=.09)
for a in(0,120,240): beam((.2+.6*math.cos(math.radians(a)),.3+.6*math.sin(math.radians(a)),2.74),(.2,.3,3.35),.02,color='#3a3a3e')
for a,b,_ in around(6,.62): cylinder(.03,.12,(.2+a,.3+b,2.83),color='#f2e8cc',glow=.4); cone(.018,.07,(.2+a,.3+b,2.93),color='#ffd060',glow=2.2,sides=8)
lamp((.2,.3,2.45),75,(1,.7,.4),.5); lamp((-.3,-4.2,2.8),95,(1,.84,.68),1.2); lamp((3,3.6,2.9),38,(1,.72,.42),.3); lamp((3.0,4.2,1.9),8,(1,.7,.4),.2)
w=sc.world or bpy.data.worlds.new('w'); sc.world=w
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.85
sc.render.engine='CYCLES'; sc.cycles.samples=110; sc.cycles.use_denoising=True; sc.cycles.max_bounces=5
sc.render.resolution_x,sc.render.resolution_y=1280,800; sc.render.image_settings.file_format='PNG'
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=23
cam.location=(.1,-3.7,1.72); cam.rotation_euler=(Vector((.05,3,1.42))-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=OUT+'/tavern.png'; bpy.ops.render.render(write_still=True); print('SHOT')

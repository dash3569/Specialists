import sys, math, random, os, json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wcv
B='/home/al/Projects/Specialists/blender_maker'; OUT=sys.argv[sys.argv.index('--')+1]
sys.path[:0]=[B+'/inside',B]
sys.dont_write_bytecode=True
import kit, builders
for k,v in kit.EVERYTHING.items(): setattr(builders,k,v)
globals().update(kit.EVERYTHING)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene
def put(fn,x,y,turn=0,*a,**k):
    before=set(sc.objects); fn(*a,**k)
    e=bpy.data.objects.new('g',None); sc.collection.objects.link(e)
    for o in set(sc.objects)-before-{e}:
        if o.parent is None: o.parent=e
    e.location=(x,y,0); e.rotation_euler=(0,0,math.radians(turn)); return e
H=builders.house
red=('#a8472f','#e6d8b8','#5a3d28'); blue=('#4c6283','#ddd6c4','#4a3526'); brown=('#7d5a3a','#d9c49c','#4a3322'); grey=('#5d6168','#a9a79e','#3f3a36'); green=('#55704a','#e4d9bc','#553a26')
labels={}
def church():
    H(1.15,('#59616e','#cfccc2','#4f4a44'),'cottage',4)
    box((2,2,7.5),(-3.6,0,3.75),color='#c4c1b6',bevel=.05); box((2.3,2.3,.3),(-3.6,0,7.5),color='#8b8a84')
    cylinder(1.75,3.6,(-3.6,0,9.4),(0,0,45),'#59616e',0,4)
    box((.12,.12,1.1),(-3.6,0,11.6),color='#d9b04a',metal=.8,rough=.3); box((.6,.12,.12),(-3.6,0,11.8),color='#d9b04a',metal=.8,rough=.3)
    box((.7,.1,1.5),(-3.6,-1.02,5.4),color='#6fb0d8',glow=.5)
def hall():
    H(1.3,blue,'tall',7)
    box((1.5,1.5,2.2),(-1.3,0,8.9),color='#ddd6c4'); cylinder(1.3,1.6,(-1.3,0,10.8),(0,0,45),'#4c6283',0,4)
    cylinder(.5,.1,(-1.3,-.78,9.1),(90,0,0),'#f6efd8'); box((.06,.1,.4),(-1.3,-.86,9.25),color='#222222')
    for a in (-2.2,1.9): 
        cylinder(.06,3,(a,-3.4,1.5),color='#4a3526'); box((.9,.05,1.3),(a+.5,-3.4,2.3),color='#b03030')
def sign(color,shape):
    def f():
        box((1.1,.1,.1),(0,0,2.9),color='#3f2c1c'); cylinder(.07,3,(-.5,0,1.5),color='#3f2c1c'); box((.8,.08,.7),(.1,0,2.4),color=color)
        if shape=='mug': cylinder(.16,.34,(.1,-.08,2.4),color='#f0c040')
        if shape=='anvil': box((.45,.1,.16),(.1,-.08,2.48),color='#222222'); box((.2,.1,.26),(.1,-.08,2.3),color='#222222')
        if shape=='sack': ball((.36,.14,.4),(.1,-.08,2.38),color='#d8bf8a')
    return f
def forge():
    box((2.6,2,.12),(0,0,2.5),(8,0,0),color='#5d5048')
    for a in(-1.1,1.1):
        for b in(-.8,.8): cylinder(.08,2.5,(a,b,1.25),color='#4a3322')
    box((1,.9,.9),(-.4,.3,.45),color='#77746e'); box((.7,.6,.1),(-.4,.2,.93),color='#ff7a20',glow=6)
    box((.6,.25,.2),(.7,-.4,.75),color='#333740',metal=.7,rough=.4); cylinder(.18,.6,(.7,-.4,.32),color='#5d3f28')
def stall(c):
    def f():
        box((2.4,1.1,.9),(0,0,.45),color='#8a5f38')
        for i in range(6): box((.42,1.7,.06),(-1.05+i*.42,-.1,2.3),(14,0,0),color=c if i%2 else '#eee6d2')
        for a in(-1.1,1.1):
            for b in(-.7,.6): cylinder(.05,2.3,(a,b,1.1),color='#4a3322')
        for i in range(12): ball(.22,(-.9+(i%6)*.36,-.25+(i//6)*.4,1),color=random.choice(('#c03a2a','#d8a030','#6a9a3a')))
    return f
def person(body,hair,hat=None,thing=None):
    def f():
        for a in(-.11,.11): cylinder(.09,.6,(a,0,.3),color='#3a2c22')
        cylinder(.3,.8,(0,0,.95),color=body,top_radius=.2)
        for a in(-.3,.3): beam((a*.75,0,1.3),(a*1.15,-.12,.75),.14,color=shade(body,-.15))
        ball(.36,(0,0,1.56),color='#e0b088'); [ball(.05,(e,-.17,1.58),color='#201810',detail=2) for e in (-.07,.07)]; ball((.4,.38,.3),(0,.05,1.65),color=hair)
        if hat=='helmet': ball((.44,.44,.4),(0,.01,1.66),color='#a8b0ba',metal=.8,rough=.3)
        if hat=='wizard': cylinder(.36,.05,(0,0,1.7),color=body); cone(.22,.6,(0,0,2),color=body)
        if hat=='hood': ball((.46,.46,.46),(0,.07,1.6),color=shade(body,-.2))
        if thing=='staff': cylinder(.035,1.9,(.42,-.15,.95),color='#6a4526'); ball(.16,(.42,-.15,1.95),color='#70c0ff',glow=2)
        if thing=='sword': box((.07,.03,.9),(.4,-.2,.95),(25,0,0),color='#d0d6dc',metal=.8,rough=.25)
        if thing=='shield': cylinder(.32,.07,(-.4,-.18,1),(90,0,0),color='#a03028')
        if thing=='bow': ring(.45,.05,(.38,0,1.1),(0,90,0),color='#7a5028')
    return f
random.seed(3)
box((110,110,.1),(0,0,-.06),color='#6f9448',bevel=0)
# paving: square and roads
def paved(x0,x1,y0,y1,s=.95):
    y=y0; row=0
    while y<y1:
        x=x0+(row%2)*s/2
        while x<x1:
            c=shade('#b3a68c',random.uniform(-.13,.1)); box((s*.94,s*.94,.08),(x,y,.0),(0,0,random.uniform(-3,3)),c,bevel=.03); x+=s
        y+=s; row+=1
paved(-7,7,-6,4.5); paved(-1.7,1.7,-24.05,-6.5)
for _ in range(260):
    x,y=random.uniform(-20,20),random.uniform(-20,18)
    if abs(x)<8 and -7<y<6 or abs(x)<2.5: continue
    ball((random.uniform(.15,.4),)*2+(.22,),(x,y,.02),color=shade('#7ba44e',random.uniform(-.25,.2)),detail=1)
put(hall,0,8.2); labels['Town Hall']=(0,5.5,11.5)
put(church,-9.5,8); labels['Church']=(-10,5.5,10.8)
put(H,9.3,8,0,1.25,red,'tall',11); put(sign('#6a2f22','mug'),5.9,5.2); labels['Tavern']=(9.3,5.5,9.4)
put(H,-10.5,-1.5,90,1.15,green,'cottage',5); put(sign('#3f5d38','sack'),-7.5,-4.4,90); labels['General Store']=(-10.5,-1.5,5.9)
put(H,11.2,-1.2,-90,1.15,grey,'cottage',6); put(forge,9.2,-6,-90); put(sign('#b9b4a6','anvil'),7.6,2.0,-90); labels['Blacksmith']=(11.2,-1.2,5.9)
put(H,-9.5,-9.5,90,.95,brown,'cottage',9); labels['House']=(-9.5,-9.5,4.9)
put(builders.well,0,-.8,20,1.2,builders.KINDS['well']['colors'][next(iter(builders.KINDS['well']['colors']))] if isinstance(builders.KINDS['well'].get('colors'),dict) else ('#868a8c','#5a3d28','#a8472f'),'roof',2)
put(stall('#b03a30'),-4.6,1.9,10); put(stall('#2f6a90'),4.7,1.2,-12)
for x,y,s in((7.4,5.0,.9),(8.4,4.9,.8),(-7.4,-.2,.8)): put(builders.barrel,x,y,0,s,builders.WOODS['oak'],'closed',int(x*9)%50)
for x,y in((-7.3,.9),(-7.4,1.9),(8,-3.6)): put(builders.crate,x,y,random.uniform(0,30),.85,builders.WOODS['pale'],'braced',4)
for i,(x,y,s) in enumerate(((-15.5,3,1.1),(-5,12.5,1.1),(5,13,1.2),(15.5,4,1.1),(-15,12.5,1.2),(15.5,12.5,1.2),(-15.2,-5.5,1),(15.5,-5,1.1),(6,-11.5,1),(11.5,-12,1.1))):
    put(builders.tree,x,y,i*50,s*.95,builders.LEAVES['green' if i%3 else 'dark'],'round',i+3)
for i in range(3): put(person(('#7a5a8a','#8a6a3a','#4a6a5a')[i],('#5a3a20','#222222','#c0a060')[i]),(-3.6,3.9,2.9)[i],(.2,-.6,5)[i],(0,150,20)[i])
party=[]
P=(('#8a94a4','#543620','helmet','sword'),('#c8c0a8','#b85a28','helmet','shield'),('#4048a0','#e2d6a0','wizard','staff'),('#48683a','#6e421e','hood',None),('#6a4a2a','#402818',None,'bow'),('#8a3a30','#222222',None,'sword'))
for i,p in enumerate(P): party.append(put(person(*p),(-.75,.75)[i%2],-4.2-1.15*(i//2),180))
# light
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sc.collection.objects.link(sun)
sun.data.energy,sun.data.angle,sun.data.color=3.4,.03,(1,.93,.8); sun.rotation_euler=[math.radians(a) for a in(46,12,-28)]
w=sc.world or bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.42,.6,.9,1); bg.inputs[1].default_value=.75
sc.view_settings.view_transform='Standard'; sc.render.engine='CYCLES'; sc.cycles.samples=28; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4
sc.render.resolution_x,sc.render.resolution_y=1280,800; sc.render.image_settings.file_format='PNG'
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_end=300
info={}
def shot(name,way,aim,scale=None,lens=24,loc=None,hide=False):
    for e in party:
        for o in e.children: o.hide_render=hide
    if scale:
        cam.data.type='ORTHO'; cam.data.ortho_scale=scale; v=Vector(way).normalized(); cam.location=Vector(aim)+v*80
        cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    else:
        cam.data.type='PERSP'; cam.data.lens=lens; cam.location=loc; cam.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    info[name]={k:list(wcv(sc,cam,Vector(p))) for k,p in labels.items()}
    sc.render.filepath=f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('SHOT',name,flush=True)
shot('top',(0,-1,1.45),(0,2.2,2),37)
shot('iso',(1,-1,.95),(-.3,.8,3.2),41)
shot('first',None,(-.4,6,3.3),lens=21,loc=(1.2,-9.5,1.75),hide=True)
json.dump(info,open(OUT+'/labels.json','w'))

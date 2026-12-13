import bpy as b, math, random, json, sys, shutil, time
from mathutils import Vector
from pathlib import Path
from math import pi
root=Path(__file__).resolve().parents[1]
project=root/'01_project'/'Relay.blend'
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
win=b.context.window
def box(name,p,d,m=None,r=0,parent=None):
    mesh=b.data.meshes.new(name)
    mesh.from_pydata([(x*d[0]/2,y*d[1]/2,z*d[2]/2) for z in (-1,1) for y in (-1,1) for x in (-1,1)],[],[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
    o=b.data.objects.new(name,mesh);sc.collection.objects.link(o);o.location=p
    return finish(o,m,r,parent)
def finish(o,m,r,parent):
    if m:o.data.materials.append(m)
    if r:
        mod=o.modifiers.new('Machined edge','BEVEL');mod.width=r;mod.segments=3;mod.harden_normals=True
        o.modifiers.new('Surface','WEIGHTED_NORMAL')
    if parent:o.parent=parent
    return o
def rigid(o,active=False,moving=False,mu=.6):
    b.context.view_layer.objects.active=o
    b.ops.rigidbody.object_add()
    rb=o.rigid_body;rb.type='ACTIVE' if active else 'PASSIVE';rb.kinematic=moving
    rb.collision_shape='BOX';rb.mesh_source='BASE';rb.friction=mu;rb.restitution=.035;rb.use_margin=True;rb.collision_margin=.002
    rb.linear_damping=.02;rb.angular_damping=.22
    return o
def key(o,f,p,prop='location'):
    setattr(o,prop,p);o.keyframe_insert(data_path=prop,frame=f)
def linear(o):
    for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
Z=1.6
lanes=[.55,3.15]
def physics():
    global boxes,pads
    boxes=[];pads=[]
    b.ops.rigidbody.world_add()
    w=sc.rigidbody_world;w.substeps_per_frame=12;w.solver_iterations=20
    pc=w.point_cache;pc.frame_start=1;pc.frame_end=end
    o=rigid(box('Surface velocity',(-7,0,Z-.08),(24,1.44,.16)),False,True,1)
    o.hide_render=True;o.display_type='WIRE'
    for f,x in [(1,0),(10,0),(18,.15),(304,10.875),(312,11.025)]:key(o,f,(-7+(0 if idle else x),0,Z-.08))
    linear(o)
    for i in range(4):
        boxes.append(rigid(box('Parcel '+str(i+1),(-1.9-1.75*i,0,Z+.212),(.75,.61,.42),kraft,.018),True,False,.85))
    for j,x in enumerate(lanes):
        pad=rigid(box('Diverter',(x,.8,Z+.22),(1.05,.1,.39),ink,.025),False,True,.8)
        pads.append(pad)
        for f in ([] if idle else [72,165] if j==0 else [188,281]):
            for dt,y in [(0,.8),(6,.4),(21,-.67),(32,.8)]:key(pad,f+dt,(x,y,Z+.22))
        if not idle:linear(pad)
        rigid(box('Base',(x,-1.57,.63),(1.75,1.62,.1),ink,.025))
        for s in [-1,1]:
            rigid(box('Side',(x+s*.835,-1.57,1.1),(.08,1.62,.84),ink,.02))
            rigid(box('End',(x,-1.57+s*.77,1.1),(1.59,.08,.84),(glass if s==-1 else ink),.02))
def trace():
    out=[]
    b.context.evaluated_depsgraph_get()
    for f in range(1,end+1):
        sc.frame_set(f)
        out.append([[round(a,6) for row in o.matrix_world for a in row] for o in boxes])
    return out

def material(name,c,metal=0,rough=.32,glow=0):
    m=b.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    for k,v in [('Base Color',(*c,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*c,1)),('Emission Strength',glow)]:p[k].default_value=v
    m.diffuse_color=(*c,1)
    return m
ink=material('Midnight enamel',(.025,.049,.076),.48)
black=material('Elastomer',(.009,.016,.021),0,.6)
belt=material('Graphite belt',(.044,.067,.082),.12,.48)
white=material('Porcelain powder coat',(.72,.79,.84),.24,.25)
steel=material('Satin aluminium',(.48,.58,.67),.84,.26)
chrome=material('Ground shaft',(.61,.68,.74),.94,.16)
kraft=material('Kraft',(.59,.29,.108),0,.63)
tape=material('Packing tape',(.78,.46,.21),0,.29)
paper=material('Stock',(.96,.94,.86))
colors=[material('Tangerine',(1,.145,.017),.17),material('Lagoon',(.004,.5,.61),.18)]
led=material('Signal',(.06,.95,.68),0,.24,3)
red=material('Laser',(1,.025,.008),0,.25,4)
glass=material('Tinted safety glass',(.15,.38,.46),.23,.12)
gp=glass.node_tree.nodes.get('Principled BSDF').inputs
gp['Alpha'].default_value=.19
floor=material('Sweep',(.235,.29,.35),.15,.41)
def cyl(n,p,rad,h,m,axis='Z',parent=None,N=32):
    mesh=b.data.meshes.new(n)
    mesh.from_pydata([(rad*math.cos(i*2*pi/N),rad*math.sin(i*2*pi/N),z) for z in [-h/2,h/2] for i in range(N)],[],[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)])
    for face in list(mesh.polygons)[2:]:face.use_smooth=True
    o=b.data.objects.new(n,mesh);sc.collection.objects.link(o);o.location=p
    o.rotation_euler=(pi/2 if axis=='Y' else 0,pi/2 if axis=='X' else 0,0)
    return finish(o,m,min(.006,h*.15),parent)
def label(txt,p,size,m,parent=None,top=False):
    d=b.data.curves.new(txt,'FONT');d.body=txt;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.extrude=.001
    o=b.data.objects.new(txt,d);sc.collection.objects.link(o);o.location=p
    if not top:o.rotation_euler.x=pi/2
    return finish(o,m,0,parent)
def rig():
    arm=b.data.armatures.new('Twin slide')
    ob=b.data.objects.new('ACTUATORS',arm);sc.collection.objects.link(ob);b.context.view_layer.objects.active=ob
    b.ops.object.mode_set(mode='EDIT')
    for j in range(2):
        bone=arm.edit_bones.new('Slide' + str(j));bone.head=(0,0,0);bone.tail=(0,.45,0)
    b.ops.object.mode_set(mode='POSE')
    for j,bo in enumerate(ob.pose.bones):
        bo.constraints.new('COPY_LOCATION').target=pads[j]
    b.ops.object.mode_set(mode='OBJECT')
    for j,x in enumerate(lanes):
        m=colors[j]
        for a in [-.32,0,.32]:
            o=cyl('Ram',(a,1.13,0),.065 if not a else .036,2.17,chrome,'Y',ob)
            o.parent_type='BONE';o.parent_bone='Slide'+str(j);o.location.y-=.45
            cyl('Bush',(x+a,.99,1.82),.095,.14,steel,'Y')
        box('Slide casing',(x,2.07,1.82),(1,2.05,.48),white,.065)
        box('Spine',(x,2.08,2.061),(.34,1.87,.015),ink,.006)
        for i in range(8):box('Vent',(x,2.4+i*.059,2.07),(.225,.025,.008),black,.003)
        box('Sleeve',(x,1.15,1.82),(1.025,.13,.497),m,.04)
        box('Shoe',(0,-.0461,0),(1.0,.008,.345),m,.003,pads[j])
        box('Cap',(0,0,.194),(.94,.08,.008),m,.003,pads[j])
        for y in [1.27,2.92]:
            box('Mount',(x,y,1.48),(.82,.24,.22),steel,.02)
            box('Bridge',(x,y,.99),(.65,.21,.82),ink,.025)
        box('Plinth',(x,1.9,.43),(1.04,2.52,.32),white,.05)
        for y in [.88,2.86]:cyl('Isolation',(x,y,.14),.23,.28,black)
        for s in [-1,1]:
            box('Reinforcement',(x+s*.837,-1.57,1.48),(.105,1.65,.084),m,.012)
            box('Corner',(x+s*.835,-2.39,1.08),(.11,.07,.84),steel,.01)
            for y in [-2.16,-.98]:cyl('Tote foot',(x+s*.66,y,.29),.094,.58,ink)
        box('Sill',(x,-2.4,.75),(1.78,.076,.29),m,.022)
        label(['A   /   01','B   /   02'][j],(x,-2.441,.75),.185,paper)
        box('Window rail',(x,-2.391,1.48),(1.76,.04,.07),m,.01)
        for s in [-1,1]:
            for z in [.75,1.48]:cyl('Rivet',(x+s*.81,-2.445,z),.024,.024,chrome,'Y',N=8)
def detailing():
    random.seed(6387)
    for i,o in enumerate(boxes):
        m=colors[i%2]
        box('Tape',(0,0,.2104),(.731,.094,.0015),tape,0,o)
        box('Seal',(-.246,0,.211),(.155,.584,.002),m,0,o)
        box('Route',(-.246,-.3052,0),(.155,.002,.39),m,0,o)
        label('AB'[i%2],(-.246,-.307,0),.147,paper,o)
        label('AB'[i%2],(-.246,-.18,.213),.14,paper,o,True)
        box('Waybill',(.112,-.022,.212),(.36,.35,.002),paper,0,o)
        label('RLY   /   00'+str(i+1),(.107,.091,.214),.049,ink,o,True)
        for k in range(24):box('Code',(-.03+k*.012,-.042,.214),(.003*random.randint(1,3),.151,.001),black,0,o)
        label('UP   //   '+str(i+1),(.126,-.307,-.076),.052,ink,o)
    rig()
    box('Stage',(0,0,-.11),(200,200,.22),floor)
    box('Deck',(-1.7,0,1.5),(12.2,1.44,.2),belt,.025)
    box('Return',(-1.7,0,1.235),(12.2,1.44,.085),black,.014)
    for x in [-7.8,4.5]:
        drum=cyl('Drive',(x,0,1.396),.204,1.49,steel,'Y')
        for f,s in [(1,0),(10,0),(18,.15),(304,10.875),(312,11.025)]:
            key(drum,f,(pi/2,0 if idle else s/.204,0),'rotation_euler')
        linear(drum)
        cyl('Hub',(0,0,.75),.149,.06,ink,parent=drum)
        for k in range(6):cyl('Bolt',(.108*math.cos(k*pi/3),.108*math.sin(k*pi/3),.79),.016,.03,chrome,parent=drum,N=6)
        cyl('Lagging',(x,0,1.396),.205,1.424,black,'Y')
    for side in [-1,1]:
        y=side*.774
        box('Rail',(-1.7,y,1.348),(12.22,.1,.292),white,.032)
        box('T slot',(-1.7,side*.826,1.337),(12,.008,.048),ink)
        for i in range(25):
            x=-7.6+i*.49
            cyl('Fastener',(x,side*.838,1.337),.026,.023,steel,'Y',N=6)
    for x in [-7.2,-4.7,-1.23,1.85,4.18]:
        for s in [-1,1]:
            y=.62*s
            box('Upright',(x,y,.69),(.21,.21,1.035),steel,.018)
            box('Inlay',(x,y+s*.106,.69),(.047,.005,.98),ink)
            cyl('Leveller',(x,y,.128),.06,.17,chrome)
            cyl('Pad',(x,y,.05),.157,.1,black)
        box('Tie',(x,0,.38),(.168,1.21,.147),ink,.016)
    box('Cable race',(-1.58,0,.578),(11.8,.37,.33),ink,.036)

    # Moving registration pattern in local belt coordinates
    deck=next(o for o in sc.objects if o.name.startswith('Deck'))
    mb=belt.copy();deck.data.materials[0]=mb
    nt=mb.node_tree;link=nt.links.new
    def op(typ,src,v):
        n=nt.nodes.new('ShaderNodeMath');n.operation=typ;link(src,n.inputs[0]);n.inputs[1].default_value=v
        return n.outputs[0]
    ref=b.data.objects.new('Encoder',None);sc.collection.objects.link(ref)
    for f,s in [(1,0),(10,0),(18,.15),(304,10.875),(312,11.025)]:key(ref,f,(0 if idle else s,0,0))
    linear(ref)
    tc=nt.nodes.new('ShaderNodeTexCoord');tc.object=ref
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');link(tc.outputs['Object'],sep.inputs[0])
    x,y=sep.outputs[:2]
    def combine(typ,a,v):
        n=nt.nodes.new('ShaderNodeMath');n.operation=typ;link(a,n.inputs[0]);link(v,n.inputs[1]);return n.outputs[0]
    edge=op('GREATER_THAN',op('ABSOLUTE',y,0),.56)
    stripe=op('LESS_THAN',op('PINGPONG',x,.22),.026)
    seam=op('LESS_THAN',op('PINGPONG',x,.22),.003)
    mix=nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(.037,.058,.072,1);mix.inputs[2].default_value=(.33,.41,.44,1)
    link(combine('MAXIMUM',combine('MULTIPLY',stripe,edge),op('MULTIPLY',seam,.24)),mix.inputs[0])
    link(mix.outputs[0],nt.nodes.get('Principled BSDF').inputs['Base Color'])
    x=-1.18
    for s in [-1,1]:
        box('Gate post',(x,s*.826,2.018),(.25,.137,1.245),ink,.036)
        box('Light pipe',(x,s*.899,2.126),(.068,.015,.613),led,.005)
        box('Gate shoe',(x,s*.826,1.52),(.37,.205,.24),steel,.035)
    box('Reader',(x,0,2.612),(.52,1.945,.313),white,.055)
    box('Optics',(x,0,2.433),(.306,1.31,.075),black,.025)
    box('Line',(x,0,2.393),(.028,1.13,.01),red)
    box('Fascia',(x,-.973,2.61),(.436,.014,.187),ink,.006)
    label('SCAN',(x,-.985,2.61),.111,paper)
    box('Lens',(x,0,2.764),(.364,1.631,.032),ink,.014)
    pulse=material('Standby',(.014,.05,.06)) if idle else led.copy()
    if not idle:
        inp=pulse.node_tree.nodes.get('Principled BSDF').inputs
        for f,c in [(1,(.014,.05,.06,1)),(10,(.06,.95,.68,1)),(33,(1,.088,.004,1)),(79,(.005,.64,.9,1)),(126,(1,.088,.004,1)),(173,(.005,.64,.9,1)),(314,(.06,.95,.68,1))]:
            for k in ['Base Color','Emission Color']:
                key(inp[k],max(f-2,1),tuple(inp[k].default_value),'default_value');key(inp[k],f,c,'default_value')
    for i in range(5):box('Decode',(x,-.52+.26*i,2.785),(.23,.183,.015),pulse,.006)
    light=b.data.lights.new('Read head','AREA');light.shape='RECTANGLE';light.size=.015;light.size_y=1.03;light.color=(1,.008,.002);light.energy=27;light.spread=.115
    lamp=b.data.objects.new('Scan line',light);sc.collection.objects.link(lamp);lamp.location=(x,0,2.381)
    if idle:light.energy=0
    else:
        for f,e in [(1,0),(10,0),(12,27),(191,27),(193,0)]:key(light,f,e,'energy')
    x=-3.04
    box('Controller',(x,-1.026,.836),(1.43,.61,1.512),white,.064)
    box('Kick',(x,-1.026,.085),(1.29,.51,.17),ink,.026)
    box('Bezel',(x,-1.34,1.219),(1.26,.05,.561),ink,.028)
    box('HMI',(x-.18,-1.372,1.22),(.812,.018,.396),black,.007)
    label('LINE   /   04',(x-.211,-1.386,1.277),.112,paper)
    for i in range(6):box('Meter',(x-.48+.102*i,-1.385,1.126),(.081,.008,.039),pulse)
    for i,m in enumerate([colors[0],led]):
        cyl('Switch',(x+.422,-1.391,1.339-.235*i),.098,.061,steel,'Y')
        cyl('Switch cap',(x+.422,-1.434,1.339-.235*i),.072,.057,m,'Y')
    for i in range(7):box('Louver',(x-.28,-1.335,.31+.052*i),(.515,.013,.021),ink,.005)
    label('R  /  02',(x+.29,-1.338,.47),.14,ink)
    for p,size,power,c in [((-3,-4,9),7,1350,(1,.89,.78)),((2,5,7),5,1650,(.68,.84,1)),((7,-3,4),4,635,(.81,.95,1)),((-8,2,5),4,670,(.8,.92,1))]:
        data=b.data.lights.new('Softbox','AREA');data.shape='DISK';data.size=size;data.energy=power;data.color=c
        o=b.data.objects.new('Softbox',data);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((-1,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
def camera():
    d=b.data.cameras.new('Optic');cam=b.data.objects.new('Dolly',d);sc.collection.objects.link(cam);sc.camera=cam
    focus=b.data.objects.new('Aim',None);sc.collection.objects.link(focus)
    c=cam.constraints.new('TRACK_TO');c.track_axis='TRACK_NEGATIVE_Z';c.up_axis='UP_Y';c.target=focus
    d.dof.use_dof=True;d.dof.focus_object=focus;d.dof.aperture_fstop=6
    keys=[
    [(1,(10,-13,9),(-.72,0,.94),41),(36,(5,-15,8),(-1.05,0,1.27),43),(72,(-.4,-16,7),(-1.55,0,1.27),43)],
    [(1,(-6.6,-6.1,4.74),(-3.7,-.25,1.53),39),(38,(-3.72,-4.2,4.2),(-1.66,0,1.92),45),(73,(1.94,-4.8,4.91),(.21,-.26,1.74),43),(103,(2.4,-4.81,5.24),(.44,-.99,1.39),45),(139,(1.1,-5.88,5.11),(.47,-.15,1.63),41),(185,(1.63,-6.9,6.52),(1.53,-.54,1.44),38),(217,(3.86,-5.57,5.9),(2.43,-.86,1.46),43),(257,(5.47,-4.76,4.21),(2.08,0,1.78),49),(293,(5.65,-4.58,4.93),(3.06,-.56,1.68),45),(315,(4.83,-5.75,5.47),(2.41,-1.16,1.37),45),(336,(4.35,-7.13,5.92),(1.77,-.82,1.35),43)],
    [(320,(4.89,-4.24,3.43),(3.16,-1.51,1.27),60),(353,(3.04,-4.76,3.87),(2.54,-1.55,1.21),46),(391,(1.41,-5.84,4.51),(1.85,-1.49,1.09),41)]][idx]
    for f,p,t,l in keys:key(cam,f,p);key(focus,f,t);key(d,f,l,'lens')
    for area in win.screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False

shots=[('S01',1,72),('S02',1,336),('S03',320,391)]
def parcels():return sorted([o for o in sc.objects if o.rigid_body and o.rigid_body.type=='ACTIVE'],key=lambda o:o.name)
def gpu():
    p=b.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.refresh_devices()
    for dev in p.devices:dev.use=dev.type=='OPTIX'
    return any(dev.use for dev in p.devices)
def build():
    global sc,idx,end,idle,boxes,pads
    for idx,(name,start,end) in enumerate(shots):
        idle=idx==0
        sc=win.scene if idle else b.data.scenes.new(name)
        sc.name=name;win.scene=sc
        sc.frame_start=start;sc.frame_end=end;sc.frame_set(1)
        sc.world=b.data.worlds.new('Studio');sc.world.color=(.29,.35,.44)
        r=sc.render;r.engine='CYCLES';r.fps=24;r.resolution_x=1920;r.resolution_y=1080;r.resolution_percentage=100
        r.filepath='//../04_render/'+name+'/';r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='16';r.image_settings.compression=15
        r.use_persistent_data=True
        sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
        cy=sc.cycles;cy.device='GPU';cy.samples=12;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.max_bounces=4;cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.seed=6387
        physics()
        pc=sc.rigidbody_world.point_cache
        with b.context.temp_override(point_cache=pc):b.ops.ptcache.bake(bake=True)
        assert pc.is_baked
        data=trace();print('BAKED',name,pc.info,data[-1],flush=True)
        (root/'03_cache'/(name+'.json')).write_text(json.dumps(data))
        sc.frame_set(start)
    b.ops.wm.save_as_mainfile(filepath=str(root/'03_cache/Simulation.blend'),copy=True,compress=True)
    for idx,(name,start,end) in enumerate(shots):
        idle=idx==0;sc=b.data.scenes[name];win.scene=sc;boxes=parcels()
        pads=sorted([o for o in sc.objects if o.name.startswith('Diverter')],key=lambda o:o.location.x)
        detailing();camera();sc.frame_set(start)
    win.scene=b.data.scenes['S01']
    b.ops.wm.save_as_mainfile(filepath=str(project),compress=True,relative_remap=False)
    verify()
def verify():
    global win,sc,boxes,end
    report={}
    for path in [root/'03_cache/Simulation.blend',project]:
        b.ops.wm.open_mainfile(filepath=str(path));win=b.context.window
        assert len(b.data.scenes)==3
        for name,start,end in shots:
            sc=b.data.scenes[name];win.scene=sc;boxes=parcels()
            data=json.loads((root/'03_cache'/(name+'.json')).read_text())
            pc=sc.rigidbody_world.point_cache
            result=trace()
            report[path.name+'/'+name]=[pc.info,pc.is_baked,result==data]
            print('VERIFY',name,report[path.name+'/'+name],flush=True)
            print('DIFF', [o.name for o in boxes],max((abs(x-y),i) for i,(a,l) in enumerate(zip(data,result)) for p,q in zip(a,l) for x,y in zip(p,q)),flush=True)
            assert pc.is_baked and data==result
            sc.frame_set(start)
    (root/'03_cache/verify.json').write_text(json.dumps(report,indent=2))
def render():
    has=gpu()
    for idx,(name,start,end) in enumerate(shots):
        sc=b.data.scenes[name];win.scene=sc
        if not has:sc.cycles.device='CPU'
        if '--test' in sys.argv or '--proof' in sys.argv:
            test='--test' in sys.argv
            for f in ([(start+end)//2] if not test else [[1,72],[38,95,187,312],[320,391]][idx]):
                sc.frame_set(f);sc.cycles.samples=4 if not test else 12
                sc.render.filepath=str(root/('tmp' if test else '08_preview')/(name+'_'+str(f)+'.png'))
                now=time.time();b.ops.render.render(write_still=True);print('BENCH',name,f,time.time()-now,flush=True)
        else:
            sc.render.use_overwrite="--resume" not in sys.argv
            b.ops.render.render(animation=True,scene=name)
if '--reuse' in sys.argv:verify()
else:build()
if any(x in sys.argv for x in ['--test','--proof','--render']):render()


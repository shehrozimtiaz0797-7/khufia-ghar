# Night cameras for Nobody Leaves: python cam.py SCENE base SAMPLES WIDTH OUT STATE
# First-person places for Would You Survive? choice Shorts (all modelled here, nothing taken from others).
# done: kitchen   (places with a fourth picture, MODE done: the thing is already done, e.g. the lid is on the pan)
#   python sets.py SET MODE SAMPLES WIDTH OUT      MODE = base | alt | mask | depth
# base = normal light, alt = the danger light, mask = one flat colour per thing you can choose, depth = metres/DMAX
import bpy,math,sys,random
from mathutils import Vector,noise
SET,MODE,N,RX,OUT=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5];ST=int(sys.argv[6]) if len(sys.argv)>6 else 0
R=random.Random(7);FLAT=MODE in('mask','depth')
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16 if MODE=='mask' else (4 if MODE=='depth' else N);sc.cycles.use_denoising=not FLAT;sc.cycles.max_bounces=5
sc.render.resolution_x=RX;sc.render.resolution_y=RX*16//9;sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='16' if MODE=='depth' else '8'
sc.view_settings.view_transform='Raw' if FLAT else 'AgX'
W=bpy.data.worlds.new('w');sc.world=W;W.use_nodes=True;BG=W.node_tree.nodes['Background']
def world(c,s):BG.inputs[0].default_value=(*c,1);BG.inputs[1].default_value=0 if FLAT else s
ID={};DMAX=[6.]
def mat(n,c,ro=.5,me=0,em=0,ec=None,bump=0,sc_=300,c2=None,cs=6,tr=0,alpha=1):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=ro;b.inputs['Metallic'].default_value=me
    if tr:b.inputs['Transmission Weight'].default_value=tr
    if em:b.inputs['Emission Color'].default_value=(*(ec or c),1);b.inputs['Emission Strength'].default_value=em
    if c2:
        x=t.nodes.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=cs;x.inputs['Detail'].default_value=8;r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.38;r.color_ramp.elements[1].position=.62;r.color_ramp.elements[0].color=(*c,1);r.color_ramp.elements[1].color=(*c2,1)
        g=t.nodes.new('ShaderNodeNewGeometry');t.links.new(g.outputs['Position'],x.inputs['Vector']);t.links.new(x.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Base Color'])
    if bump:
        x=t.nodes.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc_;y=t.nodes.new('ShaderNodeBump');y.inputs['Strength'].default_value=bump;t.links.new(x.outputs[0],y.inputs['Height']);t.links.new(y.outputs[0],b.inputs['Normal'])
    return m
def add(o,m,tag=None,bev=0,smooth=True):
    o.data.materials.append(m)
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;b.limit_method='ANGLE'
    if smooth and hasattr(o.data,'polygons'):
        for p in o.data.polygons:p.use_smooth=True
    ID[o.name]=tag;return o
def box(p,s,m,tag=None,bev=.01,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p,rotation=rot);o=bpy.context.object;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return add(o,m,tag,bev,bev>0)
def cyl(p,r,h,m,tag=None,bev=.004,rot=(0,0,0),r2=None,v=48):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=h,location=p,rotation=rot);return add(bpy.context.object,m,tag,bev)
def ball(p,s,m,tag=None,rot=(0,0,0),sub=4,rough=0,rs=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=p,rotation=rot);o=bpy.context.object;s=(s,)*3 if not hasattr(s,'__len__') else s
    if rough:
        k=R.uniform(0,99)
        for v in o.data.vertices:v.co*=1+rough*noise.noise(v.co*rs+Vector((k,k,k)))
    o.scale=s;return add(o,m,tag)
def mesh(v,f,m,tag=None,th=0,bev=0,smooth=False):
    me=bpy.data.meshes.new('p');me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new('p',me);bpy.context.collection.objects.link(o)
    if th:s=o.modifiers.new('s','SOLIDIFY');s.thickness=th;s.offset=0
    return add(o,m,tag,bev,smooth)
def lathe(prof,p,m,tag=None,n=64,rot=(0,0,0)):
    v=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for i in range(n) for r,z in prof];k=len(prof);f=[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1) for i in range(n) for j in range(k-1)];o=mesh(v,f,m,tag,smooth=True);o.location=p;o.rotation_euler=rot;return o
def tube(pts,r,m,tag=None,cyc=False,r2=None):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=1;c.bevel_resolution=4;c.use_fill_caps=True;s=c.splines.new('POLY');s.points.add(len(pts)-1);s.use_cyclic_u=cyc
    for i,(q,a) in enumerate(zip(s.points,pts)):q.co=(*a,1);q.radius=r if r2 is None else r+(r2-r)*i/(len(pts)-1)
    o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);c.materials.append(m);ID[o.name]=tag;return o
def light(k,p,e,c,sz=.3,to=None):
    if FLAT:return
    l=bpy.data.lights.new('l',k);l.energy=e;l.color=c
    if k=='AREA':l.size=sz
    elif k=='SUN':l.angle=sz
    else:l.shadow_soft_size=sz
    o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.location=p
    if to:o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def cam(p,to,lens):
    c=bpy.data.cameras.new('c');c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=lens;c.clip_end=2000;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.camera=o
def grid(x0,x1,y0,y1,nx,ny,h,m,tag=None):
    v=[(x0+(x1-x0)*i/nx,y0+(y1-y0)*(j/ny)**2,0) for i in range(nx+1) for j in range(ny+1)];v=[(x,y,h(x,y)) for x,y,_ in v];f=[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)];return mesh(v,f,m,tag,smooth=True)
def text(s,p,sz,m,rot,tag=None):
    c=bpy.data.curves.new('x','FONT');c.body=s;c.size=sz;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.0006;o=bpy.data.objects.new('x',c);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=rot;c.materials.append(m);ID[o.name]=tag;return o
def scatter(proto,pts,m,tag=None):
    'many copies of one small mesh, joined in one object'
    V=[];F=[]
    for x,y,z,s,a,lean in pts:
        k=len(V);ca,sa=math.cos(a),math.sin(a)
        for px,py,pz in proto[0]:V.append((x+(px*ca-py*sa+lean*pz*pz)*s,y+(px*sa+py*ca)*s,z+pz*s))
        F+=[tuple(k+i for i in f) for f in proto[1]]
    return mesh(V,F,m,tag)
def pine(x,y,z,h,m,tr,tag=None):
    tube([(x,y,z),(x,y,z+h*.95)],h*.022,tr,tag,r2=h*.004)
    for i in range(9):
        q=i/9;r=h*.20*(1-q)**.8+h*.012;zz=z+h*(.14+.84*q);v=[(x,y,zz+h*.135)];n=18
        for k in range(n):a=2*math.pi*k/n+i;rr=r*(1 if k%2 else .62)*R.uniform(.85,1.12);v.append((x+rr*math.cos(a),y+rr*math.sin(a),zz-(.05*h if k%2 else 0)*(1-q)))
        mesh(v,[(0,1+k,1+(k+1)%n) for k in range(n)],m,tag)
def mitten(p,side,m,cuff,to):
    'a hand in a thick glove, palm down, fingers away from you'
    x,y,z=p;ball((x,y,z),(.062,.088,.036),m,sub=4,rough=.05);ball((x+side*.002,y+.075,z-.004),(.052,.058,.030),m,sub=4,rough=.05);ball((x-side*.062,y+.018,z-.006),(.024,.050,.024),m,rot=(0,0,side*.55),sub=3,rough=.05)
    a=Vector(p);b=Vector(to);d=(b-a).normalized();tube([tuple(a+d*.07),tuple(a+d*.105)],.060,cuff);tube([tuple(a+d*.10),tuple(a+d*.3),tuple(b)],.058,m,r2=.085)

def person(x,y,z,h,m,face,rot=0,lean=0,arm=0):
    'a tall thin shape in a long coat; the face is only a pale oval with two dark holes'
    E=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(E);L=[]
    k=h/2.0
    L.append(lathe([(0,0),(.17,.0),(.19,.10),(.17,.55),(.165,.95),(.20,1.30),(.225,1.48),(.17,1.60),(.07,1.66),(.062,1.74),(0,1.75)],(0,0,0),m,n=40))
    for s in(-1,1):
        a=arm if s>0 else arm*.3;p=[(s*.20,0,1.52),(s*(.27+.05*a),-.04-.12*a,1.18+.10*a),(s*.27,-.09-.36*a,.86+.30*a),(s*.265,-.12-.46*a,.70+.42*a)];L.append(tube(p,.050,m,r2=.028))
        for i in range(4):q=p[-1];L.append(tube([q,(q[0]+(i-1.5)*.018,q[1]-.01-.05*a,q[2]-.10+.10*a),(q[0]+(i-1.5)*.026,q[1]-.03-.10*a,q[2]-.20+.17*a)],.009,face,r2=.004))
    # head hangs to one side; no face, only two small lights where eyes give the lamp back
    T=bpy.data.objects.new('t',None);bpy.context.collection.objects.link(T);T.location=(0,0,1.70);T.rotation_euler=(.10,.62,0);T.parent=E
    EY=mat('ey',(1,1,.9),.3,em=7,ec=(.95,1,.85));q=[tube([(0,0,-.02),(0,-.01,.09)],.050,m),ball((0,-.03,.19),(.088,.105,.128),m,sub=5,rough=.06)]
    for k_ in(-1,1):q.append(ball((k_*.034,-.128,.205),(.0085,.006,.0085),EY,sub=2))
    for o in q:o.parent=T
    for o in L:o.parent=E
    E.scale=(k*.95,k*.95,k);E.location=(x,y,z);E.rotation_euler=(lean,0,rot);return E
def hallway():
    world((.02,.02,.022),.25);WP=mat('wp',(.40,.36,.28),.85,c2=(.30,.26,.20),cs=3);WD=mat('wd',(.16,.09,.05),.45,c2=(.11,.06,.035),cs=8);CR=mat('cr',(.22,.05,.05),.95,c2=(.15,.035,.035),cs=9,bump=.3,sc_=300);WH=mat('wh',(.55,.53,.48),.7);BR=mat('br',(.55,.42,.18),.3,1);BL=mat('blk',(.0,.0,.0),1)
    L=13;box((0,L/2,-.02),(2.0,L,.04),mat('f',(.10,.07,.05),.5),None,0);box((0,L/2,.005),(1.2,L,.012),CR,None,0);box((0,L/2,2.72),(2.0,L,.04),WH,None,0)
    for s in(-1,1):box((s*1.02,L/2,1.35),(.04,L,2.7),WP,None,0);box((s*.995,L/2,.5),(.02,L,1.0),WD,None,.004);box((s*.985,L/2,1.02),(.04,L,.05),WD,None,.008);box((s*.985,L/2,.07),(.04,L,.14),WD,None,.008)
    def door(s,y,op=0,no='1'):
        for d in(-.47,.47):box((s*.985,y+d,1.05),(.06,.07,2.12),WD,None,.008)
        box((s*.985,y,2.13),(.06,1.01,.08),WD,None,.008)
        if op:
            box((s*1.03,y,1.04),(.10,.88,2.06),BL,None,0);w=.86;an=op
            box((s*(.99-w/2*math.sin(an)),y+.43-w/2*math.cos(an),1.04),(.045,w,2.04),WD,None,.006,(0,0,s*an))
        else:box((s*.995,y,1.04),(.03,.86,2.04),WD,None,.006)
        if not op:
            for zz,hh in((.55,.62),(1.45,.85)):box((s*.975,y,zz),(.012,.56,hh),mat('w2',(.13,.072,.04),.4),None,.01)
            ball((s*.945,y-.34,1.02),(.028,.028,.028),BR,sub=3);box((s*.972,y,1.72),(.008,.13,.07),BR,None,.004)
    for i,y in enumerate((1.9,4.4,6.9,9.4)):
        for s in(-1,1):door(s,y,1.25 if ST and s==1 and i==1 else 0)
    box((0,L,1.35),(2.0,.05,2.7),WP,None,0);box((0,L-.04,1.05),(.95,.05,2.1),WD,None,.01);box((0,L-.08,2.35),(.42,.05,.16),mat('ex',(.1,.5,.2),.5,em=2.2,ec=(.15,1,.35)),None,.01)
    for y in(2.8,6.2,9.6,12):
        cyl((0,y,2.68),.13,.05,WH);dead=(y==6.2 and ST);
        if not dead:light('POINT',(0,y,2.52),22 if y!=9.6 else 9,(1,.92,.78),.10)
    box((.80,3.15,.36),(.32,.62,.72),WD,None,.01);lathe([(0,0),(.05,0),(.075,.10),(.04,.22),(.055,.26)],(.80,3.15,.72),WH)
    if ST:person(.74,4.30,0,2.02,mat('co',(.012,.012,.014),.9),mat('fa',(.62,.58,.52),.6),rot=-.45,arm=.3)
    cam((-.62,.10,2.42),(.24,7.0,.70),19)
def nursery():
    world((.05,.07,.12),.30);WP=mat('wp',(.42,.44,.46),.9,c2=(.36,.38,.42),cs=2);FL=mat('fl',(.20,.13,.08),.5,c2=(.14,.09,.055),cs=6);WH=mat('wh',(.62,.60,.56),.6);WD=mat('wd',(.22,.13,.07),.5,c2=(.15,.09,.05),cs=9);RD=mat('rd',(.45,.08,.07),.8);BL=mat('blk',(.006,.006,.007),.7)
    box((0,2,-.02),(5,6,.04),FL,None,0);box((0,4.6,1.4),(5,.05,2.8),WP,None,0);box((-2.2,2,1.4),(.05,6,2.8),WP,None,0);box((2.2,2,1.4),(.05,6,2.8),WP,None,0);box((0,4.56,.08),(5,.04,.16),WH,None,.01)
    for i in range(9):box((-2+i*.5,4.565,1.4),(.02,.01,2.6),mat('st',(.34,.36,.40),.9),None,0)
    mesh([(-1.3+1.25*math.cos(a),2.2+.85*math.sin(a),.006) for a in [2*math.pi*i/40 for i in range(40)]],[tuple(range(40))],mat('rug',(.30,.28,.34),1,bump=.6,sc_=200))
    box((0,2,2.82),(5,6,.04),WH,None,0)
    # window with bars of moonlight
    box((.95,4.55,1.65),(1.05,.06,1.25),WH,None,.01);box((.95,4.52,1.65),(.93,.03,1.13),mat('gl',(.1,.15,.25),.1,em=2.2,ec=(.42,.55,.85)),None,0);box((.95,4.50,1.65),(.04,.05,1.13),WH);box((.95,4.50,1.65),(.93,.05,.04),WH)
    for s in(-1,1):mesh([(.95+s*(.52+.035*i),4.44-.05*(i%2),z) for i in range(9) for z in(2.42,.35)],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(8)],mat('cu',(.30,.30,.36),.95),None,.01,smooth=True)
    # cot
    for x in(-1.95,-.75):
        for y in(3.35,4.2):box((x,y,.50),(.05,.05,1.0),WH)
    for y in(3.35,4.2):
        for z in(.32,.92):box((-1.35,y,z),(1.2,.035,.05),WH)
        for i in range(11):cyl((-1.90+i*.11,y,.62),.010,.60,WH,v=12)
    box((-1.35,3.78,.38),(1.16,.82,.12),WH,None,.04)
    # rocking chair, faces the wall (0) or the camera (1) with the doll on it
    P=bpy.data.objects.new('P',None);bpy.context.collection.objects.link(P);L=[]
    L.append(box((0,0,.42),(.50,.48,.04),WD))
    for s in(-1,1):
        L.append(tube([(s*.22,-.42+.84*i/12,.03+.10*((i/12-.5)*2)**2) for i in range(13)],.018,WD))
        for y in(-.20,.20):L.append(tube([(s*.22,y,.06),(s*.22,y,.42)],.016,WD))
        L.append(tube([(s*.22,.21,.42),(s*.23,.34,1.12)],.020,WD));L.append(tube([(s*.25,-.20,.42),(s*.26,-.20,.66)],.015,WD));L.append(tube([(s*.26,-.24,.67),(s*.25,.27,.70)],.020,WD))
    for z in(.62,.80,.98,1.10):L.append(tube([(-.23,.21+(z-.42)*.186,z),(0,.25+(z-.42)*.186,z),(.23,.21+(z-.42)*.186,z)],.018,WD))
    if ST:
        DR=mat('dr',(.50,.46,.42),.9);FA=mat('fa',(.72,.64,.56),.35)
        L+=[lathe([(0,.0),(.17,.0),(.14,.10),(.07,.28),(.05,.33),(0,.34)],(0,-.02,.44),DR),ball((0,-.03,.90),(.105,.105,.125),FA,sub=5),ball((0,.005,.935),(.120,.115,.120),BL,rough=.18,rs=5)]
        for s in(-1,1):L+=[ball((s*.040,-.128,.915),(.021,.012,.023),BL,sub=3),tube([(s*.05,-.03,.74),(s*.15,-.10,.60),(s*.17,-.16,.52)],.024,DR,r2=.016),tube([(s*.05,-.10,.46),(s*.06,-.26,.44),(s*.06,-.30,.24)],.028,FA,r2=.022)]
        L.append(tube([(-.030,-.128,.853),(0,-.134,.845),(.030,-.128,.853)],.004,BL))
    for o in L:o.parent=P
    P.location=(.20,2.45,0);P.rotation_euler=(-.10 if ST else .02,0,.18 if ST else math.pi+.5);P.scale=(1.18,)*3
    # toys
    for x,y,c in((-.55,1.5,RD),(-.40,1.62,WH),(-.50,1.52,None)):box((x,y,.06 if c else .18),(.12,.12,.12),c or WP,None,.01,(0,0,x*3))
    ball((1.3,1.7,.13),.13,RD);cyl((1.75,4.2,.45),.28,.9,WD);ball((1.72,4.15,1.02),(.13,.12,.14),mat('be',(.25,.16,.09),1,bump=.8,sc_=300),sub=4)
    light('AREA',(.95,4.35,1.7),60,(.55,.68,1),.9,(.3,1.6,0));light('POINT',(-1.9,1.0,2.4),9,(1,.8,.6),.1)
    cam((-1.15,-.55,2.45),(.10,2.95,.62),20)
def stairs():
    world((.02,.02,.025),.25);CO=mat('co',(.30,.30,.29),.9,c2=(.20,.20,.195),cs=3,bump=.3,sc_=30);WA=mat('wa',(.34,.35,.33),.9,c2=(.22,.23,.21),cs=2.5,bump=.2,sc_=25);IR=mat('ir',(.05,.05,.055),.4,.8);n=14;tr,rs=.29,.19
    for i in range(n):box((0,i*tr,-i*rs-.10),(1.9,tr+.01,.20),CO,None,.012);box((0,i*tr-tr/2+.012,-i*rs+.003),(1.88,.035,.012),IR,None,0)
    zb=-n*rs;yb=n*tr;box((0,yb+1.6,zb-.0),(1.9+1.2,3.6,.2),CO,None,0);box((0,-1.0,-.1),(1.9,1.8,.2),CO,None,0)
    for s in(-1,1):box((s*1.0,yb/2,.0),(.10,yb+3,6.4),WA,None,0);tube([(s*.86,-.6,.92),(s*.86,0,.92),(s*.86,yb,zb+.92),(s*.86,yb+.5,zb+.92)],.022,IR)
    for i in range(0,n,4):tube([(.86,i*tr,-i*rs),(.86,i*tr,-i*rs+.92)],.014,IR);tube([(-.86,i*tr,-i*rs),(-.86,i*tr,-i*rs+.92)],.014,IR)
    box((0,yb+3.3,zb+1.4),(3,.1,3.2),WA,None,0);box((0,yb+3.22,zb+1.06),(.95,.05,2.1),mat('dk',(.004,.004,.005),1),None,0)
    mesh([(-1,-.5,2.6),(1,-.5,2.6),(1,yb+3.3,zb+3.1),(-1,yb+3.3,zb+3.1)],[(0,1,2,3)],WA)
    light('POINT',(0,yb+1.2,zb+2.6),26,(1,.90,.72),.08);light('POINT',(0,-.2,2.2),10,(.8,.9,1),.1)
    k={0:None,1:(0,yb+1.0,zb+.1),2:(.05,8*tr,-8*rs),3:(-.02,3.0*tr,-3*rs)}[ST]
    if k:person(k[0],k[1],k[2],2.02,mat('coat',(.010,.010,.012),.9),mat('fa',(.66,.62,.56),.55),lean=.0,arm={1:0,2:.25,3:1}[ST])
    cam((.0,-1.15,1.95),(0,3.0,-1.05),20)
def desk():
    world((.02,.025,.035),.2);WA=mat('wa',(.20,.21,.22),.9,c2=(.15,.155,.165),cs=2);BK=mat('bk',(.016,.016,.018),.5);DK=mat('dk',(.17,.11,.07),.5);CH=mat('ch',(.03,.03,.034),.6,bump=.2);SH=mat('sh',(.10,.13,.20),.85,bump=.2,sc_=200);SK=mat('sk',(.52,.34,.24),.6);HR=mat('hr',(.030,.018,.012),.8,bump=1,sc_=120)
    box((0,1.5,-.02),(5,6,.04),mat('fl',(.09,.09,.095),.7),None,0);box((0,2.35,1.4),(5,.05,2.8),WA,None,0);box((0,1.85,.74),(2.2,.75,.04),DK,None,.01)
    for s in(-1,1):box((s*1.0,1.85,.36),(.05,.7,.72),DK)
    for i,(x,z) in enumerate(((-.37,1.62),(.37,1.62),(-.37,1.10),(.37,1.10))):box((x,2.05,z),(.70,.10,.49),BK,None,.02);box((x,1.996,z),(.63,.004,.42),mat('sc%d'%i,(.02,.02,.02),.2,em=.9,ec=(.62,.80,.72)),'s%d'%i,.006);light('AREA',(x,1.90,z),1.5,(.60,.85,.75),.45,(x*.4,.2,1.2))
    box((0,1.55,.775),(.46,.17,.02),BK,None,.006);cyl((.62,1.62,.81),.040,.10,mat('mu',(.55,.55,.52),.4));box((.86,1.60,.79),(.16,.22,.03),mat('pp',(.6,.6,.56),.8),None,.004,(0,0,.3))
    box((0,1.0,2.70),(5,5,.04),WA,None,0);light('POINT',(.9,-.2,2.45),16,(.75,.85,1),.25);light('POINT',(-1.5,1.2,2.4),7,(.9,.85,.7),.2)
    # the guard, from behind
    box((0,.62,.50),(.52,.50,.09),CH,None,.04);box((0,.36,.98),(.50,.08,.66),CH,None,.05,(.10,0,0));cyl((0,.62,.25),.035,.46,BK)
    if ST in(0,1):
        ball((0,.70,.98),(.225,.145,.33),SH,sub=5);ball((0,.72,1.24),(.255,.125,.105),SH,sub=5);cyl((0,.72,1.36),.058,.14,SK);ball((0,.74,1.52),(.092,.112,.130),SK,sub=5);ball((0,.725,1.545),(.103,.118,.126),HR,sub=5,rough=.10,rs=5)
        for s in(-1,1):ball((s*.098,.75,1.505),(.014,.026,.034),SK,sub=3);tube([(s*.235,.72,1.24),(s*.31,.88,1.00),(s*.20,1.30,.82)],.058,SH,r2=.040);ball((s*.17,1.40,.80),(.045,.07,.025),SK,sub=4)
        tube([(-.115,.74,1.52),(-.105,.72,1.63),(0,.71,1.675),(.105,.72,1.63),(.115,.74,1.52)],.011,BK)
    if ST==3:
        E=person(0,.78,-.42,2.05,mat('coat',(.010,.010,.012),.9),mat('fa',(.60,.56,.50),.55),rot=math.pi)
    light('POINT',(-1.4,-.5,2.4),1.2,(.7,.8,1),.2)
    if ST==1:
        # long fingers come in from both sides, close to the lens
        F=mat('fg',(.34,.31,.29),.6);light('POINT',(0,-.75,1.95),1.6,(.75,.85,1),.05)
        for s in(-1,1):
            for i in range(4):
                b=(s*(.50),-.52+.05*i,1.44+.105*i);tube([b,(s*(.34-.015*i),-.36+.03*i,1.475+.10*i),(s*(.225-.012*i),-.21+.02*i,1.46+.095*i),(s*(.150-.008*i),-.10+.02*i,1.415+.09*i)],.017,F,r2=.0065)
    cam((0,-.95,1.72),(0,1.6,1.33),24)

def COAT():return mat('co',(.010,.010,.012),.9),mat('fa',(.62,.58,.52),.6)
def garage():
    world((.02,.025,.03),.25);CO=mat('co',(.27,.27,.265),.85,c2=(.17,.17,.168),cs=1.3,bump=.2,sc_=20);YE=mat('ye',(.75,.55,.08),.6);RD=mat('rd',(.55,.08,.05),.6);GL=mat('gl',(.01,.012,.015),.05);TY=mat('ty',(.012,.012,.012),.8);WL=mat('wl',(.34,.35,.34),.9,c2=(.24,.25,.245),cs=2)
    box((0,9,-.05),(14,24,.1),CO,None,0);box((0,9,3.05),(14,24,.1),WL,None,0);box((0,20.5,1.5),(14,.1,3),WL,None,0)
    for s in(-1,1):box((s*7,9,1.5),(.1,24,3),WL,None,0)
    for x in(-2.7,2.7):
        for y in(3.2,8.2,13.2):box((x,y,1.5),(.55,.55,3),WL,None,.02);box((x,y,.55),(.57,.57,.30),YE,None,.01);box((x,y,.95),(.57,.57,.10),TY,None,.01)
    for y in range(8):
        for s in(-1,1):box((s*4.9,1+y*2.5,.004),(3.6,.09,.006),YE,None,0)
    for y in range(6):box((0,2.5+y*3,.004),(.12,1.3,.006),mat('wh',(.6,.6,.58),.6),None,0)
    def car(x,y,c,rot=0):
        E=bpy.data.objects.new('E',None);bpy.context.collection.objects.link(E);PA=mat('pa',c,.3,.3);L=[]
        def pr(P,w,m,tp=0):
            n=len(P);v=[(z*0+a*(w-tp*max(0,z-.95)),yy,z) for a in(-1,1) for yy,z in P];return mesh(v,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,None,0,.05,True)
        L+=[pr([(-2.1,.34),(-2.18,.62),(-2.10,.86),(-1.05,1.0),(1.55,1.02),(2.02,.95),(2.10,.60),(2.02,.34)],.86,PA),pr([(-1.12,.98),(-.42,1.46),(.95,1.48),(1.66,1.02)],.78,GL,.28),pr([(-.46,1.452),(-.36,1.505),(.90,1.52),(1.00,1.468)],.70,PA)]
        for a in(-.80,.80):
            for b in(-1.32,1.32):L.append(cyl((a,b,.33),.33,.22,TY,None,.03,(0,math.pi/2,0)))
            L.append(ball((a*.78,-2.13,.70),(.15,.05,.085),mat('hl',(.6,.6,.55),.2),sub=3))
        for o in L:o.parent=E
        E.location=(x,y,0);E.rotation_euler=(0,0,rot)
    car(-5.0,6.2,(.25,.04,.03),-math.pi/2);car(5.0,11.2,(.10,.14,.20),math.pi/2);car(-5.0,13.8,(.28,.28,.26),-math.pi/2)
    for y in(2.5,7.5,12.5,17.5):
        on=not ST or y in((2.5,12.5) if ST==1 else (12.5,));box((0,y,2.94),(.16,1.5,.06),mat('tb',(1,1,1),.5,em=6 if on else 0,ec=(.9,1,.95)),None,.01)
        if on:light('AREA',(0,y,2.88),42,(.9,1,.95),.9,(0,y,0))
    box((6.93,16,1.05),(.06,1,2.1),mat('dd',(.12,.12,.13),.5));box((0,20.42,2.5),(1.3,.05,.34),mat('ex',(.1,.5,.2),.5,em=2.2,ec=(.15,1,.35)))
    if ST==1:person(2.22,8.0,0,2.05,*COAT(),rot=-.3,arm=.2)
    if ST>=2:person(.35,5.3,0,2.05,*COAT(),rot=-.05,arm=.5)
    cam((-.9,-.9,2.62),(.25,8.0,.75),20)
def classroom():
    world((.03,.04,.06),.3);FL=mat('fl',(.24,.17,.10),.45,c2=(.18,.12,.07),cs=5);WL=mat('wl',(.42,.43,.38),.9,c2=(.34,.35,.31),cs=2);BD=mat('bd',(.015,.05,.035),.6,c2=(.022,.065,.047),cs=3);WD=mat('wd',(.36,.22,.11),.5);IR=mat('ir',(.09,.09,.10),.4,.7);WH=mat('wh',(.7,.7,.68),.6)
    box((0,4,-.03),(7,12,.06),FL,None,0);box((0,4,3.03),(7,12,.06),WL,None,0);box((0,8.0,1.5),(7,.06,3),WL,None,0)
    for s in(-1,1):box((s*3.4,4,1.5),(.06,12,3),WL,None,0)
    box((0,7.94,1.75),(3.9,.05,1.30),WD,None,.01);box((0,7.91,1.75),(3.75,.03,1.17),BD,None,0);box((0,7.84,1.06),(3.7,.10,.04),WD)
    CHK=mat('ck',(.75,.75,.72),.9,em=.15);text('SILENCE' if not ST else 'BEHIND YOU',(0,7.885,1.85),.42 if not ST else .46,CHK,(math.pi/2,0,0))
    box((1.7,6.6,.38),(1.5,.7,.76),WD,None,.01)
    def desk_(x,y,tr):
        box((x,y,.72),(.72,.46,.035),WD,None,.01);[tube([(x+a*.30,y+b*.17,.70),(x+a*.33,y+b*.20,0)],.014,IR) for a in(-1,1) for b in(-1,1)]
        d=1 if tr else -1;cy=y-.42 if not tr else y-.42;box((x,cy,.44),(.40,.38,.03),WD,None,.01);box((x,cy+d*.19,.74),(.40,.03,.28),WD,None,.01);[tube([(x+a*.17,cy+b*.16,.43),(x+a*.19,cy+b*.18,0)],.012,IR) for a in(-1,1) for b in(-1,1)];[tube([(x+a*.17,cy+d*.18,.44),(x+a*.17,cy+d*.19,.62)],.012,IR) for a in(-1,1)]
    for i in range(4):
        for j in range(4):desk_(-2.1+i*1.4,1.5+j*1.25,ST>=1)
    for i in range(3):box((3.34,2+i*2.1,1.75),(.05,1.4,1.5),mat('wn',(.05,.08,.15),.1,em=1.6,ec=(.35,.48,.85)),None,0);box((3.31,2+i*2.1,1.75),(.05,.05,1.5),WH);box((3.31,2+i*2.1,1.75),(.05,1.4,.05),WH)
    box((-2.4,7.93,1.05),(.95,.05,2.1),mat('dr',(.16,.09,.05),.5) if ST<2 else mat('bl',(0,0,0),1),None,.01);cyl((2.75,7.92,2.45),.17,.05,WH,None,.01,(math.pi/2,0,0))
    light('AREA',(3.1,4.2,1.9),46,(.45,.60,1),1.8,(-.5,4,.4));light('POINT',(-1.2,5.6,2.8),18,(1,.95,.82),.1);light('AREA',(0,-.4,2.9),14,(.8,.88,1),1.2,(0,4,.5))
    if ST>=2:person(-.35,6.7,0,2.08,*COAT(),rot=.12,arm=.3)
    cam((-1.7,-.65,2.70),(.15,4.9,.72),19)
def laundry():
    world((.03,.035,.04),.3);TL=mat('tl',(.46,.50,.50),.35,c2=(.38,.42,.42),cs=3);FL=mat('fl',(.26,.28,.28),.30,c2=(.19,.21,.21),cs=2);WH=mat('wh',(.62,.63,.62),.35);CH=mat('ch',(.6,.6,.62),.2,1);GL=mat('gl',(.012,.016,.02),.05);BK=mat('bk',(.0,.0,.0),1);WD=mat('wd',(.30,.19,.10),.6)
    box((0,4,-.03),(4.4,11,.06),FL,None,0);box((0,4,2.73),(4.4,11,.06),WH,None,0);box((0,8.6,1.35),(4.4,.06,2.7),TL,None,0)
    for s in(-1,1):box((s*2.15,4,1.35),(.06,11,2.7),TL,None,0)
    op={0:None,1:3,2:3}[min(ST,2)]
    for i in range(6):
        y=1.35+i*1.02
        for z in(.55,1.55):
            box((-1.80,y,z),(.72,.94,.97),WH,None,.02);tube([(-1.425,y+.29*math.cos(a),z-.03+.29*math.sin(a)) for a in [2*math.pi*k/32 for k in range(32)]],.030,CH,cyc=True)
            if op==i and z<1:
                cyl((-1.44,y,z-.03),.27,.05,BK,None,0,(0,math.pi/2,0));tube([(-1.40+.29*(1-math.cos(1.9))*0+.30+.30*math.cos(a)*.9,y+.42+.0*a,z-.03+.29*math.sin(a)) for a in [2*math.pi*k/32 for k in range(32)]],.030,CH,cyc=True)
                if ST==1:E=mat('ey',(1,1,.9),.3,em=8,ec=(.95,1,.85));[ball((-1.38,y+a*.050,z+.02),(.008,.012,.012),E,sub=2) for a in(-1,1)];F=mat('fg',(.50,.46,.41),.6);[tube([(-1.44,y-.12+.055*k,z-.24),(-1.36,y-.12+.055*k,z-.27),(-1.33,y-.12+.057*k,z-.40)],.013,F,r2=.007) for k in range(4)]
            else:cyl((-1.435,y,z-.03),.265,.03,GL,None,.004,(0,math.pi/2,0))
            box((-1.43,y-.30,z+.39),(.02,.16,.06),mat('di',(.1,.3,.2),.3,em=1.2 if (i+int(z))%3 else .1,ec=(.3,1,.6)));cyl((-1.42,y+.28,z+.39),.045,.03,CH,None,.004,(0,math.pi/2,0))
    box((1.45,3.6,.45),(.55,4.4,.06),WD,None,.01);[box((1.45,y,.21),(.45,.07,.42),CH) for y in(1.8,3.6,5.4)];lathe([(0,0),(.22,0),(.30,.36),(.31,.38),(.27,.36),(.19,.03),(0,.03)],(1.42,2.6,.48),mat('bs',(.20,.35,.55),.7));ball((1.42,2.6,.80),(.22,.20,.12),mat('cl',(.55,.52,.48),.95),sub=4,rough=.5)
    box((.75,8.55,1.05),(.95,.05,2.1),mat('dr',(.22,.24,.26),.5) if ST<2 else BK,None,.01)
    for y in(1.8,5.0,7.6):
        on=not(ST>=2 and y<3);box((.2,y,2.68),(.18,1.3,.05),mat('tb',(1,1,1),.5,em=6 if on else 0,ec=(.9,1,.97)),None,.01)
        if on:light('AREA',(.2,y,2.62),17,(.9,1,.97),.8,(.2,y,0))
    if ST>=2:person(.30,4.3,0,2.02,*COAT(),rot=-.12,arm=.7)
    cam((1.45,-.75,2.42),(-.25,4.6,.80),19)
def shop():
    world((.03,.035,.045),.3);FL=mat('fl',(.34,.33,.31),.22,c2=(.26,.25,.235),cs=1.5);WL=mat('wl',(.36,.34,.33),.9);PL=mat('pl',(.72,.68,.62),.45);WD=mat('wd',(.25,.15,.08),.5);IR=mat('ir',(.06,.06,.065),.35,.8)
    box((0,5,-.03),(8,13,.06),FL,None,0);box((0,5,3.03),(8,13,.06),WL,None,0);box((0,10.3,1.5),(8,.06,3),WL,None,0);[box((s*3.9,5,1.5),(.06,13,3),WL,None,0) for s in(-1,1)]
    def dummy(x,y,rot,c,arm=.2,tilt=0,eyes=False):
        E=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(E);CL=mat('cl',c,.9,bump=.2,sc_=200);L=[lathe([(0,.86),(.17,.86),(.20,1.02),(.155,1.20),(.185,1.40),(.17,1.50),(.06,1.56),(.05,1.64),(0,1.65)],(0,0,0),CL,n=32),lathe([(0,.40),(.27,.40),(.20,.80),(.165,.95),(0,.96)],(0,0,0),CL,n=32)]
        for s in(-1,1):L+=[tube([(s*.09,0,.9),(s*.10,-.01,.48),(s*.10,.02,.06)],.062,PL,r2=.038),ball((s*.10,-.05,.04),(.045,.11,.035),PL,sub=3),tube([(s*.19,0,1.45),(s*(.25+.10*arm),-.02,1.18),(s*(.24+.05*arm),-.10-.22*arm,.96+.18*arm)],.042,PL,r2=.026)]
        H_=bpy.data.objects.new('h',None);bpy.context.collection.objects.link(H_);H_.parent=E;H_.location=(0,0,1.62);H_.rotation_euler=(0,tilt,0);q=[ball((0,0,.14),(.085,.105,.125),PL,sub=5),ball((0,-.10,.12),(.014,.022,.020),PL,sub=3),cyl((0,0,.02),.040,.12,PL)]
        if eyes:EM=mat('ey',(1,1,.9),.3,em=7,ec=(.95,1,.85));q+=[ball((a*.034,-.100,.165),(.009,.006,.009),EM,sub=2) for a in(-1,1)]
        for o in q:o.parent=H_
        for o in L:o.parent=E
        E.location=(x,y,.12);E.rotation_euler=(0,0,rot);cyl((x,y,.06),.42,.12,WD,None,.01)
    tn=ST>=1;P=[(-1.35,4.6,(.45,.10,.09)),(0,5.6,(.12,.22,.40)),(1.35,4.6,(.40,.36,.12))]
    for i,(x,y,c) in enumerate(P):
        if ST>=2 and i==1:cyl((x,y,.06),.42,.12,WD,None,.01);continue
        dummy(x,y,(math.pi+.25*(i-1)) if not tn else -.10*(i-1)*2,c,.2 if not tn else .5,0 if not tn else (.35,-.5,.3)[i],ST>=2)
    if ST>=2:
        dummy(.05,1.75,0,P[1][2],1.2,.55,True)
    for s in(-1,1):
        tube([(s*2.9,2.0,1.55),(s*2.9,6.2,1.55)],.02,IR);[tube([(s*2.9,y,0),(s*2.9,y,1.55)],.02,IR) for y in(2.0,6.2)]
        for i in range(24):y=2.15+i*.17;c=((.4,.1,.1),(.1,.2,.35),(.35,.33,.3),(.08,.08,.09),(.3,.25,.1))[(i*7+(s>0))%5];box((s*2.9,y,1.08),(.46,.05,.84),mat('g%d'%i,c,.95),None,.02,(0,0,R.uniform(-.1,.1)))
    box((0,9.2,.5),(2.6,.6,1.0),WD,None,.01);box((.7,9.1,1.12),(.36,.30,.24),IR);box((0,10.24,2.2),(2.2,.05,.5),mat('sg',(.5,.1,.1),.5,em=1.2,ec=(1,.25,.2)));text('CLOSED',(0,10.20,2.2),.36,mat('tx',(1,1,1),.5,em=3),(math.pi/2,0,0))
    light('POINT',(0,3.4,2.85),34,(1,.94,.84),.12);light('POINT',(0,8.2,2.8),22,(1,.94,.84),.12);light('AREA',(0,-.6,2.9),10,(.8,.9,1),1.2,(0,4,.5))
    cam((-.9,-1.05,2.62),(.06,4.6,.88),20)
def playground():
    world((.06,.08,.14),.45);GR=mat('gr',(.05,.075,.035),.95,c2=(.085,.075,.04),cs=2,bump=.6,sc_=25);SA=mat('sa',(.36,.30,.22),.95,bump=.4,sc_=50);IR=mat('ir',(.30,.08,.06),.4,.4);CH=mat('ch',(.4,.4,.42),.3,1);WD=mat('wd',(.30,.19,.10),.7);LF=mat('lf',(.018,.045,.022),.9)
    grid(-30,30,-2,50,60,60,lambda x,y:.08*noise.noise(Vector((x*.3,y*.3,0)))+max(0,y-14)*.03,GR);mesh([(2.9*math.cos(a),5.2+2.5*math.sin(a),.10) for a in [2*math.pi*i/40 for i in range(40)]],[tuple(range(40))],SA)
    for s in(-1,1):
        for b in(-1,1):tube([(s*1.75,5.2,2.45),(s*2.0,5.2+b*1.0,.05)],.045,IR)
    tube([(-1.8,5.2,2.45),(1.8,5.2,2.45)],.05,IR);sw={0:(0,0),1:(0,.34),2:(-.1,.1)}[min(ST,2)]
    for i,x in enumerate((-.75,.75)):
        q=sw[i];y=5.2+2.0*math.sin(q);z=2.42-1.95*math.cos(q);[tube([(x+a*.22,5.2,2.42),(x+a*.22,y,z)],.010,CH) for a in(-1,1)];box((x,y,z),(.50,.20,.04),WD,None,.01,(q,0,0))
    if ST==1:E=person(.75,5.55,-.42,1.75,*COAT(),rot=.05,arm=.1)
    # slide and a round-about, trees, fence, lamp
    box((-3.7,8.6,1.6),(1.1,1.1,.1),WD);[tube([(-3.7+a*.5,8.6+b*.5,0),(-3.7+a*.5,8.6+b*.5,2.5)],.05,IR) for a in(-1,1) for b in(-1,1)];mesh([(-4.1,8.05,1.62),(-3.3,8.05,1.62),(-3.3,5.9,.25),(-4.1,5.9,.25)],[(0,1,2,3)],CH,None,.05);cyl((3.6,8.4,.30),1.15,.10,IR,None,.02);[tube([(3.6+1.05*math.cos(a),8.4+1.05*math.sin(a),.35),(3.6+.6*math.cos(a),8.4+.6*math.sin(a),1.05),(3.6,8.4,1.05)],.03,CH) for a in(.3,1.9,3.5,5.1)]
    for i in range(26):x=-14+i*1.12;box((x,13.5,.65),(.09,.05,1.3),WD)
    for z in(.35,1.0):box((0,13.55,z),(29,.04,.09),WD)
    R.seed(5)
    for i in range(30):x=R.uniform(-24,24);y=R.uniform(16,32);pine(x,y,.2,R.uniform(6,11),LF,WD)
    tube([(2.7,10.6,0),(2.7,10.6,4.0),(2.3,10.3,4.25)],.05,CH);box((2.2,10.2,4.2),(.30,.42,.10),mat('la',(1,.9,.7),.4,em=0 if ST>=2 else 20,ec=(1,.82,.55)))
    if ST<2:
        l=bpy.data.lights.new('s','SPOT');l.energy=900;l.color=(1,.85,.62);l.spot_size=2.0;l.spot_blend=.6;l.shadow_soft_size=.05;o=bpy.data.objects.new('s',l);bpy.context.collection.objects.link(o);o.location=(2.2,10.2,4.1);o.rotation_euler=(Vector((.2,5,0))-o.location).to_track_quat('-Z','Y').to_euler()
    light('SUN',(-8,20,16),1.6 if ST<2 else 2.4,(.5,.64,1),.05,(0,4,0));light('AREA',(0,-1.5,4),60 if ST<2 else 90,(.55,.68,1),3,(0,4,0))
    if ST>=2:person(.35,2.6,.05,2.05,*COAT(),rot=0,arm=.9)
    cam((-.6,-1.6,2.75),(.10,5.4,.85),21)
def ward():
    world((.03,.04,.045),.3);FL=mat('fl',(.26,.31,.30),.25,c2=(.20,.245,.24),cs=2);WL=mat('wl',(.42,.48,.46),.9,c2=(.34,.40,.385),cs=2);SH=mat('sh',(.66,.68,.68),.95,bump=.4,sc_=50);IR=mat('ir',(.5,.5,.52),.3,.9);CU=mat('cu',(.30,.42,.42),.95)
    box((0,5,-.03),(5.4,13,.06),FL,None,0);box((0,5,2.83),(5.4,13,.06),WL,None,0);box((0,10.4,1.4),(5.4,.06,2.8),WL,None,0);[box((s*2.65,5,1.4),(.06,13,2.8),WL,None,0) for s in(-1,1)]
    def bed(s,y,who):
        x=s*1.65;box((x,y,.55),(1.9,.92,.16),SH,None,.05);box((x,y,.40),(1.95,.95,.06),IR);[tube([(x+a*.9,y+b*.42,.4),(x+a*.9,y+b*.42,0)],.02,IR) for a in(-1,1) for b in(-1,1)];tube([(s*2.55,y-.42,.4),(s*2.55,y-.42,1.05),(s*2.55,y+.42,1.05),(s*2.55,y+.42,.4)],.022,IR);box((s*2.25,y,.69),(.42,.62,.13),SH,None,.05)
        if who=='lie':ball((x-.0,y,.70),(.72,.27,.15),SH,sub=4,rough=.18);ball((s*2.22,y,.82),(.13,.12,.13),SH,sub=4)
        if who=='sit':lathe([(0,0),(.40,0),(.30,.35),(.22,.70),(.17,.82),(.145,.95),(.10,1.08),(0,1.12)],(s*2.05,y,.60),SH,n=28)
        tube([(s*2.35,y+.62,0),(s*2.35,y+.62,1.9)],.014,IR);box((s*2.35,y+.62,1.82),(.12,.05,.22),mat('iv',(.6,.65,.65),.2))
    B=[(-1,2.7),(1,2.7),(-1,5.3),(1,5.3),(-1,7.9),(1,7.9)]
    for i,(s,y) in enumerate(B):bed(s,y,('sit' if (ST==1 and i==3) or (ST>=2) else 'lie') if i in(0,3,4,1) else (None if ST<2 else 'sit'))
    for s in(-1,1):
        for y in(4.0,6.6,9.2):
            tube([(s*2.6,y,2.35),(s*.85,y,2.35)],.014,IR);mesh([(s*(2.55-.16*i),y+.045*(i%2),z) for i in range(6) for z in(2.33,.45)],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(5)],CU,None,.01,smooth=True)
    for s in(-1,1):box((s*.48,10.35,1.05),(.93,.05,2.1),mat('dr',(.30,.34,.34),.5),None,.01);box((s*.48,10.31,1.5),(.34,.03,.5),mat('dw',(.05,.06,.08),.1,em=.8,ec=(.5,.7,.8)))
    for y in(1.8,5.2,8.6):
        on=not(ST>=2 and y==1.8);box((0,y,2.78),(.34,1.2,.05),mat('tb',(1,1,1),.5,em=(5 if on else 0)*(1 if y!=5.2 else .4),ec=(.88,1,.98)),None,.01)
        if on:light('AREA',(0,y,2.72),20 if y!=5.2 else 8,(.88,1,.98),.8,(0,y,0))
    if ST>=3:person(0,4.4,0,2.05,*COAT(),rot=0,arm=.6)
    cam((-.55,-1.0,2.45),(.10,5.2,.60),19.5)
def bedroom2():
    world((.04,.055,.10),.3);WP=mat('wp',(.30,.33,.40),.9,c2=(.25,.28,.35),cs=2);FL=mat('fl',(.20,.13,.08),.5,c2=(.14,.09,.055),cs=6);WD=mat('wd',(.32,.19,.10),.5,c2=(.22,.13,.07),cs=8);SH=mat('sh',(.24,.30,.48),.95,bump=.4,sc_=60);WH=mat('wh',(.62,.60,.56),.6);BL=mat('blk',(.0,.0,.0),1);SK=mat('sk',(.62,.44,.33),.6);HR=mat('hr',(.05,.03,.02),.8,bump=1,sc_=100)
    box((0,2,-.02),(5,7,.04),FL,None,0);box((0,4.9,1.4),(5,.05,2.8),WP,None,0);box((0,2,2.82),(5,7,.04),WH,None,0);[box((s*2.2,2,1.4),(.05,7,2.8),WP,None,0) for s in(-1,1)]
    # bed with a sleeping child, its head to the wall
    bx=.55;box((bx,3.35,.42),(1.30,2.25,.10),WD,None,.02);[box((bx+a*.58,3.35+b*1.05,.21),(.09,.09,.42),WD) for a in(-1,1) for b in(-1,1)];box((bx,4.50,.80),(1.36,.08,.95),WD,None,.02);box((bx,3.35,.57),(1.20,2.15,.20),WH,None,.06);box((bx,3.05,.67),(1.28,1.60,.12),SH,None,.055);ball((bx,3.20,.74),(.30,.75,.14),SH,sub=4,rough=.12);box((bx,4.18,.74),(.75,.40,.14),WH,None,.06)
    if ST<3:ball((bx,4.12,.90),(.125,.135,.115),SK,sub=4);ball((bx,4.18,.93),(.135,.13,.12),HR,sub=4,rough=.12,rs=4)
    if ST==1:
        E=mat('ey',(1,1,.9),.3,em=8,ec=(.95,1,.85));[ball((bx-.10+a*.055,2.30,.19),(.013,.008,.013),E,sub=2) for a in(-1,1)];F=mat('fg',(.50,.46,.41),.6);[tube([(bx-.42+.06*k,2.42,.05),(bx-.43+.062*k,2.18,.055),(bx-.45+.066*k,1.98,.012)],.014,F,r2=.007) for k in range(4)]
    if ST==2:person(bx-1.0,3.7,0,2.25,*COAT(),rot=.75,lean=0,arm=.9)
    if ST==3:person(bx-.05,1.9,0,2.0,*COAT(),rot=-.05,arm=.6)
    box((-1.65,4.55,1.05),(.95,.62,2.1),WD,None,.02);op=ST>=1;box((-1.88,4.22,1.05),(.44,.03,1.98),mat('w2',(.26,.15,.08),.5),None,.01)
    if op:box((-1.42,4.235,1.05),(.42,.02,1.94),BL);box((-1.20,4.02,1.05),(.03,.44,1.98),mat('w3',(.26,.15,.08),.5),None,.01)
    else:box((-1.42,4.22,1.05),(.44,.03,1.98),mat('w4',(.26,.15,.08),.5),None,.01)
    box((1.75,4.3,.30),(.50,.50,.60),WD,None,.01);lathe([(0,0),(.06,0),(.02,.03),(.02,.20),(.10,.20),(.075,.36),(0,.36)],(1.75,4.3,.60),mat('lp',(.9,.7,.4),.6,em=2.2 if ST<2 else 0,ec=(1,.65,.3)))
    mesh([(-.4+.8*math.cos(a),1.9+.6*math.sin(a),.006) for a in [2*math.pi*i/40 for i in range(40)]],[tuple(range(40))],mat('rug',(.40,.32,.24),1,bump=.6,sc_=200));ball((-1.1,1.8,.14),.13,mat('rd',(.45,.08,.07),.8));ball((-.55,3.2,.17),(.15,.13,.17),mat('be',(.25,.16,.09),1,bump=.8,sc_=300),sub=4);ball((-.55,3.15,.42),(.11,.10,.11),mat('be2',(.25,.16,.09),1,bump=.8,sc_=300),sub=4)
    box((-1.0+1.0,4.86,1.75),(.0,.0,.0),WH);light('AREA',(-2.0,.6,2.2),24,(.50,.62,1),1.0,(.3,3.2,.4))
    if ST<2:light('POINT',(1.75,4.1,1.05),7,(1,.65,.32),.08)
    light('AREA',(.2,-.6,2.6),16,(.6,.72,1),1.2,(.2,3,.5));cam((-1.25,-.65,2.42),(.22,3.3,.62),20)
def lift():
    world((.025,.028,.034),.3);WL=mat('wl',(.40,.37,.32),.85,c2=(.32,.295,.255),cs=2);FL=mat('fl',(.20,.19,.18),.22,c2=(.13,.125,.12),cs=2.5);WD=mat('wd',(.17,.10,.055),.45,c2=(.12,.07,.04),cs=8);ST_=mat('se',(.42,.43,.45),.34,.85);BR=mat('br',(.50,.40,.20),.3,.9);BK=mat('bk',(.0,.0,.0),1);GR=mat('gr',(.05,.11,.05),.9);yw=6.2
    box((0,2.5,-.03),(4.4,9,.06),FL,None,0);box((0,2.5,2.93),(4.4,9,.06),WL,None,0);[box((s*2.1,2.5,1.45),(.06,9,2.9),WL,None,0) for s in(-1,1)];[box((s*2.06,2.5,.5),(.03,9,1.0),WD,None,.004) for s in(-1,1)]
    # the wall with the hole of the elevator, the cabin behind it
    [box((s*1.40,yw,1.45),(1.42,.10,2.9),WL,None,0) for s in(-1,1)];box((0,yw,2.58),(1.38,.10,.66),WL,None,0);[box((s*.75,yw-.07,1.14),(.11,.08,2.28),BR,None,.01) for s in(-1,1)];box((0,yw-.07,2.30),(1.61,.08,.12),BR,None,.01)
    CB=mat('cb',(.30,.27,.24),.5) if ST>=2 else BK;box((0,yw+1.55,1.15),(1.7,.05,2.4),CB,None,0);[box((s*.80,yw+.82,1.15),(.05,1.5,2.4),CB,None,0) for s in(-1,1)];box((0,yw+.82,2.34),(1.7,1.5,.05),CB,None,0);box((0,yw+.82,-.0),(1.6,1.5,.03),CB,None,0)
    op={0:0,1:.24,2:.62,3:.62}[ST];[box((s*(.35+op),yw+.09,1.12),(.69,.04,2.24),ST_,None,.004) for s in(-1,1)]
    if ST==1:
        E=mat('ey',(1,1,.9),.3,em=9,ec=(.95,1,.85));[ball((.02+a*.045,yw+.25,1.74+a*.012),(.015,.008,.015),E,sub=2) for a in(-1,1)];F=mat('fg',(.60,.56,.50),.6);[tube([(.40,yw+.05,1.22+.075*k),(.25,yw+.03,1.24+.078*k),(.215,yw+.09,1.235+.078*k)],.017,F,r2=.010) for k in range(4)];[tube([(.44,yw+.055,1.20+.075*k),(.62,yw+.05,1.13+.055*k)],.017,F,r2=.02) for k in range(0)]
    # floor number, call button, plants, bench
    box((0,yw-.08,2.62),(.52,.06,.30),mat('nb',(.01,.01,.01),.4),None,.01);text('1' if ST==0 else '-4',(0,yw-.125,2.62),.26,mat('nr',(1,.2,.1),.5,em=5,ec=(1,.45,.30)),(math.pi/2,0,0));box((1.05,yw-.07,1.15),(.13,.03,.24),BR,None,.004);ball((1.05,yw-.10,1.15),(.028,.02,.028),mat('bt',(1,.7,.3),.4,em=0 if ST==0 else 8,ec=(1,.8,.5)),sub=3)
    for s in(-1,1):
        lathe([(0,0),(.16,0),(.21,.40),(.18,.41),(0,.36)],(s*1.55,5.55,0),BR)
        for k in range(16):a=k*2.4;q=.18+.02*k;tube([(s*1.55,5.55,.36),(s*1.55+q*.5*math.cos(a),5.55+q*.5*math.sin(a),.80+.02*k),(s*1.55+q*math.cos(a),5.55+q*math.sin(a),.95+.012*k)],.020,GR,r2=.004)
    box((-1.78,3.3,.42),(.46,1.5,.10),mat('sf',(.28,.06,.06),.8),None,.04);[box((-1.78,y,.19),(.40,.06,.38),WD) for y in(2.7,3.9)];box((0,3.6,.006),(1.5,4.2,.012),mat('ru',(.24,.05,.05),.95,c2=(.17,.035,.035),cs=7,bump=.3),None,0)
    for y in(1.6,4.6):
        on=not(ST>=3 or (ST==2 and y==1.6));cyl((0,y,2.88),.17,.05,mat('lm',(1,1,.95),.5,em=5 if on else 0),None,.01)
        if on:light('POINT',(0,y,2.72),26,(1,.93,.80),.12)
    if ST>=2:light('AREA',(0,yw+.8,2.28),20 if ST==2 else 34,(.95,1,.95),.8,(0,yw+.8,0))
    if ST==3:light('AREA',(-.6,-.4,2.8),13,(.7,.85,1),1.0,(.1,3,1))
    if ST==2:person(.02,yw+.55,0,2.02,*COAT(),rot=.05,arm=.2)
    if ST==3:person(.12,3.0,0,2.05,*COAT(),rot=-.05,arm=.8)
    cam((-.70,.05,2.45),(.10,5.4,1.0),20)
def museum():
    'a gallery: the big painting at the end shows a tall man (0), the frame is empty (1), he stands in the room (2), close (3)'
    world((.026,.03,.036),.3);WL=mat('wl',(.34,.33,.31),.9,c2=(.28,.27,.255),cs=1.5);FL=mat('fl',(.24,.15,.08),.28,c2=(.17,.105,.055),cs=4);WD=mat('wd',(.15,.085,.045),.45);GO=mat('go',(.55,.40,.14),.35,.8,bump=.3,sc_=40);PL=mat('pl',(.70,.68,.64),.6);WH=mat('wh',(.50,.50,.48),.8);RO=mat('ro',(.35,.04,.05),.8);yw=6.4
    box((0,2.7,-.03),(5.0,9,.06),FL,None,0);box((0,2.7,3.43),(5.0,9,.06),WH,None,0);[box((s*2.45,2.7,1.7),(.06,9,3.4),WL,None,0) for s in(-1,1)];[box((s*2.41,2.7,.09),(.03,9,.18),WD,None,.004) for s in(-1,1)]
    # the end wall with a deep frame, the painted land behind it
    a,z0,z1=.66,.62,2.62;[box((s*(a+(2.5-a)/2),yw,1.7),(2.5-a,.10,3.4),WL,None,0) for s in(-1,1)];box((0,yw,z0/2),(2*a,.10,z0),WL,None,0);box((0,yw,(3.4+z1)/2),(2*a,.10,3.4-z1),WL,None,0)
    [box((s*(a+.07),yw-.08,(z0+z1)/2),(.17,.12,z1-z0+.30),GO,None,.03) for s in(-1,1)];[box((0,yw-.08,z),(2*a+.30,.12,.17),GO,None,.03) for z in(z0-.07,z1+.07)]
    box((0,yw+.75,(z0+z1)/2),(2.2,.03,2.8),mat('sky',(.30,.33,.34),.95,em=.55,ec=(.55,.62,.60),c2=(.20,.23,.25),cs=2.2),None,0);ball((-.36,yw+.70,2.28),(.13,.01,.13),mat('mo',(.8,.8,.7),.9,em=2.2,ec=(.9,.95,.85)),sub=4)
    HI=mat('hi',(.10,.12,.10),.95,c2=(.06,.075,.06),cs=5);[ball((x,yw+y,z),(r,.05,h),HI,sub=4,rough=.1) for x,y,z,r,h in((-.75,.62,.62,.85,.62),(.75,.55,.60,.80,.46))];box((0,yw+.40,z0-.03),(1.6,.75,.06),HI,None,0)
    box((0,yw-.09,.36),(.44,.03,.13),GO,None,.004)
    if ST==0:person(.05,yw+.28,z0,1.83,*COAT(),rot=.04,arm=.05)
    light('AREA',(0,yw-.75,3.25),16,(1,.93,.80),.4,(0,yw+.3,1.6));light('POINT',(.35,yw+.15,2.55),3,(1,.95,.85),.1)
    # small paintings and white heads at both sides
    for s in(-1,1):
        for i,y in enumerate((1.5,3.2,4.9)):
            box((s*2.40,y,1.75),(.06,.92,.74+.24*(i%2)),GO,None,.02);box((s*2.365,y,1.75),(.02,.76,.58+.24*(i%2)),mat('p%d'%i,((.10,.16,.20),(.24,.14,.08),(.10,.14,.08))[(i+(s>0))%3],.7,c2=((.30,.32,.28),(.10,.07,.05),(.34,.30,.18))[(i+(s>0))%3],cs=3.5),None,0)
        for y in(2.4,4.1):
            box((s*2.02,y,.52),(.40,.40,1.04),WH,None,.01);lathe([(0,0),(.12,0),(.09,.05),(.16,.14),(.19,.24),(.07,.33),(.058,.42),(0,.43)],(s*2.02,y,1.04),PL,n=32);ball((s*2.02,y,1.57),(.092,.108,.135),PL,sub=5,rough=.05);ball((s*1.93,y,1.56),(.022,.018,.024),PL,sub=3)
    P=[(-1.15,5.35),(-.40,5.35),(.40,5.35),(1.15,5.35)]
    for x,y in P:cyl((x,y,.02),.15,.04,GO,None,.01);cyl((x,y,.47),.022,.90,GO);ball((x,y,.95),.04,GO,sub=3)
    for i,((x,y),(u,v)) in enumerate(zip(P,P[1:])):
        if ST>=2 and i==1:tube([(x,y,.86),(x+.05,y-.05,.40),(x+.12,y-.25,.03),(x+.5,y-.5,.03)],.022,RO);continue
        tube([(x+(u-x)*k/10,y,.86-.20*(1-((k/10-.5)*2)**2)) for k in range(11)],.022,RO)
    box((-1.0,2.7,.42),(.50,1.5,.09),mat('sf',(.05,.05,.055),.6),None,.03);[box((-1.0,y,.19),(.40,.07,.38),WD) for y in(2.1,3.3)]
    for y in(1.4,4.0):
        on=ST<2 or (ST==2 and y>2);cyl((0,y,3.37),.17,.06,mat('lm',(1,1,.95),.5,em=5 if on else 0),None,.01)
        if on:light('POINT',(0,y,3.2),30 if y>2 else 24,(1,.94,.82),.12)
    if ST>=2:light('AREA',(-.6,-.4,3.1),12,(.7,.85,1),1.0,(.1,3,1))
    if ST==2:person(.30,4.4,0,2.08,*COAT(),rot=-.05,arm=.3)
    if ST==3:person(.16,2.65,0,2.08,*COAT(),rot=-.05,arm=.8)
    cam((-.62,-.75,2.52),(.10,5.0,1.10),20)
def station():
    'an underground platform: 0 the track is empty, 1 a dark train stands there with one door open, 2 the shape in the door, 3 on the platform, lamps off, close'
    world((.022,.027,.032),.3);TL=mat('tl',(.44,.47,.46),.35,c2=(.36,.39,.38),cs=2);FL=mat('fl',(.27,.27,.26),.35,c2=(.19,.19,.185),cs=2);YE=mat('ye',(.75,.55,.08),.6);DK=mat('dk',(.035,.035,.037),.95,bump=.5,sc_=30);IR=mat('ir',(.35,.35,.36),.3,.9);WD=mat('wd',(.26,.16,.08),.5);CE=mat('ce',(.34,.35,.34),.9);GN=mat('gn',(.06,.20,.16),.5);BK=mat('bk',(.008,.008,.009),.6);e=.95
    box((-1.35,8,-.5),(4.6,22,1.0),FL,None,0);box((e-.28,8,.004),(.22,22,.008),YE,None,0);box((-3.1,8,1.6),(.06,22,3.3),TL,None,0);box((1,8,3.22),(9,22,.06),CE,None,0);box((1,17.5,1.1),(9,.06,4.4),BK,None,0)
    box((2.6,8,-1.04),(3.4,22,.08),DK,None,0);box((4.3,8,1.1),(.06,22,4.4),TL,None,0);box((4.25,8,.55),(.03,22,.16),GN,None,0);[box((x,8,-.86),(.08,22,.16),IR,None,0) for x in(1.85,3.25)];[box((2.55,-2+i*.7,-.97),(2.3,.24,.10),WD,None,0) for i in range(27)]
    for i,y in enumerate((3.6,7.0,10.4)):box((4.24,y,1.75),(.05,1.9,1.15),IR,None,.01);box((4.21,y,1.75),(.03,1.76,1.02),mat('p%d'%i,((.45,.30,.12),(.12,.24,.40),(.38,.10,.09))[i],.7,c2=((.16,.20,.30),(.50,.45,.32),(.50,.44,.30))[i],cs=1.6),None,0)
    for y in(4.6,8.6,12.6):box((-1.55,y,1.6),(.42,.42,3.3),TL,None,.02);box((-1.55,y,.10),(.46,.46,.20),GN,None,.01)
    box((-2.55,3.0,.45),(.50,1.7,.07),WD,None,.02);[box((-2.55,y,.21),(.42,.07,.42),IR) for y in(2.4,3.6)]
    # the board over the platform
    [tube([(x,5.2,2.60),(x,5.2,3.2)],.014,IR) for x in(-.75,.25)];box((-.25,5.2,2.42),(1.40,.12,.40),BK,None,.01);text('NO TRAIN' if ST==0 else 'GET IN',(-.25,5.13,2.42),.235,mat('bt',(1,.6,.2),.5,em=5,ec=(1,.75,.40)),(math.pi/2,0,0))
    if ST:
        PA=mat('pa',(.30,.31,.30),.45,.3,c2=(.20,.20,.19),cs=2.5);GL=mat('gl',(.008,.010,.012),.08);IN=mat('in',(.42,.42,.37),.7);x0,x1=1.06,3.55;d0,d1=3.75,5.15;zt=2.62
        def side(a,b):
            y=(a+b)/2;l=b-a;box((x0,y,zt/2-.10),(.06,l,zt+.1),PA,None,0);box((x0-.035,y,.62),(.012,l,.16),GN,None,0)
            k=max(1,int(l/1.5))
            for i in range(k):q=a+l*(i+.5)/k;box((x0-.034,q,1.55),(.02,min(1.05,l*.8),.74),GL,None,.01)
        side(-2,d0);side(d1,15);box((x0,(d0+d1)/2,zt-.20),(.06,d1-d0,.45),PA,None,0);box(((x0+x1)/2,6.5,zt+.06),(x1-x0+.06,17,.12),PA,None,.04)
        [box((x0-.045,y,1.10),(.03,.07,2.2),IR,None,.006) for y in(d0-.03,d1+.03)];box(((x0+x1)/2,6.5,-.03),(x1-x0,17,.06),IN,None,0);box((x1,6.5,1.25),(.05,17,2.6),IN,None,0)
        [box(((x0+x1)/2,y,1.25),(x1-x0,.05,2.6),IN,None,0) for y in(d0-.55,d1+.75)];box((x1-.32,(d0+d1)/2,.45),(.5,1.9,.12),GN,None,.04);tube([(x0+.55,d0+.12,0),(x0+.55,d0+.12,2.5)],.02,IR)
        light('AREA',(2.2,(d0+d1)/2,2.52),38 if ST<3 else 26,(.95,1,.92),.8,(2.2,(d0+d1)/2,0))
    if ST==2:person(1.0,4.50,0,2.02,*COAT(),rot=-.42,arm=.25)
    if ST==3:person(.02,2.55,0,2.05,*COAT(),rot=-.25,arm=.8)
    for y in(1.6,5.9,10.2,14.5):
        on=not(ST>=3 and y<9);box((-.5,y,3.16),(.18,1.4,.05),mat('tb',(1,1,1),.5,em=6 if on else 0,ec=(.9,1,.97)),None,.01)
        if on:light('AREA',(-.5,y,3.10),26,(.9,1,.97),.9,(-.2,y,0))
    light('POINT',(3.6,8,2.9),16,(.9,1,.95),.1)
    if ST==3:light('AREA',(-1.2,-.5,2.9),13,(.7,.85,1),1.0,(.1,3,1))
    cam((-1.25,-.95,2.52),(.72,4.6,.98),20)
def cinema():
    'an old cinema seen from the screen: 0 all seats empty, 1 somebody sits in the third row, 2 in the first row, 3 he stands in front of the seats, lamps off, close'
    world((.024,.027,.034),.3);WL=mat('wl',(.24,.17,.15),.9,c2=(.18,.125,.11),cs=2);FL=mat('fl',(.13,.12,.12),.8,c2=(.09,.085,.085),cs=4);RD=mat('rd',(.42,.07,.07),.85,bump=.3,sc_=160);CU=mat('cu',(.30,.06,.06),.95);IR=mat('ir',(.10,.10,.11),.4,.6);WD=mat('wd',(.17,.10,.055),.45);CE=mat('ce',(.24,.23,.22),.9);GO=mat('go',(.50,.38,.16),.35,.8);yw=8.6;rz=lambda i:.17*i;ry=lambda i:2.5+1.12*i
    box((0,3.5,-.03),(6.2,11,.06),FL,None,0);box((0,3.5,3.63),(6.2,11,.06),CE,None,0);box((0,yw,1.8),(6.2,.08,3.7),WL,None,0);[box((s*2.95,3.5,1.8),(.06,11,3.7),WL,None,0) for s in(-1,1)]
    for i in range(1,5):box((0,(ry(i)-.45+yw)/2,rz(i)-.085),(5.9,yw-ry(i)+.45,.17),FL,None,.01)
    # curtains between the wall lamps
    for s in(-1,1):
        for y in(1.2,3.6,6.0):mesh([(s*(2.86-.06*(k%2)),y+k*.085,z) for k in range(15) for z in(.25,3.2)],[(2*k,2*k+2,2*k+3,2*k+1) for k in range(14)],CU,None,.01,smooth=True)
        for y in(3.0,5.4,7.8):
            on=ST<2 or (ST==2 and y>4);lathe([(0,0),(.05,.02),(.11,.20),(.10,.20),(0,.05)],(s*2.84,y,1.95),mat('sl',(1,.85,.6),.5,em=4 if on else 0,ec=(1,.80,.50)),n=24)
            if on:light('POINT',(s*2.66,y,2.25),9,(1,.84,.62),.08)
    def seat(x,y,z):
        box((x,y-.06,z+.44),(.50,.46,.13),RD,None,.05);box((x,y+.22,z+.78),(.50,.12,.66),RD,None,.055,(-.14,0,0));box((x,y+.02,z+.19),(.10,.34,.38),IR,None,.01)
    for i in range(5):
        for j in range(8):
            if j in(3,4):continue
            x=(j-3.5)*.66;seat(x,ry(i),rz(i))
            for a in((-1,1) if j in(0,5) else (1,)):box((x+a*.33,ry(i)-.04,rz(i)+.62),(.07,.46,.06),WD,None,.015);box((x+a*.33,ry(i)+.05,rz(i)+.30),(.05,.30,.60),IR,None,.01)
        for s in(-1,1):ball((s*.60,ry(i)-.33,rz(i)+.04),(.035,.02,.02),mat('al',(1,.8,.5),.5,em=5,ec=(1,.8,.5)),sub=2)
    mesh([(a*.45,y,z+.006) for y,z in [q for i in range(5) for q in((ry(i)-.45 if i else .2,rz(i)),((ry(i+1)-.45) if i<4 else yw,rz(i)))] for a in(-1,1)],[(2*k,2*k+1,2*k+3,2*k+2) for k in range(9)],mat('ru',(.26,.05,.05),.95,c2=(.18,.035,.035),cs=7,bump=.3))
    # back wall: door under a green sign, the small window of the projector
    box((0,yw-.06,.68+1.02),(.92,.05,2.04),WD,None,.01);box((0,yw-.07,2.92),(.50,.05,.17),mat('ex',(.1,.5,.2),.5,em=2.2,ec=(.15,1,.35)),None,.01);box((1.35,yw-.05,2.85),(.46,.04,.32),IR,None,.01);box((1.35,yw-.08,2.85),(.34,.03,.20),mat('pj',(.8,.9,1),.3,em=7,ec=(.85,.93,1)),None,.004)
    light('AREA',(0,-.9,2.3),30 if ST<3 else 15,(.72,.84,1),2.2,(0,4.5,.5));light('POINT',(0,5.2,3.3),16 if ST<2 else 7,(1,.92,.8),.15)
    def sit(j,i):
        x=(j-3.5)*.66;y=ry(i);z=rz(i);K=COAT()[0];person(x,y+.02,z-.52,2.10,*COAT(),rot=-.06,arm=.25)
        for s in(-1,1):tube([(x+s*.10,y-.02,z+.56),(x+s*.13,y-.46,z+.58),(x+s*.13,y-.50,z+.05)],.075,K)
    if ST==1:sit(5,2)
    if ST==2:sit(5,0)
    if ST==3:person(.20,1.95,0,2.08,*COAT(),rot=-.06,arm=.8)
    cam((-.62,-.95,2.62),(.16,4.9,.78),20)
globals()[SET]();sc.render.film_transparent=False;sc.render.filepath=OUT
if MODE=='mask':
    KK={'s0':(1,0,0),'s1':(0,1,0),'s2':(0,0,1),'s3':(1,1,0)}
    def em(c):
        m=bpy.data.materials.new('x');m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],u.inputs[0]);return m
    for o in bpy.data.objects:
        if o.type in('MESH','CURVE'):o.data.materials.clear();o.data.materials.append(em(KK.get(ID.get(o.name),(0,0,0))))
bpy.ops.render.render(write_still=True)

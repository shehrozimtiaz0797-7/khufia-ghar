"""Family safety story, our own toon characters. python pov.py plan.json SHOT A-B OUT [samples] [width]"""
import bpy,math,sys,random,json,os
from mathutils import Vector,Matrix,noise
HERE=os.path.dirname(os.path.abspath(__file__));PL=json.load(open(sys.argv[1]));SI=int(sys.argv[2]);A_,B_=[int(x) for x in sys.argv[3].split('-')];OUT=sys.argv[4];NS=int(sys.argv[5]) if len(sys.argv)>5 else 16;WD=int(sys.argv[6]) if len(sys.argv)>6 else 720
R=random.Random(7);FLAT=False;FPS=24
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';c=sc.cycles;c.samples=NS;c.use_adaptive_sampling=False;c.use_denoising=True;c.max_bounces=1;c.diffuse_bounces=1;c.glossy_bounces=1;c.caustics_reflective=False;c.caustics_refractive=False;sc.render.use_persistent_data=True
sc.render.resolution_x=WD;sc.render.resolution_y=WD*16//9;sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='Standard'
W=bpy.data.worlds.new('w');sc.world=W;W.use_nodes=True;BG=W.node_tree.nodes['Background']
def world(c,s):BG.inputs[0].default_value=(*c,1);BG.inputs[1].default_value=s
exec(open(HERE+'/kit.py').read())
S,C,PI=math.sin,math.cos,math.pi
AMB=[(.10,.12,.24)]
def srgb(h):
    h=h.lstrip('#');return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in(0,2,4))
_mc={}
def T(c,amb=1.0,size=.86,sm=.10,em=0,rim=0):
    'flat cartoon paint: one lit tone, one shadow tone, a soft edge between them'
    c=srgb(c) if isinstance(c,str) else c;k=(c,amb,size,sm,em,rim)
    if k in _mc:return _mc[k]
    m=bpy.data.materials.new('t');m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');a=AMB[0]
    if em:e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);e.inputs[1].default_value=em;t.links.new(e.outputs[0],o.inputs[0]);_mc[k]=m;return m
    d=t.nodes.new('ShaderNodeBsdfToon');d.inputs['Color'].default_value=(*c,1);d.inputs['Size'].default_value=size;d.inputs['Smooth'].default_value=sm
    e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*[x*(y+.35*max(c))*amb for x,y in zip(a,c)],1);s=t.nodes.new('ShaderNodeAddShader');t.links.new(d.outputs[0],s.inputs[0]);t.links.new(e.outputs[0],s.inputs[1]);t.links.new(s.outputs[0],o.inputs[0]);_mc[k]=m;return m
def emp(p,par=None):e=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(e);e.parent=par;e.location=p;return e
def lk(o,par):o.parent=par;return o
def rings(L,m,par,n=36,cap=True):
    V=[];F=[]
    for r in L:
        z,rx,ry=r[:3];cx,cy=(r[3:5] if len(r)>4 else (0,0));V+=[(cx+rx*C(2*PI*i/n),cy+ry*S(2*PI*i/n),z) for i in range(n)]
    for j in range(len(L)-1):F+=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n)]
    if cap:F+=[tuple(range(n))[::-1],tuple(range((len(L)-1)*n,len(L)*n))]
    o=mesh(V,F,m,smooth=True);o.parent=par;q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=1;return o
def limb(m,rad,par):
    'a soft arm or leg; points are set for every frame'
    c=bpy.data.curves.new('l','CURVE');c.dimensions='3D';c.bevel_depth=1;c.bevel_resolution=5;c.use_fill_caps=True;s=c.splines.new('POLY');s.points.add(len(rad)-1);s.use_smooth=True
    for p,r in zip(s.points,rad):p.radius=r
    o=bpy.data.objects.new('l',c);bpy.context.collection.objects.link(o);c.materials.append(m);o.parent=par;return o
def setl(o,P):
    for p,q in zip(o.data.splines[0].points,P):p.co=(*q,1)
def bez(a,b,c,n):return [a*(1-t)**2+b*2*t*(1-t)+c*t*t for t in [i/(n-1) for i in range(n)]]
def dome(edge,k,m,par,seed=0,gr=.0,ng=14,n=72,q=16,top=1.0,ctr=(0,.01,.02),bump=.0):
    'hair or cloth over the head: from the crown down to an edge angle (0 = crown, 90 = ear height)'
    V=[];F=[];rx,ry,rz=.335*k,.325*k,.40*k*top
    for i in range(n):
        th=2*PI*i/n;e=math.radians(edge(math.degrees(th)%360))
        for j in range(q):
            f=e*j/(q-1);d=1+gr*noise.noise(Vector((C(th)*ng,S(th)*ng,f*1.1+seed)))*min(1,j/4)+bump*noise.noise(Vector((C(th)*2.5,S(th)*2.5,f*2+seed)));V.append((ctr[0]+rx*S(f)*C(th)*d,ctr[1]+ry*S(f)*S(th)*d,ctr[2]+rz*C(f)*d))
    for i in range(n):F+=[(i*q+j,i*q+j+1,((i+1)%n)*q+j+1,((i+1)%n)*q+j) for j in range(q-1)]
    o=mesh(V,F,m,smooth=True,th=.018);o.parent=par;return o
K=dict(hamza=dict(sk='#E9A673',hair='#2A1D1E',top='#2F6F8F',arm='#2F6F8F',leg='#3A3F55'),ammi=dict(sk='#E2A27A',hair='#2B2024',top='#B4436C',arm='#B4436C',leg='#F0DCC8',cloth='#F2C14E'),man=dict(sk='#C98656',hair='#241A18',top='#C7A15A',arm='#C7A15A',leg='#4A4436'),man2=dict(sk='#A86E48',hair='#171214',top='#2B2D38',arm='#2B2D38',leg='#22232B'))
MO=('M','S','D','A','E','O','W')
class P:
    def __init__(s,who,x=0,y=0,rz=0,k=1.0):
        s.who=who;d=K[who];s.r=emp((x,y,0));s.r.rotation_euler[2]=math.radians(rz);s.r.scale=(k,k,k);s.b=emp((0,0,0),s.r);b=s.b;sk=T(d['sk']);tp=T(d['top']);hr=T(d['hair'],size=.8);lg=T(d['leg'])
        for a in(-1,1):rings([(.06,.10,.11,.16*a,0),(.5,.13,.14,.17*a,0),(1.0,.17,.18,.16*a,0),(1.22,.14,.15,.12*a,0)],lg,b);lk(ball((.17*a,-.07,.05),(.11,.19,.06),T('#3B2A24')),b)
        if who=='hamza':rings([(.92,.335,.245),(1.15,.32,.235),(1.5,.30,.21),(1.78,.345,.225),(1.93,.31,.20),(2.02,.16,.14),(2.07,.125,.12)],tp,b,cap=False);rings([(1.99,.17,.155),(2.05,.15,.145),(2.08,.135,.13)],T('#F2EFE6'),b);rings([(1.38,.325,.245),(1.52,.325,.245)],T('#F2A541'),b,cap=False)
        if who=='ammi':
            rings([(.50,.47,.37),(.85,.42,.33),(1.2,.36,.29),(1.48,.325,.26),(1.75,.35,.27),(1.90,.32,.22),(2.0,.16,.15),(2.05,.12,.12)],tp,b,cap=False);rings([(.48,.475,.375),(.56,.468,.368)],T('#F2C14E'),b)
            cl=T(d['cloth']);s.scarf=rings([(1.60,.385,.33,0,-.02),(1.74,.41,.335,0,-.01),(1.88,.38,.29),(1.99,.27,.225),(2.07,.215,.19,0,.02)],cl,b,cap=False);o=mesh([(.14,-.345,1.70),(.38,-.30,1.72),(.35,-.40,1.2),(.28,-.40,.95),(.12,-.41,.98),(.10,-.39,1.35)],[(0,1,2,5),(5,2,3,4)],cl,th=.03,smooth=True);o.parent=b
        if who in('man','man2'):
            rings([(.90,.375,.285),(1.2,.385,.31),(1.5,.38,.30),(1.78,.39,.25),(1.93,.35,.215),(2.03,.17,.15),(2.08,.13,.13)],tp,b,cap=False)
            if who=='man':
                v=T('#D9622B');rings([(1.08,.375,.30),(1.3,.395,.325),(1.52,.392,.315),(1.78,.402,.262),(1.93,.36,.225)],v,b,cap=False);y=T('#F6E27A')
                for z in(1.28,1.58):rings([(z,.404,.331),(z+.055,.404,.330)],y,b,cap=False)
                o=text('GAS',(.17,-.325,1.70),.10,T('#FFF6E0'),(PI/2-.12,0,.25));o.data.font=NF;o.parent=b
        # arms
        s.A=[]
        for a in(-1,1):
            full=who!='hamza';u=limb(T(d['arm']),[.115,.118,.112,.105,.10,.098] if full else [.115,.12,.118,.12],b);f=limb(sk,[.075,.07,.062,.056] if full else [.085,.082,.076,.07,.062,.056],b);h=emp((0,0,0),b);s.hand(h,sk,a);s.A.append((u,f,h,a,full))
        # head
        h=s.h=emp((0,0,2.10),b);H=s.hh=emp((0,0,.34),h);hd=ball((0,0,0),(.325,.315,.39),sk,sub=5)
        for v in hd.data.vertices:
            if v.co.z<0:q=-v.co.z;v.co.x*=1-.30*q*q;v.co.y*=1-.12*q*q
            if v.co.z<-.1 and v.co.y<0:v.co.y*=1.05
        lk(hd,H);rings([(1.95,.115,.11),(2.16,.11,.105)],sk,b)
        for a in(-1,1):lk(ball((.315*a,.02,-.03),(.045,.07,.095),sk,sub=3),H)
        lk(ball((0,-.335,-.055),(.050,.055,.055) if who!='man' else (.062,.065,.065),T(tuple(x*.93 for x in srgb(d['sk']))),sub=4),H)
        wh=T('#FFFFFF',amb=2.2);ir=T('#3A2116',amb=1.5);pu=T('#0B0708');hi=T('#FFFFFF',em=1.0);s.eye=[];s.iris=[];s.lid=[];s.brow=[];dk=T('#1B1012')
        for a in(-1,1):
            e=emp((.128*a,-.255,.055),H);e.rotation_euler=(0,0,.20*a);lk(ball((0,0,0),(.080,.052,.094),wh,sub=4),e);i=emp((0,-.040,0),e);lk(ball((0,0,0),(.047,.022,.056),ir,sub=4),i);lk(ball((0,-.010,0),(.030,.016,.037),pu,sub=3),i);lk(ball((.018*1,-.024,.022),(.012,.006,.014),hi,sub=2),i);s.eye.append(e);s.iris.append(i)
            L=lk(tube([(.072*(j/6-1),-.046+.026*abs(j/6-1)**2,.012+.086*math.sqrt(max(0,1-.72*(j/6-1)**2))) for j in range(13)],.0065 if who!='ammi' else .010,dk),e);s.lid.append(L)
            cl=lk(tube([(.09*(j/6-1),-.058+.03*abs(j/6-1)**2,-.02-.022*(1-(j/6-1)**2)) for j in range(13)],.012,dk),e);cl.hide_render=True;s.lid.append(cl)
            w=emp((.135*a,-.318,.192),H);lk(tube([(-.085*a,.0,-.008),(-.03*a,-.016,.014),(.04*a,-.008,.012),(.09*a,.035,-.012)],.020 if who!='ammi' else .013,hr,r2=.011),w);s.brow.append(w)
        s.mo={k:[] for k in MO};rd=T('#6E1B22');tg=T('#D9646B');te=T('#FFFFFF',amb=2);lp=T('#9C3B3F') if who=='ammi' else T('#7A3A2C')
        Y=-.302;f=lambda g:tube([(.085*(j/5-1),Y+.03*(j/5-1)**2-.004,g(j/5-1)) for j in range(11)],.011,lp)
        s.mo['M']=[f(lambda x:-.195)];s.mo['S']=[f(lambda x:-.215+.045*x*x)];s.mo['D']=[f(lambda x:-.18-.045*x*x)];s.mo['W']=[f(lambda x:-.195+.012*S(x*8))]
        def op(w,hh,z,teeth):
            o=[ball((0,Y+.012,z),(w,.030,hh),rd,sub=4),ball((0,Y-.008,z-hh*.52),(w*.6,.018,hh*.35),tg,sub=3)]
            if teeth:o.append(ball((0,Y-.006,z+hh*.62),(w*.66,.020,hh*.24),te,sub=3))
            return o
        s.mo['A']=op(.066,.072,-.205,1);s.mo['E']=op(.082,.040,-.20,1);s.mo['O']=op(.042,.056,-.205,0)
        for v in s.mo.values():
            for o in v:o.parent=H
        if who=='hamza':
            dome(lambda t:(44 if 215<t<325 else 88 if t<200 or t>340 else 66),1.05,hr,H,1,gr=.10,ng=9);g=random.Random(4)
            for i in range(20):x=-.25+.5*i/19;lock3((x*.9,-.12-.10*g.random(),.37-.25*x*x),(x*1.05+.07+.05*g.random(),-.315-.03*g.random(),.325-.1*abs(x)+.06*g.random()),.055,hr,H)
            for i in range(14):t=g.uniform(0,2*PI);lock3((.2*C(t),.05+.2*S(t),.36),(.33*C(t)+.06,.03+.30*S(t),.43+.05*g.random()),.06,hr,H)
            for a in(-1,1):lk(ball((.285*a,-.05,-.03),(.03,.05,.10),hr,sub=3),H)
        if who=='ammi':
            dome(lambda t:(38 if 225<t<315 else 80),1.035,hr,H,2,gr=.06,ng=12);cl=T(d['cloth']);dome(lambda t:40+72*min(1,max(0,(abs(((t-270+180)%360)-180)-38)/40)),1.13,cl,H,3,bump=.05,top=1.02)
            o=rings([(.06,.30,.17,0,.17),(-.15,.335,.19,0,.15),(-.34,.36,.21,0,.13),(-.50,.37,.23,0,.10)],cl,H,cap=False)
            for a in(-1,1):lk(tube([(.335*a,-.10,.08),(.345*a,-.11,-.10),(.32*a,-.13,-.28),(.24*a,-.19,-.42)],.055,cl),H);lk(ball((.315*a,-.075,-.13),(.016,.016,.026),T('#F7D36B',amb=2),sub=2),H)
            for z in(.0,):lk(tube([(-.05,-.325,-.095),(0,-.338,-.10)],.0,hr),H)
        if who=='man':
            dome(lambda t:(44 if 215<t<325 else 92),1.03,hr,H,3,gr=.05);cp=T('#2E4A6B');dome(lambda t:(50 if 205<t<335 else 66),1.12,cp,H,4,top=1.02);lk(ball((0,-.33,.262),(.22,.17,.020),T('#223A56')),H);o=text('GAS',(0,-.315,.345),.085,T('#FFF6E0',amb=2),(PI/2-.55,0,0));o.data.font=NF;o.parent=H
            for a in(-1,1):lock3((0,-.335,-.125),(.15*a,-.30,-.165),.040,hr,H,bend=(0,-.02,.02))
        if who=='man2':
            dome(lambda t:82,1.10,T('#15161C'),H,5,gr=.03);lk(rings([(-.40,.24,.22,0,-.02),(-.25,.31,.30,0,-.02),(-.10,.335,.325,0,-.02)],T('#15161C'),H,cap=False),H)
        s.face();s.arm(0);s.arm(1)
    def hand(s,h,m,a):
        lk(ball((0,0,-.06),(.062,.038,.075),m,sub=4),h);s_=[]
        for i in range(4):x=-.045+.030*i;lk(tube([(x,0,-.10),(x*1.15,-.012,-.16),(x*1.2,-.035,-.205+.012*abs(i-1.5))],.0175,m),h)
        lk(tube([(-.05*a,-.01,-.04),(-.085*a,-.03,-.09),(-.08*a,-.05,-.135)],.019,m),h)
    def face(s,mo='M',br=0,up=0,look=(0,0),wide=1,blink=False):
        for k,v in s.mo.items():
            for o in v:o.hide_render=k!=mo
        for i in(0,1):
            a=(-1,1)[i];s.eye[i].scale=(wide,1,.10 if blink else wide);s.iris[i].location=(look[0]*.034,-.040,look[1]*.036);s.iris[i].scale=(1/wide**.6,1,1/wide**.6);s.lid[2*i].hide_render=blink;s.lid[2*i+1].hide_render=not blink;s.brow[i].rotation_euler=(0,a*br,0);s.brow[i].location.z=(.178 if s.who[:3]=='man' else .192)+up
    def arm(s,i,to=None,pole=None,palm=0):
        u,f,h,a,full=s.A[i];wd=dict(hamza=.32,ammi=.325,man=.375,man2=.375)[s.who];S0=Vector((wd*a,0,1.86));t=Vector(to or (.47*a,-.03,1.10));l1=l2=.42;d=t-S0;L=min(d.length,.835);d.normalize();p=Vector(pole or (a*.7,.5,-.6));p=(p-d*p.dot(d)).normalized();x=L/2;hh=math.sqrt(max(l1*l1-x*x,0));E=S0+d*x+p*hh;W_=S0+d*L;c=bez(S0,E+p*hh*.55,W_,21)
        if full:setl(u,[c[j] for j in(0,3,7,11,15,18)]);setl(f,[c[j] for j in(16,18,19,20)])
        else:setl(u,[c[j] for j in(0,3,6,8)]);setl(f,[c[j] for j in(6,9,12,15,18,20)])
        h.location=W_;z=-(c[20]-c[16]).normalized();y=Vector((0,1,0));y=(y-z*z.dot(y)).normalized() if abs(z.y)<.95 else Vector((0,0,1));X=y.cross(z);M_=Matrix((X,y,z)).transposed();h.rotation_euler=(M_@Matrix.Rotation(palm,3,'Z')).to_euler();return W_
def lock3(a,b,r,m,par,bend=(0,0,.04)):
    a,b,d=Vector(a),Vector(b),Vector(bend);o=limb(m,[max(r*(1-(i/7)**1.7),.003) for i in range(8)],par);setl(o,[a.lerp(b,i/7)+d*S(PI*i/7) for i in range(8)]);return o
NF=bpy.data.fonts.load(HERE+'/NB.ttf')
def grad(c1,c2,z0,z1,amb=1):
    'wall paint, two tones with a border'
    return T(c1,amb=amb)
def inside():
    AMB[0]=(.17,.17,.30);world((.10,.13,.28),.25);up,lo,st=T('#E8D9B0'),T('#4F9A8B'),T('#7A3B2A')
    # left wall with the front door
    for y0,y1 in((-4,-.62),(.62,3)):box((-1.75,(y0+y1)/2,2.35),(.12,y1-y0,2.7),up,None,0);box((-1.74,(y0+y1)/2,.55),(.13,y1-y0,1.1),lo,None,0);box((-1.67,(y0+y1)/2,1.11),(.04,y1-y0,.05),st,None,0)
    box((-1.75,0,3.55),(.12,1.24,1.1),up,None,0);box((0,2.2,2.35),(7,.12,2.7),up,None,0);box((0,2.19,.55),(7,.13,1.1),lo,None,0);box((0,2.11,1.11),(7,.04,.05),st,None,0)
    for i in range(9):
        for j in range(9):box((-1.5+i*.6,-3+j*.6,-.03),(.592,.592,.06),T('#CBB9A0') if (i+j)%2 else T('#B5A288'),None,0)
    wd,w2=T('#8A4B2D'),T('#6E3A23');box((-1.70,0,1.42),(.10,1.10,2.84),wd,None,0)
    for a in(-1,1):box((-1.68,.60*a,1.45),(.16,.10,2.95),w2,None,.01)
    box((-1.68,0,2.92),(.16,1.3,.10),w2,None,.01)
    for z,h in((.62,.86),(1.52,.56)):box((-1.64,0,z),(.03,.80,h),w2,None,.02)
    # small grill window in the door
    box((-1.645,0,2.28),(.03,.56,.52),T('#0C1430',em=1.0),None,0)
    for i in range(5):cyl((-1.615,-.20+.10*i,2.28),.014,.52,T('#2B2B33'))
    for a in(-1,1):box((-1.62,.29*a,2.28),(.05,.05,.60),wd,None,0);box((-1.62,0,2.28+.28*a),(.05,.62,.05),wd,None,0)
    br=T('#D9B25B',amb=1.6);cyl((-1.60,.18,1.92),.022,.62,br,rot=(PI/2,0,0));cyl((-1.56,-.02,1.92),.03,.05,br);[box((-1.61,y,1.92),(.05,.05,.09),br,None,0) for y in(-.05,.18,.40)];ball((-1.58,-.40,1.25),.05,br)
    # back wall: picture, clock, shelf, sofa
    box((.95,2.10,2.55),(.95,.05,.70),T('#6E3A23'),None,.01);box((.95,2.07,2.55),(.82,.03,.57),T('#8EC6C0'),None,0);ball((.95,2.05,2.38),(.34,.01,.16),T('#3E8E6B'));ball((1.13,2.05,2.68),(.07,.01,.07),T('#F7D36B',amb=2))
    cyl((-.45,2.10,2.75),.27,.06,T('#F7F2E4',amb=1.5),rot=(PI/2,0,0));bpy.ops.mesh.primitive_torus_add(location=(-.45,2.08,2.75),rotation=(PI/2,0,0),major_radius=.27,minor_radius=.03);add(bpy.context.object,T('#7A3B2A'))
    for a_,l,w in((math.radians(345),.13,.035),(math.radians(180),.20,.022)):box((-.45+l/2*S(a_),2.055,2.75+l/2*C(a_)),(w,.01,l),T('#1B1012'),None,0,rot=(0,a_,0))
    so=T('#B5523B');box((1.6,1.55,.45),(1.9,.95,.5),so,None,.08);box((1.6,1.98,.95),(1.9,.30,.85),so,None,.08);box((.66,1.55,.72),(.22,.95,.5),so,None,.07);box((1.25,1.80,.90),(.42,.18,.42),T('#F2C14E'),None,.06,rot=(.25,.2,0))
    box((-1.35,1.65,.35),(.55,.8,.06),w2,None,0);box((-1.35,1.65,.08),(.55,.8,.06),w2,None,0);[ball((-1.35,1.45+.2*i,.43),(.15,.06,.05),T(c_)) for i,c_ in enumerate(('#B4436C','#2F6F8F','#3B2A24'))]
    box((1,0,3.95),(7,9,.1),T('#D8CDB4',amb=.9),None,0);box((-1.75,0,3.85),(.12,8,.5),up,None,0);box((0,2.2,3.85),(7,.12,.5),up,None,0);box((1.9,2.10,3.35),(1.2,.06,.07),T('#F4FAFF',em=2.2),None,0)
    light('AREA',(1.3,-1.6,3.5),105,(1,.86,.64),.5,(-.6,0,1.9));light('AREA',(1.4,1.9,3.3),45,(.80,.92,1),.5,(-.4,0,1.8));light('SPOT',(-1.2,-2.6,2.2),40,(.45,.6,1),.3,(-.3,0,2.1))
def outside(cam_from_door=False):
    AMB[0]=(.085,.11,.27);world((.03,.05,.16),.5);gr=T('#6C6A78');wl=T('#C98F62');w2=T('#9A6A54');box((0,0,-.05),(14,30,.1),gr,None,0);sky=T('#0E1740',em=1);box((0,-26,8),(70,.1,40),sky,None,0);box((0,26,8),(70,.1,40),sky,None,0)
    g=random.Random(5)
    if not cam_from_door:
        box((0,1.2,1.9),(8,.25,3.8),wl,None,0);box((0,1.05,.35),(8,.06,.7),w2,None,0);box((0,1.05,3.75),(8.2,.5,.18),w2,None,0);d=T('#8A4B2D');dd=T('#6E3A23')
        box((.0,1.04,1.45),(1.15,.10,2.8),d,None,0);[box((.62*a,1.02,1.5),(.12,.16,3.0),dd,None,.01) for a in(-1,1)];box((0,1.02,2.95),(1.36,.16,.12),dd,None,.01);[box((0,.98,z),(.84,.04,h),dd,None,.02) for z,h in((.62,.86),(1.52,.56))]
        box((0,.985,2.28),(.56,.03,.52),T('#FFDf9A',em=1.1),None,0);[cyl((-.20+.10*i,.96,2.28),.014,.52,T('#2B2B33')) for i in range(5)]
        box((1.15,1.03,2.1),(.52,.06,.34),T('#F2EFE6',amb=1.5),None,.02);o=text('22-C',(1.15,.99,2.1),.20,T('#22344F'),(PI/2,0,0));o.data.font=NF
        ball((-1.0,.9,2.75),(.11,.11,.15),T('#FFD27A',em=3));light('POINT',(-1.0,.65,2.7),70,(1,.72,.38),.10)
        box((-1.55,1.0,1.2),(.42,.16,.52),T('#8D99A6'),None,.03);cyl((-1.55,.90,1.28),.13,.05,T('#F2EFE6'),rot=(PI/2,0,0));tube([(-1.55,1.0,.94),(-1.55,1.0,0)],.035,T('#D9B25B'))
        light('SPOT',(3.4,-3.5,5.2),420,(.50,.64,1),.25,(0,.6,1.4))
    else:
        # the lane as seen from the door (camera at +y looks to -y)
        for x in(-1,1):
            for i in range(5):
                y=-2.6-i*3.4;c_=g.choice(('#C98F62','#A9B6A0','#D0A86B','#9C7FA0','#B87866'));h=g.uniform(3.4,5.2);box((3.3*x,y,h/2),(1.4,3.3,h),T(c_),None,0);box((2.58*x,y,.35),(.06,3.3,.7),T('#6E5A58'),None,0);box((2.57*x,y+.5,1.15),(.06,.95,2.2),T(g.choice(('#3F6E58','#7A3B2A','#35546E'))),None,0)
                on=g.random()<.45;box((2.57*x,y-.85,2.5),(.05,.8,.75),T('#FFD98A',em=1.0) if on else T('#1C2748',em=1),None,0);[box((2.54*x,y-.85+dy,2.5),(.03,.04,.8),T('#2B2B33'),None,0) for dy in(-.25,0,.25)]
        for x,y in((-2.15,-5.5),(2.15,-12)):cyl((x,y,2.4),.06,4.8,T('#3A3F55'));tube([(x,y,4.8),(x*.72,y,4.95),(x*.5,y,4.85)],.04,T('#3A3F55'));ball((x*.5,y,4.78),(.18,.12,.06),T('#FFE0A0',em=3));light('SPOT',(x*.5,y,4.7),900,(1,.74,.40),.1,(x*.3,y,0));
        for q in bpy.data.objects:
            if q.type=='LIGHT' and q.data.type=='SPOT':q.data.spot_size=1.9;q.data.spot_blend=.35
        for k in range(3):tube([(-2.6+5.2*t,-4-3*k,4.9-.5*S(PI*t)+.1*k) for t in [i/16 for i in range(17)]],.012,T('#15161C'))
        # corner of the wall beside the door, where somebody can hide
        box((1.55,-1.15,1.9),(1.3,.5,3.8),T('#A56F50'),None,0);box((1.55,-.89,.35),(1.3,.05,.7),T('#6E5A58'),None,0)
        light('SPOT',(2.5,-8,6),700,(.50,.64,1),.3,(-1,-3,0));light('SPOT',(-.9,1.2,3.0),190,(1,.74,.42),.15,(.1,-.4,1.9))
def cset(p,to,lens,f=None,fo=None):
    if sc.camera is None:cam(p,to,lens)
    k=sc.camera;k.location=p;k.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();k.data.lens=lens
    if f:k.data.dof.use_dof=True;k.data.dof.aperture_fstop=f;k.data.dof.focus_distance=(Vector(fo or to)-Vector(p)).length
def ez(x):x=max(0,min(1,x));return x*x*(3-2*x)
def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def grill():
    m=T('#1B1012');[cyl((x,1.05,2.35),.011,2.2,m) for x in(-.66,-.34,.34,.66)];[box((0,1.05,z),(1.6,.05,.05),m,None,0) for z in(1.75,2.95)]
SH=PL['shots'][SI];T0,T1,NAME=SH['a'],SH['b'],SH['n'];DUR=T1-T0
IN=NAME in('ask','khol','ruko','nahi','card','akela','aap');X={}
if IN:
    inside();X['h']=P('hamza',-.15,-.05,-52);X['a']=P('ammi',.75,.35,-50,.95)
    if NAME in('khol','nahi'):X['h'].r.location=(.95,.55,0)
    if NAME=='khol':X['a'].r.location=(-.75,-.05,0);X['a'].r.rotation_euler[2]=math.radians(-62)
    if NAME=='ruko':X['a'].r.location=(-.72,.30,0);X['a'].r.rotation_euler[2]=math.radians(-38);X['h'].r.location=(.10,-.25,0);X['h'].r.rotation_euler[2]=math.radians(-50)
    if NAME=='nahi':X['a'].r.location=(-.2,0,0);X['a'].r.rotation_euler[2]=math.radians(-12)
    if NAME=='card':X['h'].r.location=(-.80,-.05,0);X['h'].r.rotation_euler[2]=math.radians(-34)
    if NAME=='akela':X['h'].r.location=(-.1,-.1,0);X['h'].r.rotation_euler[2]=math.radians(20);X['a'].r.location=(.72,.25,0);X['a'].r.rotation_euler[2]=math.radians(-22)
    if NAME=='aap':X['h'].r.location=(0,-.2,0);X['h'].r.rotation_euler[2]=math.radians(-4);X['a'].r.location=(.85,.75,0);X['a'].r.rotation_euler[2]=math.radians(-35)
elif NAME in('dastak','end'):
    outside();X['m']=P('man',.05,-.02,168) if NAME=='dastak' else P('man',.35,-.15,150)
    if NAME=='end':X['n']=P('man2',1.45,.25,60);light('SPOT',(-2.5,-4,3.6),300,(1,.78,.5),.3,(.9,.3,1.6))
else:
    outside(True);X['m']=P('man',0,-.55,180)
    if NAME=='leak':grill()
    if NAME=='do':X['n']=P('man2',1.02,-1.95,172);light('SPOT',(-1.6,-.2,3.2),170,(.62,.75,1),.2,(1.0,-1.9,2.3))
bpy.context.view_layer.update()
def talk(who,t):
    for l in PL['lines']:
        if l['s']==who and l['t']<=t<=l['t']+l['d']:
            k=int((t-l['t'])*10);return ('A','E','M','O','E','A','M')[(k*5+k//3)%7]
def act(p,t,g,mo,br,up,look,wide=1,hx=0,hy=0,hz=0):
    k=talk(g,t);z=t+{'hamza':0,'ammi':1.1,'man':.6,'man2':2}[p.who];p.face(k or mo,br,up,look,wide,(z%2.9)<.09);p.b.location.z=.008*S(z*3.6);p.h.rotation_euler=(hx+.02*S(z*2.1)+(.05*S(t*13) if k else 0),hy,hz+.03*S(z*1.3))
for f in range(A_,B_+1):
    t=f/FPS;u=max(0,min(1,(t-T0)/DUR));e=ez(u);q=t-T0;sh=Vector((.006*S(t*2.1)+.004*S(t*5),0,.006*S(t*2.7+1)))
    h,a,m,n=[X.get(k) for k in 'hamn']
    if NAME=='dastak':
        act(m,t,'man','M',0,0,(0,0),hx=-.05);kn=max(0,S(q*13)) if q<1.1 else 0;m.arm(1,(.18,-.80-.05*kn,1.72),(1,.1,-.5));m.arm(0,(-.40,-.30,1.35));cset(Vector(mix((-2.1,-5.6,1.7),(-1.5,-4.5,1.9),e))+sh,mix((-.1,.8,1.75),(0,.8,1.85),e),36)
    if NAME=='ask':
        act(h,t,'hamza','M',.20,.02,(-.6,0),1.06,hz=-.10);act(a,t,'ammi','W',.28,.03,(-.7,0),1.08,hz=-.1);a.arm(0,(-.14,-.36,1.72),(-.8,0,-.7));cset(Vector(mix((-.55,-4.1,2.15),(-.45,-3.4,2.25),e))+sh,(.22,.1,2.06),36)
    if NAME=='leak':
        act(m,t,'man','E',-.22,-.01,(0,0),1.05,hx=.04+.05*S(t*9));m.arm(1,(.40+.05*S(t*12),-.55,1.95),(1,.2,-.4));m.arm(0,(-.40,-.35,1.4));cset(Vector(mix((0,1.75,2.35),(0,1.50,2.38),e))+sh,(0,-.5,2.30),30)
    if NAME=='khol':
        act(a,t,'ammi','A',.34,.05,(-.8 if u<.55 else .7,0),1.14,hz=.10+.35*ez((u-.1)/.3)-.5*ez((u-.6)/.3));k=ez((u-.45)/.5);a.arm(0,mix((-.45,-.35,1.5),(-.12,-.80,1.90),k),(-1,.1,-.4));a.arm(1,(.20,-.42,1.72),(.9,.1,-.6));act(h,t,'hamza','D',.25,.03,(-.8,0),1.08);cset(Vector(mix((.45,-3.3,2.25),(.25,-2.7,2.3),e))+sh,(-.86,.05,2.05),33)
    if NAME=='ruko':
        k=ez(u/.16);act(h,t,'hamza','M',-.10,.02,(-.5,0),1.10,hz=-.02);act(a,t,'ammi','O',.30,.06,(.7,0),1.16,hz=.30);a.arm(0,(-.20,-.76,1.88),(-1,.1,-.4));p_=h.r.matrix_world.inverted()@(a.r.matrix_world@Vector((-.16,-.70,1.80)));h.arm(0,mix((-.5,-.3,1.5),p_,k),(-.8,-.2,-.7));h.arm(1,(.44,-.28,1.35));cset(Vector(mix((.15,-3.7,2.15),(0,-3.0,2.22),e))+sh,(-.32,.05,2.05),36)
    if NAME=='nahi':
        act(a,t,'ammi','W',.34,.04,(mix((0,),(-.85,),ez((u-.55)/.2))[0],0),1.10+.10*ez((u-.55)/.2));a.arm(1,(.12,-.36,1.74),(.9,0,-.7));act(h,t,'hamza','M',.2,0,(-.6,0));cset(Vector(mix((-.35,-2.5,2.35),(-.28,-1.8,2.36),e))+sh,(-.18,0,2.26),38)
    if NAME=='card':
        act(h,t,'hamza','M',-.16,0,(-.4,0),1.02,hz=-.06);h.arm(0,(-.28,-.60,1.98),(-1,.1,-.5));h.arm(1,(.24,-.46,1.62),(.9,.1,-.7));act(a,t,'ammi','W',.3,.03,(-.7,0),1.06);cset(Vector(mix((.55,-3.0,2.2),(.30,-2.45,2.28),e))+sh,(-.62,.0,2.12),36)
    if NAME=='gaari':
        k=faces=1 if u>.45 else 0;act(m,t,'man','D' if u<.3 else 'W',.26,.03,(.8 if .30<u<.62 else -.2,0),1.12,hz=(.30 if .30<u<.62 else 0));m.arm(1,(.30,-.36,1.62),(1,.1,-.5));m.arm(0,(-.42,-.28,1.3));cset(Vector(mix((-.25,2.1,2.25),(-.15,1.55,2.32),e))+sh,(0,-.5,2.24),36)
    if NAME=='do':
        act(m,t,'man','M',-.1,0,(.7,0),1,hz=.25);act(n,t,'man2','M',-.2,0,(-.5,0),1.05,hy=.15);k=ez((u-.15)/.35);n.r.location.x=1.55-.62*k;cset(Vector(mix((.15,2.0,2.35),(.42,1.35,2.35),ez((u-.2)/.7)))+sh,mix((.15,-1,2.15),(.62,-1.5,2.25),ez((u-.2)/.6)),34)
    if NAME=='akela':
        act(h,t,'hamza','W',.36,.06,(.3,0),1.20,hz=.12);act(a,t,'ammi','O',.36,.07,(-.4,0),1.24);h.arm(0,(-.10,-.46,1.98),(-.9,0,-.7));a.arm(0,(-.10,-.34,1.96),(-.9,0,-.7));a.arm(1,(.10,-.34,1.94),(.9,0,-.7));cset(Vector(mix((.1,-3.3,2.3),(.2,-2.5,2.32),e))+sh,(.25,.05,2.14),36)
    if NAME=='aap':
        act(h,t,'hamza','M',.12,.02,(0,0),1.10,hx=.02);h.arm(1,mix((.45,-.3,1.3),(.30,-.62,1.66),ez(q/.4)),(.9,.1,-.6));act(a,t,'ammi','W',.34,.03,(-.8,0),1.1);cset(Vector(mix((0,-3.0,2.3),(0,-2.05,2.34),e))+sh,(0,-.2,2.2),37)
    if NAME=='end':
        act(m,t,'man','M',-.2,0,(-.5,0),hz=-.3);m.arm(1,(.18,-.80,1.7),(1,.1,-.5));act(n,t,'man2','M',-.2,0,(0,0),hz=-.2);cset(Vector(mix((-.6,-5.6,1.9),(-.3,-5.2,2.0),e))+sh,(.55,.8,1.75),36)
    sc.render.filepath=f'{OUT}/f{f:05d}.png';bpy.ops.render.render(write_still=True)

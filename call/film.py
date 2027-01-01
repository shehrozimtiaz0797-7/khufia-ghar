# The Midnight Call - original blocky story sample. python film.py SHOT FRAMES(a-b or list) SAMPLES WIDTH OUT
import bpy,math,sys,random,json
from mathutils import Vector,Matrix,Quaternion,noise
SHOT=sys.argv[1];FR=[int(x) for x in sys.argv[2].split(',')] if '-' not in sys.argv[2] else list(range(int(sys.argv[2].split('-')[0]),int(sys.argv[2].split('-')[1])+1));N,RX,OUT=int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
R=random.Random(7);FLAT=False;FPS=24
SH=dict(town=(0,1.65),booth=(1.65,3.6),clock=(3.6,4.7),bed=(4.7,6.1),sis=(6.1,7.95),dad=(7.95,8.95),road=(8.95,10.35),ring=(10.35,11.75),pick=(11.75,12.35),listen=(12.35,14.1),red=(14.1,15.8),ecu=(15.8,17.2),door=(17.2,18.45),mom=(18.45,19.75))
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=N;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=3;sc.cycles.sample_clamp_indirect=4;sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False;sc.render.use_persistent_data=True
sc.render.resolution_x=RX;sc.render.resolution_y=RX*16//9;sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
try:sc.view_settings.look='AgX - Medium High Contrast'
except Exception as e:print(e)
sc.view_settings.exposure=.95 if SHOT in('pick','listen','door','ring') else .65
W=bpy.data.worlds.new('w');sc.world=W;W.use_nodes=True;BG=W.node_tree.nodes['Background']
def world(c,s):BG.inputs[0].default_value=(*c,1);BG.inputs[1].default_value=s
exec(open('kit.py').read())
S,C,PI=math.sin,math.cos,math.pi
def M(c,ro=.6,**k):return mat('m',c,ro,**k)
def nodes(m):return m.node_tree,m.node_tree.nodes['Principled BSDF']
def mth(t,op,a,b=None,c=None):
    n=t.nodes.new('ShaderNodeMath');n.operation=op
    for i,x in enumerate((a,b,c)):
        if x is None:continue
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:t.links.new(x,n.inputs[i])
    return n.outputs[0]
def knit(c,f=16,st=.8,stripe=None):
    'wool with a plait pattern, in the coordinates of each piece'
    m=M(c,.85);t,b=nodes(m);g=t.nodes.new('ShaderNodeTexCoord');s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(g.outputs['Object'],s.inputs[0])
    u=mth(t,'MULTIPLY',mth(t,'ADD',s.outputs[0],s.outputs[1]),f);tri=mth(t,'ABSOLUTE',mth(t,'SUBTRACT',mth(t,'FRACT',u),.5));v=mth(t,'ADD',mth(t,'MULTIPLY',s.outputs[2],f*1.15),mth(t,'MULTIPLY',tri,1.7))
    h=mth(t,'MULTIPLY',mth(t,'ABSOLUTE',mth(t,'SINE',mth(t,'MULTIPLY',v,PI))),mth(t,'POWER',mth(t,'ABSOLUTE',mth(t,'SINE',mth(t,'MULTIPLY',u,2*PI))),.4))
    y=t.nodes.new('ShaderNodeBump');y.inputs['Strength'].default_value=st;y.inputs['Distance'].default_value=.02;t.links.new(h,y.inputs['Height']);t.links.new(y.outputs[0],b.inputs['Normal'])
    mx=t.nodes.new('ShaderNodeMix');mx.data_type='RGBA';t.links.new(h,mx.inputs[0]);mx.inputs[6].default_value=(*[x*.55 for x in c],1);mx.inputs[7].default_value=(*c,1);t.links.new(mx.outputs[2],b.inputs['Base Color'])
    if stripe:
        k=mth(t,'GREATER_THAN',mth(t,'FRACT',mth(t,'MULTIPLY',s.outputs[2],stripe[1])),.62);q=t.nodes.new('ShaderNodeMix');q.data_type='RGBA';t.links.new(k,q.inputs[0]);t.links.new(mx.outputs[2],q.inputs[6]);q.inputs[7].default_value=(*stripe[0],1);t.links.new(q.outputs[2],b.inputs['Base Color'])
    return m
def skin(c):
    m=M(c,.5);_,b=nodes(m);b.inputs['Subsurface Weight'].default_value=.12;b.inputs['Subsurface Radius'].default_value=(.12,.04,.02);b.inputs['Subsurface Scale'].default_value=.3;return m
def hairm(c):m=M(c,.42);_,b=nodes(m);b.inputs['Sheen Weight'].default_value=.15;return m
def sg(x,e):return math.copysign(abs(x)**e,x)
def shell(edge,a,b,zt,m,par,seed=0,groove=.022,K=15,clump=.035,zig=.05,zn=17,mid=.42):
    'hair: a cap that follows the head, with strands running down and a ragged edge'
    n,q=300,30;V=[];k=Vector((seed*7.3,seed*3.1,0))
    for i in range(n):
        th=2*PI*i/n;c,s=C(th),S(th);e=edge(th)+zig*(abs(((i/n*zn+seed*.37)%1)*2-1)-.5)*2*(1+.7*noise.noise(Vector((c*4,s*4,seed))))
        for j in range(q):
            t=j/(q-1);sw=th+.35*t*t*noise.noise(Vector((c*2,s*2,seed+5)))
            if t<mid:u=t/mid*PI/2;r=max(S(u),0)**.75;z=zt-(zt-.52)*(1-C(u)**.75 if u<PI/2-1e-6 else 1)
            else:r=1+.05*S((t-mid)/(1-mid)*PI);z=.52+(e-.52)*(t-mid)/(1-mid)
            d=groove*noise.noise(Vector((C(sw)*K,S(sw)*K,t*1.3))+k)+groove*.5*noise.noise(Vector((C(sw)*K*2.6,S(sw)*K*2.6,t*1.3))+k)+clump*noise.noise(Vector((C(sw)*3.3,S(sw)*3.3,t*1.1))+k);d*=min(1,t*4)
            V.append((sg(c,.62)*(a*r+d),sg(s,.62)*(b*r+d),z+d*(1-t)*.9))
        V.append((sg(c,.62)*a*.86,sg(s,.62)*b*.86,V[-1][2]+.03))
    w=q+1;F=[(i*w+j,i*w+j+1,((i+1)%n)*w+j+1,((i+1)%n)*w+j) for i in range(n) for j in range(w-1)];o=mesh(V,F,m,smooth=True);o.parent=par;return o
def lock(p0,p1,bend,r,m,par):
    'one thick tuft of hair with a pointed end'
    a,b,d=Vector(p0),Vector(p1),Vector(bend);L=[a.lerp(b,i/8)+d*S(PI*i/8) for i in range(9)];c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=1;c.bevel_resolution=3;s=c.splines.new('POLY');s.points.add(8)
    for i,q in enumerate(s.points):q.co=(*L[i],1);q.radius=max(r*(1-(i/8)**1.6),.002)
    s.use_smooth=True;o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);c.materials.append(m);o.parent=par;return o
def emp(p,par=None):e=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(e);e.parent=par;e.location=p;return e
def pb(z,p,m,par,bev=.03,seg=4,rot=(0,0,0)):
    o=box((0,0,0),z,m,None,bev,(0,0,0));o.modifiers[0].segments=seg;o.parent=par;o.location=p;o.rotation_euler=rot;return o
def lk(o,par):o.parent=par;return o
BLK=None
class Man:
    def __init__(s,x=0,y=0,rz=0,who='boy'):
        s.who=who;s.root=emp((x,y,0));s.root.rotation_euler[2]=rz;r=s.root;s.body=emp((0,0,1.0),r);b=s.body
        sk=s.sk=skin(dict(boy=(.80,.45,.27),sis=(.80,.45,.27),dad=(.74,.40,.23),mom=(.86,.56,.40),man=(.45,.24,.13))[who])
        pant=dict(boy=(.05,.10,.20),sis=(.30,.13,.24),dad=(.16,.11,.07),mom=(.09,.07,.10),man=(.08,.08,.09))[who]
        cl=dict(boy=knit((.78,.42,.05),9,.35),sis=knit((.16,.42,.40),11,.9),dad=knit((.24,.07,.07),9,.9),mom=knit((.55,.04,.05),12,.9),man=M((.16,.17,.20),.8,c2=(.13,.14,.17),cs=30))[who]
        P=M(pant,.8,bump=.3,sc_=120);SO=M((.85,.83,.78),.5);DK=M((.03,.03,.035),.5);WT=M((.82,.79,.72),.7)
        for a in(-1,1):pb((.47,.46,.9),(.245*a,0,.52),P,r,.05);pb((.49,.56,.17),(.245*a,-.04,.09),M((.55,.10,.06) if who=='boy' else (.05,.03,.02),.5),r,.05);pb((.50,.58,.06),(.245*a,-.04,.03),SO,r,.02)
        pb((.98,.50,1.0),(0,0,.5),cl,b,.07);rib=M([.7*q for q in dict(boy=(.78,.42,.05),sis=(.16,.42,.40),dad=(.24,.07,.07),mom=(.55,.04,.05),man=(.16,.17,.20))[who]],.85);pb((1.0,.52,.10),(0,0,.05),rib,b,.03)
        if who=='boy':
            lk(tube([(.33*C(t)*1.0,-.02+.27*S(t),.99+.035*C(2*t)) for t in [2*PI*i/40 for i in range(40)]],.085,cl,cyc=True),b);pb((.60,.06,.30),(0,-.26,.27),cl,b,.04)
            tl=M((.05,.30,.32),.7);pb((1.0,.515,.10),(0,0,.66),tl,b,.02);pb((1.0,.515,.035),(0,0,.57),WT,b,.01)
            for a in(-1,1):lk(tube([(.13*a,-.30,.93),(.135*a,-.315,.78),(.125*a,-.30,.62-.05*a)],.014,WT),b);lk(cyl((.125*a,-.30,.59-.05*a),.02,.06,M((.7,.6,.35),.3,me=1)),b)
        elif who in('sis','mom','dad'):
            v=mesh([(-.17,-.262,1.0),(.17,-.262,1.0),(0,-.262,.58 if who!='sis' else .78)],[(0,1,2)],WT,th=.02);v.parent=b
            for a in(-1,1):
                c=mesh([(.02*a,-.285,.90),(.20*a,-.275,1.01),(.25*a,-.285,.86),(.10*a,-.29,.78)],[(0,1,2,3)],WT,th=.025,bev=.006);c.parent=b
            if who!='sis':
                lk(tube([(0,-.262,.58),(0,-.262,.08)],.010,rib),b)
                for i in range(4):lk(ball((.045,-.262,.50-.12*i),(.024,.012,.024),M((.8,.7,.45),.3,me=.8 if who=='mom' else 0),sub=3),b)
            if who=='mom':
                for i in range(15):t=PI*(i+.5)/15;lk(ball((.20*C(t),-.285,1.0-.13*S(t)),.021,M((.9,.87,.80),.15),sub=3),b)
        else:
            pb((.10,.03,.5),(0,-.26,.72),M((.35,.05,.05),.6),b,.01)
            for a in(-1,1):pb((.17,.04,.55),(.16*a,-.262,.72),M((.11,.12,.14),.8),b,.015,rot=(0,.18*a,0))
        # arms: two bones each
        s.A=[]
        for a in(-1,1):
            u=emp((.70*a,0,.86),b);pb((.42,.44,.62),(0,0,-.21),cl,u,.08);f=emp((0,0,0),b);pb((.40,.41,.50),(0,0,-.20),cl,f,.07);pb((.42,.43,.09),(0,0,-.42),rib,f,.03);h=pb((.35,.36,.27),(0,0,-.56),sk,f,.07)
            s.A.append((u,f,Vector((.70*a,0,.86)),a))
        h=s.head=emp((0,0,1.03),b);pb((.68,.62,.64),(0,0,.34),sk,h,.15,8)
        for a in(-1,1):lk(ball((.345*a,.02,.33),(.05,.075,.10),sk,sub=3),h)
        B=M((.006,.005,.006),.25);wh=M((1,1,1),.3,em=1.2);Y=-.318;s.eyes=[];s.brow=[];s.mo={}
        hc=dict(boy=(.030,.022,.028),sis=(.11,.035,.016),dad=(.07,.035,.018),mom=(.42,.20,.055),man=(.25,.24,.23))[who];H=hairm(hc);BR=M([x*.6 for x in hc],.7)
        for a in(-1,1):
            e=emp((.145*a,Y,.375),h);lk(ball((0,0,0),(.045,.014,.066),B),e);lk(ball((.014,-.013,.026),(.014,.006,.017),wh,sub=3),e);lk(ball((-.012,-.013,-.024),(.007,.004,.008),wh,sub=2),e)
            if who in('sis','mom'):
                for k in range(3):lk(tube([(a*.036,-.004,.03+.016*k),(a*(.072),-.008,.045+.026*k)],.008,B,r2=.002),e)
            s.eyes.append(e);w=emp((.145*a,Y-.012,.495),h);lk(tube([(-.066,0,-.006),(-.02,0,.012),(.025,0,.012),(.066,0,-.006)],.017,BR),w);s.brow.append(w)
            if who in('sis','mom'):lk(ball((.235*a,Y+.014,.235),(.05,.008,.03),M((.80,.22,.16),.7),sub=3),h)
        def mk(n,*o):
            for q in o:q.parent=h
            s.mo[n]=o
        line=lambda f:tube([(.09*(i/5-1),Y-.004,f(i/5-1)) for i in range(11)],.011,B);RD=M((.16,.01,.015),.6);TG=M((.70,.16,.16),.5);WH=M((.92,.9,.85),.3)
        mk('flat',line(lambda x:.175));mk('smile',line(lambda x:.15+.05*x*x));mk('sad',line(lambda x:.185-.05*x*x));mk('wob',line(lambda x:.168+.012*S(x*9)))
        mk('o',ball((0,Y,.165),(.042,.016,.056),RD),ball((0,Y-.008,.135),(.026,.012,.02),TG,sub=3));mk('O',ball((0,Y,.16),(.062,.016,.085),RD),ball((0,Y-.008,.115),(.04,.012,.03),TG,sub=3))
        half=lambda w,d,yy,m,z=.215:mesh([(0,yy,z)]+[(w*C(PI+PI*i/24),yy,z+d*S(PI+PI*i/24)) for i in range(25)],[(0,i+1,i+2) for i in range(24)],m,th=.012)
        mk('talk',half(.085,.085,Y-.004,RD),pb((.13,.012,.022),(0,Y-.012,.205),WH,None,.004));mk('grin',half(.17,.13,Y-.004,RD),*[pb((.030,.012,.045 if abs(i)<4 else .03),(.033*i,Y-.012,.193),WH,None,.004) for i in range(-4,5)])
        s.tear=[]
        fr=lambda t:max(0,-S(t))
        if who=='boy':
            shell(lambda t:.06 if S(t)>.25 else (.66 if S(t)<-.55 else .30),.375,.355,.80,H,h,1,zig=.055,zn=15)
            g=random.Random(3)
            for i in range(34):
                t=g.uniform(0,2*PI);r=g.uniform(.02,.9);x,y=.30*r*C(t),.28*r*S(t);z=.79-.13*r*r;L=g.uniform(.13,.24);lock((x,y,z-.05),(x+L*C(t)*.95+.03,y+L*S(t)*.9-.03,z+.13-.12*r+.03*g.random()),(0,0,.05),g.uniform(.045,.07),H,h)
            for i in range(7):x=-.27+.09*i;lock((x,-.27,.70),(x+.05*(1 if i%2 else -1),-.375,.625+.025*(i%3)),(0,-.05,.02),.055,H,h)
            p=pb((.17,.012,.065),(0,Y+.002,.262),M((.93,.66,.45),.7),h,.005,rot=(0,.10,0));pb((.055,.014,.062),(0,Y,.262),M((.97,.80,.62),.8),h,.004,rot=(0,.10,0))
        if who=='sis':
            shell(lambda t:-.34 if S(t)>-.15 else .60+.03*C(t*3),.385,.365,.79,H,h,2,zig=.03,zn=13,clump=.04)
            for a in(-1,1):
                o=ball((.27*a,.06,.86),.17,H,sub=5);o.parent=h
                for v in o.data.vertices:q=math.atan2(v.co.z,v.co.x);v.co*=1+.10*abs(S(q*5+v.co.y*6))
                lk(tube([(.27*a+.13*C(t),.06+.13*S(t),.745) for t in [2*PI*i/24 for i in range(24)]],.025,M((.85,.35,.45),.6),cyc=True),h)
        if who=='dad':
            shell(lambda t:.05 if S(t)>.2 else (.62 if S(t)<-.5 else .34),.365,.345,.76,H,h,3,zig=.02,zn=23,clump=.02)
            for a in(-1,1):
                lk(tube([(.145*a+.095*sg(C(t),.7),-.345,.375+.085*sg(S(t),.7)) for t in [2*PI*i/32 for i in range(32)]],.012,M((.10,.05,.03),.3),cyc=True),h);lk(tube([(.24*a,-.345,.39),(.35*a,-.30,.39),(.36*a,0,.38)],.010,M((.10,.05,.03),.3)),h);lock((0,-.325,.25),(.15*a,-.33,.21),(0,-.02,.03),.032,H,h)
            lk(tube([(-.05,-.345,.39),(0,-.35,.40),(.05,-.345,.39)],.010,M((.10,.05,.03),.3)),h)
        if who=='mom':
            shell(lambda t:-.20 if S(t)>-.25 else .60+.04*C(t),.395,.375,.80,H,h,4,zig=.02,zn=9,clump=.05)
            for a in(-1,1):
                for k in range(3):o=lk(tube([(a*(.36+.05*C(q)),-.10+.17*k+.0*q,-.16+.07*S(q)) for q in [2*PI*i/20 for i in range(20)]],.055,H,cyc=True),h)
        if who=='man':
            shell(lambda t:.12 if S(t)>-.1 else .56,.36,.34,.72,H,h,5,zig=.015,clump=.01);HT=M((.10,.085,.07),.9);lk(cyl((0,0,.66),.50,.04,HT),h);lk(cyl((0,0,.80),.37,.28,HT,r2=.33),h);lk(cyl((0,0,.71),.375,.07,M((.3,.05,.04),.7)),h)
            for a in(-1,1):lock((0,-.325,.25),(.20*a,-.34,.17),(0,-.03,.03),.05,H,h)
        s.face('flat');s.arm(0,(-.78,-.05,-.15));s.arm(1,(.78,-.05,-.15))
    def face(s,m,br=0,lift=0,blink=0,look=(0,0),wide=1):
        for k,v in s.mo.items():
            for o in v:o.hide_render=k!=m
        for i,(e,w) in enumerate(zip(s.eyes,s.brow)):
            a=(-1,1)[i];e.scale=(wide,1,(.10 if blink else 1)*wide);e.location=(.145*a+look[0]*.03,-.318,.375+look[1]*.02);w.rotation_euler=(0,a*br,0);w.location.z=.495+lift
    def tears(s):
        T=M((.35,.65,1),.05,em=.25)
        for a in(-1,1):o=ball((.16*a,-.322,.27),(.026,.014,.042),T,sub=3);o.parent=s.head;s.tear.append(o)
    def arm(s,i,to,pole=None,tw=0):
        u,f,S0,a=s.A[i];T=Vector(to);l1,l2=.44,.58;d=T-S0;L=min(d.length,(l1+l2)*.999);d.normalize();p=Vector(pole or (a*.6,.5,-.8));p=(p-d*p.dot(d)).normalized();x=(l1*l1-l2*l2+L*L)/(2*L);h=math.sqrt(max(l1*l1-x*x,0));E=S0+d*x+p*h
        def q(v):
            z=-v.normalized();y=Vector((0,1,0))-z*z.y
            if y.length<.2:y=Vector((0,0,1))-z*z.z
            y.normalize();X=y.cross(z);return Matrix((X,y,z)).transposed().to_euler()
        u.rotation_euler=q(E-S0);f.location=E;f.rotation_euler=q(S0+d*L-E);return f
IV=(.74,.68,.55)
def handset(c=(.50,.03,.03)):
    e=emp((0,0,0));m=M(c,.22);lk(tube([(0,0,-.26),(0,.07,-.17),(0,.09,0),(0,.07,.17),(0,0,.26)],.050,m),e)
    for z in(-.26,.26):o=cyl((0,-.035,z),.105,.10,m,bev=.02,rot=(PI/2,0,0));o.parent=e;k=cyl((0,-.088,z),.075,.015,M((.03,.03,.03),.5),rot=(PI/2,0,0));k.parent=e
    return e
def cord(a,b,m,sag=.35,n=34,r=.035):
    a,b=Vector(a),Vector(b);P=[]
    for i in range(n*12+1):
        t=i/(n*12);c=a.lerp(b,t)-Vector((0,0,sag*4*t*(1-t)));w=2*PI*n*t;P.append((c.x+r*C(w),c.y+r*S(w),c.z+r*.5*S(w)))
    return tube(P,.011,m)
def phone(p,rz=0,hs=True,c=(.50,.03,.03)):
    'old table telephone with a dial'
    e=emp(p);e.rotation_euler[2]=rz;m=M(c,.22);gd=M((.75,.55,.25),.25,me=1);o=pb((.62,.56,.10),(0,0,.05),m,e,.04);b=mesh([(-.28,-.25,.1),(.28,-.25,.1),(.28,.25,.1),(-.28,.25,.1),(-.17,-.02,.36),(.17,-.02,.36),(.17,.2,.36),(-.17,.2,.36)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],m,bev=.03,smooth=True);b.parent=e
    d=emp((0,-.155,.235),e);d.rotation_euler[0]=.72
    o=cyl((0,0,0),.165,.03,M(IV,.35),rot=(0,0,0));o.parent=d;o=cyl((0,0,.022),.150,.02,gd);o.parent=d;o=cyl((0,0,.035),.065,.02,M(IV,.4));o.parent=d
    for i in range(10):t=-.6+i*.52;o=cyl((.108*C(t),.108*S(t),.034),.023,.006,M((.02,.02,.02),.5));o.parent=d
    for a in(-1,1):pb((.05,.10,.12),(.15*a,.09,.40),gd,e,.015)
    h=None
    if hs:h=handset(c);h.parent=e;h.location=(0,.09,.50);h.rotation_euler=(0,PI/2,0);h.rotation_euler=Matrix(((0,0,1),(-1,0,0),(0,-1,0))).to_euler()
    return e,h
def wallpaper(c,c2,f=2.2):
    m=M(c,.8);t,b=nodes(m);g=t.nodes.new('ShaderNodeNewGeometry');s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(g.outputs['Position'],s.inputs[0]);u=mth(t,'FRACT',mth(t,'MULTIPLY',mth(t,'ADD',s.outputs[0],s.outputs[1]),f));a=mth(t,'ABSOLUTE',mth(t,'SUBTRACT',u,.5))
    w=mth(t,'FRACT',mth(t,'MULTIPLY',s.outputs[2],f));dd=mth(t,'ADD',mth(t,'ABSOLUTE',mth(t,'SUBTRACT',w,.5)),a);k=mth(t,'MAXIMUM',mth(t,'GREATER_THAN',a,.465),mth(t,'LESS_THAN',dd,.13));x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';t.links.new(k,x.inputs[0]);x.inputs[6].default_value=(*c,1);x.inputs[7].default_value=(*c2,1);t.links.new(x.outputs[2],b.inputs['Base Color']);return m
WOOD=lambda a=(.16,.075,.035):M(a,.38,c2=[x*.55 for x in a],cs=3,bump=.15,sc_=14)
def floorb(x0,x1,y0,y1,w=.34):
    a,b=WOOD((.19,.09,.042)),WOOD((.15,.07,.033));n=int((x1-x0)/w)
    for i in range(n+1):
        y=y0-R.random()*2
        while y<y1:L=R.uniform(1.6,3);box((x0+i*w,y+L/2,-.05),(w-.012,L-.012,.1),R.choice((a,b)),None,.006);y+=L
def lampshade(p,e=40,c=(1,.62,.28),r=.3):
    lk(cyl((p[0],p[1],p[2]),r,.34,M((.95,.70,.38),.9,em=2.2,ec=(1,.55,.20)),r2=r*.62),None);light('POINT',(p[0],p[1]-.05,p[2]-.05),e,c,.18)
def frame(p,w,h,c,ry=0):
    x,y,z=p;box((x,y,z),(w,.07,h),WOOD((.22,.12,.05)),None,.015);box((x,y-.03,z),(w-.14,.03,h-.14),M((.75,.68,.55),.9),None,.002);box((x,y-.045,z-.05),(w-.3,.02,h*.35),M(c,.9),None,.002);ball((x+w*.12,y-.05,z+h*.15),(w*.10,.01,w*.10),M((.85,.55,.2),.9),sub=3)
RED=(.50,.03,.03)
def hall(mom=False):
    world((.02,.03,.07),.35);wp=wallpaper((.20,.17,.10),(.30,.20,.09));wn=WOOD((.13,.055,.026));floorb(-2.4,2.4,-6,9)
    for a in(-1,1):
        box((2.45*a,1.5,3.2),(.1,16,3.4),wp,None,0);box((2.42*a,1.5,.8),(.12,16,1.6),wn,None,0);box((2.36*a,1.5,1.62),(.14,16,.09),wn,None,.02);box((2.36*a,1.5,.12),(.12,16,.24),wn,None,.02)
        for i in range(12):box((2.36*a,-5+i*1.15,.85),(.05,.85,1.05),WOOD((.17,.075,.035)),None,.03)
    box((0,1.5,4.75),(5,16,.1),M((.16,.12,.08),.9),None,0)
    for a in(-1,1):box((1.62*a,8,2.4),(1.75,.14,4.8),wp,None,0);box((1.62*a,7.95,.8),(1.75,.14,1.6),wn,None,0);box((.80*a,7.9,1.72),(.18,.24,3.5),WOOD((.24,.12,.055)),None,.02)
    box((0,8,4.15),(1.7,.14,1.3),wp,None,0);box((0,7.9,3.5),(1.8,.24,.2),WOOD((.24,.12,.055)),None,.02)
    box((0,11.5,2),(8,.1,6),M((.35,.18,.06),.9,em=.35 if mom else .03,ec=(1,.45,.14)),None,0);box((0,9.8,-.05),(6,3.6,.1),wn,None,0)
    d=emp((-.72,7.95,0));o=pb((1.42,.10,3.4),(.71,0,1.7),WOOD((.20,.09,.04)),d,.02)
    for z,hh in((.95,1.3),(2.45,1.2)):pb((1.0,.05,hh),(.71,-.05,z),WOOD((.26,.12,.055)),d,.03)
    lk(ball((1.28,-.12,1.65),.06,M((.75,.55,.25),.25,me=1)),d)
    frame((-2.36,3.2,2.9),.1,.1,(.1,.2,.2));runner=M((.28,.035,.04),.95,c2=(.20,.025,.03),cs=8);box((0,2,.012),(1.7,11,.025),runner,None,.005)
    for a in(-1,1):box((.72*a,2,.02),(.06,11,.025),M((.55,.36,.12),.9),None,.003)
    for y,a in((5.2,-1),(1.6,1)):
        cyl((2.28*a,y,3.0),.10,.05,M((.6,.42,.2),.3,me=1),rot=(0,PI/2,0));cyl((2.14*a,y,3.15),.10,.28,M((1,.7,.35),.8,em=6,ec=(1,.58,.22)),r2=.14);light('POINT',(2.0*a,y,3.2),26,(1,.58,.26),.12)
    return d
def table(p):
    x,y,z=p;w=WOOD((.26,.12,.05));box((x,y,z-.05),(1.25,.85,.10),w,None,.025);box((x,y,z-.22),(1.05,.68,.24),w,None,.015)
    for a in(-1,1):
        for b in(-1,1):box((x+.5*a,y+.3*b,(z-.1)/2),(.10,.10,z-.1),w,None,.02)
    ball((x,y-.36,z-.22),.035,M((.75,.55,.25),.25,me=1));lathe([(.0,.012),(.33,.012),(.35,.0)],(x,y,z),M((.75,.70,.60),.95))
def room(wc,wc2,plants=True,win=True,lights=True):
    'a corner of a living room'
    world((.02,.03,.07),.3);floorb(-4,4,-4,3);box((0,3,2.4),(9,.1,5),wallpaper(wc,wc2),None,0);box((-3.4,0,2.4),(.1,8,5),wallpaper(wc,wc2),None,0);w=WOOD((.20,.10,.045));box((0,2.92,.16),(9,.08,.32),w,None,.02);box((0,0,4.8),(9,8,.1),M((.45,.38,.28),.9),None,0);box((0,2.9,4.65),(9,.14,.16),w,None,.03)
    if win:
        x=1.75;box((x,2.95,2.75),(1.5,.06,1.9),M((.03,.06,.16),.2,em=.5,ec=(.10,.20,.55)),None,0)
        for dx in(-.75,0,.75):box((x+dx,2.88,2.75),(.09,.10,1.9),M((.6,.55,.45),.6),None,.01)
        for dz in(-.95,0,.95):box((x,2.88,2.75+dz),(1.6,.10,.09),M((.6,.55,.45),.6),None,.01)
        for a in(-1,1):
            for k in range(5):box((x+a*(.80+.10*k),2.78+.03*(k%2),2.7),(.11,.09,2.4),M((.35,.09,.07),.95),None,.04)
    for z in(2.55,3.25):
        box((-1.55,2.78,z),(1.7,.38,.07),w,None,.015);x=-2.3
        while x<-.85:
            q=R.uniform(.07,.13);h=R.uniform(.34,.52)
            if R.random()<.75:box((x,2.76,z+.035+h/2),(q-.008,.28,h),M(R.choice(((.35,.08,.05),(.06,.20,.20),(.45,.30,.08),(.10,.12,.28),(.45,.38,.28),(.13,.22,.09))),.7),None,.01)
            x+=q
    if plants:
        cyl((-.95,2.72,3.43),.12,.24,M((.55,.22,.10),.8),r2=.15)
        for i in range(16):t=i*2.4;lock((-.95,2.72,3.5),(-.95+.33*C(t),2.66+.22*S(t),3.62+.22*(i%3)*.5-.1*(i%2)),(0,0,.12),.035,M((.07,.22,.06),.6),None)
    if lights:
        for i in range(15):x=-3.2+i*.47;z=4.42-.16*abs(S(i*.78));ball((x,2.80,z),.045,M((1,.8,.5),.5,em=14,ec=(1,.62,.25)),sub=2)
        tube([(-3.2+i*.1,2.82,4.47-.16*abs(S(i*.1/.47*.78))) for i in range(68)],.008,M((.03,.04,.03)))
def houseX(x,y,c,lit=(0,1),w=5,d=4,h=2.9,porch=True,gable=True,rz=0):
    'a wooden house with boards, porch, roof tiles and lit windows'
    o0=set(bpy.data.objects);wl=M(c,.8);tr=M((.55,.53,.48),.7);Y=M((1,.72,.32),.5,em=5,ec=(1,.56,.17));K=M((.02,.03,.06),.15);rf=M((.045,.045,.06),.9);f=-d/2
    box((0,0,h/2),(w,d,h),wl,None,0)
    for i in range(int(h/.22)):box((0,f-.01,.11+i*.22),(w+.03,.05,.205),wl,None,.01,rot=(.10,0,0))
    for i,(wx) in enumerate((-w*.30,w*.30)):
        on=i in lit;box((wx,f-.05,1.65),(1.0,.05,1.15),Y if on else K,None,0)
        for dx in(-.5,0,.5):box((wx+dx,f-.08,1.65),(.07,.07,1.22),tr,None,.008)
        for dz in(-.58,0,.58):box((wx,f-.08,1.65+dz),(1.1,.07,.07),tr,None,.008)
        if on:light('AREA',(wx,f-.3,1.6),14,(1,.55,.2),.8,(wx,f-4,-.5))
    box((0,f-.05,1.1),(.85,.08,2.1),M((.30,.05,.04),.5),None,.02);box((0,f-.10,1.65),(.5,.03,.5),Y,None,0)
    for a in(-1,1):box((.48*a,f-.08,1.12),(.10,.09,2.2),tr,None,.01);box((w/2*a,f-.02,h/2),(.14,.14,h),tr,None,.01)
    V=[(-w/2-.35,-d/2-.4,h-.1),(w/2+.35,-d/2-.4,h-.1),(w/2+.35,d/2+.4,h-.1),(-w/2-.35,d/2+.4,h-.1),(-w/2-.35,0,h+1.7),(w/2+.35,0,h+1.7)]
    mesh(V,[(0,1,5,4),(2,3,4,5)],rf,th=.12);mesh([(-w/2,-d/2,h-.1),(-w/2,d/2,h-.1),(-w/2,0,h+1.55)],[(0,1,2)],wl);mesh([(w/2,-d/2,h-.1),(w/2,d/2,h-.1),(w/2,0,h+1.55)],[(0,1,2)],wl)
    for j in range(8):
        q=(j+.3)/8.3
        for i in range(int(w/.42)+2):box((-w/2-.25+i*.42+(j%2)*.2,-(d/2+.4)*(1-q),h-.1+1.8*q+.05),(.39,.34,.05),M((.05,.05,.065) if (i*7+j)%3 else (.07,.06,.07),.9) if i<2 and j<2 else rf,None,.01,rot=(.69,0,0))
    box((w*.28,.5,h+1.5),(.55,.55,1.5),M((.25,.09,.06),.9),None,.02)
    if porch:
        box((0,f-.75,.10),(w,1.5,.2),WOOD((.25,.17,.11)),None,.01);box((0,f-.75,h-.25),(w+.3,1.7,.12),tr,None,.02)
        for i in range(4):px=-w/2+.1+i*(w-.2)/3;box((px,f-1.42,h/2),(.14,.14,h-.4),tr,None,.015)
        for a in(-1,1):
            box((a*w/3,f-1.42,.85),(w/3-.1,.07,.08),tr,None,.01)
            for i in range(9):box((a*w/3-w/6+.1+i*(w/3-.2)/8,f-1.42,.5),(.05,.05,.7),tr,None,0)
        light('POINT',(0,f-.6,h-.5),30,(1,.62,.28),.1)
        for k in range(3):box((0,f-1.7-.3*k,.03-.0*k),(1.3,.34,.24-.07*k),WOOD((.25,.17,.11)),None,.01)
    e=emp((x,y,0));e.rotation_euler[2]=rz
    for o in set(bpy.data.objects)-o0-{e}:
        if o.parent is None:o.parent=e
def pines(n,y0,y1,x0,x1,m0=.0,hs=(6,11),skip=None,seed=5):
    g=random.Random(seed)
    for i in range(n):
        x,y=g.uniform(x0,x1),g.uniform(y0,y1)
        if skip and skip(x,y):continue
        q=min(1,max(0,(y-y0)/(y1-y0+.01)*.8+m0));c=[a+(b-a)*q for a,b in zip((.018,.045,.035),(.045,.075,.15))];pine(x,y,0,g.uniform(*hs),M(c,.95,em=.10*q+.01,ec=(.12,.22,.55)),M((.05,.03,.02),.9))
def nightsky():
    world((.020,.045,.14),.9);light('SUN',(0,0,10),.9,(.40,.55,1),.05,(4,7,0))
    sky=M((0,0,0),1,em=1);t,b=nodes(sky);g=t.nodes.new('ShaderNodeNewGeometry');s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(g.outputs['Position'],s.inputs[0]);r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.045,.085,.22,1);r.color_ramp.elements[1].color=(.006,.012,.05,1);t.links.new(mth(t,'DIVIDE',s.outputs[2],45),r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Emission Color']);o=box((0,75,20),(260,.1,90),sky,None,0);o.visible_shadow=False
    st=M((1,1,1),1,em=3);g=random.Random(2)
    for i in range(70):ball((g.uniform(-45,45),73,g.uniform(18,62)),g.uniform(.05,.13),st,sub=1)
def streetlamp(x,y,e=260,a=1):
    k=M((.03,.035,.04),.4,me=.7);cyl((x,y,2.3),.07,4.6,k);cyl((x,y,.2),.14,.4,k);tube([(x,y,4.55),(x+.35*a,y,4.85),(x+.85*a,y,4.85)],.05,k);cyl((x+.95*a,y,4.80),.30,.16,k,r2=.10);ball((x+.95*a,y,4.70),(.17,.17,.08),M((1,.8,.5),.4,em=40,ec=(1,.66,.30)),sub=3);light('SPOT',(x+.95*a,y,4.6),e,(1,.66,.32),.12,(x+.95*a,y,0));l=[o for o in bpy.data.objects if o.type=='LIGHT'][-1].data
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.data.type=='SPOT':o.data.spot_size=2.1;o.data.spot_blend=.9
def boothX(x,y,rz=0,lit=True):
    'street telephone box, our own design: teal, round roof, moon on top'
    o0=set(bpy.data.objects);t=M((.035,.26,.25),.35);iv=M(IV,.5)
    box((0,0,.08),(1.75,1.75,.16),M((.25,.24,.23),.8),None,.03);box((0,0,.20),(1.6,1.6,.10),t,None,.02)
    for a in(-1,1):
        for b in(-1,1):box((.74*a,.74*b,1.85),(.14,.14,3.3),t,None,.03)
    for z in(.70,1.55,2.40,3.20):
        box((0,.74,z),(1.4,.05,.06),t,None,.008)
        for a in(-1,1):box((.74*a,0,z),(.05,1.4,.06),t,None,.008)
    box((0,.74,.45),(1.4,.06,.5),t,None,.01)
    for a in(-1,1):box((.74*a,0,.45),(.06,1.4,.5),t,None,.01)
    box((0,0,3.62),(1.7,1.7,.36),t,None,.04);box((0,-.87,3.63),(1.25,.03,.24),M((1,.85,.55),.5,em=2.6,ec=(1,.72,.35)),None,.01);text('PHONE',(0,-.892,3.625),.22,M((.03,.10,.10),.6),(PI/2,0,0));cyl((0,0,3.92),.80,.24,t,r2=.35);ball((0,0,4.18),.17,M((1,.9,.65),.5,em=5,ec=(1,.8,.45)),sub=3)
    box((0,0,3.42),(1.1,1.1,.05),M((1,.9,.7),.5,em=5,ec=(1,.78,.45)),None,0)
    if lit:light('POINT',(0,-.1,3.2),75,(1,.74,.42),.3)
    box((.35,.62,2.0),(.55,.18,.85),M((.04,.04,.05),.3,me=.5),None,.03);box((.35,.52,2.1),(.3,.04,.3),M(IV,.4),None,.01)
    e=emp((x,y,0));e.rotation_euler[2]=rz
    for o in set(bpy.data.objects)-o0-{e}:
        if o.parent is None:o.parent=e
def grass(x0,x1,y0,y1,n,m,h=.28):
    scatter(([(-.02,0,0),(.02,0,0),(0,0,h)],[(0,1,2)]),[(R.uniform(x0,x1),R.uniform(y0,y1),0,R.uniform(.5,1.3),R.uniform(0,PI),R.uniform(-4,4)) for _ in range(n)],m)
def cset(p,to,lens,fs=None,fo=None):
    global CAM
    if sc.camera is None:cam(p,to,lens)
    c=sc.camera;c.location=p;c.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler();c.data.lens=lens
    if fs:c.data.dof.use_dof=True;c.data.dof.aperture_fstop=fs;c.data.dof.focus_distance=(Vector(fo or to)-Vector(p)).length
def ez(x):x=max(0,min(1,x));return x*x*(3-2*x)
def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def shake(t,k=.006):return Vector((k*S(t*2.1)+k*.6*S(t*5.3),0,k*S(t*2.7+1)+k*.5*S(t*6.1)))
def holdear(m,i,hs):
    'hand i holds the handset at the ear; the handset follows the head'
    a=(-1,1)[i];hs.parent=m.head;hs.location=(.47*a,-.10,.24);hs.rotation_euler=(.22,0,PI/2*a*1.0-.25*a)
    b=Vector((.66*a,-.14,1.22));return b
def hand(m,i,hs):
    a=(-1,1)[i];bpy.context.view_layer.update();p=m.body.matrix_world.inverted()@(m.head.matrix_world@Vector((.60*a,-.12,.20)));m.arm(i,p,(a*.9,-.25,-.9))
D0,D1=SH[SHOT];DUR=D1-D0
exec(open('shots.py').read())
build,pose=SHOTS[SHOT];ctx=build()
for f in FR:
    t=f/FPS-D0;pose(ctx,t,max(0,min(1,t/DUR)));sc.render.filepath=f'{OUT}/f{f:04d}.png';bpy.ops.render.render(write_still=True)

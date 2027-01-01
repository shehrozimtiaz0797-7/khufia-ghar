def b_town():
    nightsky();AS=M((.030,.034,.050),.55,c2=(.045,.05,.065),cs=2);SW=M((.20,.20,.22),.85);GR=M((.025,.06,.03),.95,c2=(.018,.045,.03),cs=2)
    box((0,20,-.12),(90,90,.1),GR,None,0);box((0,8,-.05),(4.2,70,.1),AS,None,0)
    for a in(-1,1):box((2.75*a,8,-.0),(1.2,70,.14),SW,None,.02)
    for i in range(26):box((0,-16+i*2.4,.005),(.13,1.2,.01),M((.75,.55,.15),.7),None,0)
    for i,(x,y,c,l) in enumerate(((-7.4,6,(.26,.16,.13),(0,1)),(7.6,9,(.14,.20,.26),(0,)),(-7.6,15.5,(.20,.24,.18),(1,)),(7.8,18.5,(.30,.26,.18),(0,1)),(-7.8,25,(.20,.16,.26),(0,1)),(8,28,(.24,.14,.12),(0,1)))):houseX(x,y,c,l,rz=(PI/2 if x<0 else -PI/2))
    boothX(-2.75,1.2,rz=.5);m=Man(-2.75,1.2,.5,'man');h=handset((.03,.03,.035));holdear(m,1,h);hand(m,1,h);m.face('O');Man(2.7,.6,-.5,'dad').face('smile')
    for y,a in((-1.5,-1),(6.5,1),(14,-1),(22,1)):streetlamp(3.2*(1 if a<0 else -1),y,300,a)
    # clock tower at the end of the street
    br=M((.24,.11,.08),.85,c2=(.18,.08,.06),cs=5);tr=M((.5,.48,.43),.7);box((0,43,6),(5,5,13),br,None,.05);box((0,43,12.6),(5.8,5.8,.5),tr,None,.05);cyl((0,43,15.2),3.9,4.8,M((.05,.06,.08),.8),r2=.05,v=4,rot=(0,0,PI/4))
    cyl((0,40.4,9.9),1.75,.12,M((1,.93,.75),.5,em=3.2,ec=(1,.85,.55)),rot=(PI/2,0,0));light('SPOT',(0,31,2),2600,(1,.6,.3),.5,(0,43,8));K=M((.02,.02,.02));box((0,40.3,10.5),(.14,.05,1.2),K,None,0);box((0,40.3,10.75),(.10,.05,1.5),K,None,0,rot=(0,-.10,0))
    for i in range(12):t=i*PI/6;box((1.45*S(t),40.3,9.9+1.45*C(t)),(.10,.05,.3),K,None,0,rot=(0,t,0))
    pines(120,34,60,-42,42,.3,(9,16),lambda x,y:abs(x)<5 and y<50);pines(26,2,32,-22,-12,0,(6,10));pines(26,2,32,12,22,0,(6,10),seed=8);grass(-6,-3.4,-4,8,2200,M((.05,.12,.05),.9));grass(3.4,6,-4,8,1800,M((.05,.12,.05),.9))
def p_town(c,t,u):
    e=ez(u);cset(mix((1.3,-8.2,6.2),(.5,-5.8,3.5),e),mix((-.3,18,4.4),(-.25,18,4.3),e),25)
def b_booth():
    nightsky();SW=M((.20,.20,.22),.85);box((0,20,-.12),(90,60,.1),M((.025,.06,.03),.95),None,0);box((0,-.5,-.05),(30,4.2,.12),SW,None,0)
    for i in range(14):box((-9+i*1.4,-.5,.015),(.02,4.2,.01),M((.05,.05,.06)),None,0)
    boothX(0,0);houseX(-5.4,10,(.26,.16,.13),(0,1));houseX(4.6,12,(.14,.20,.26),(0,1));streetlamp(3.2,2.6,200,-1);pines(70,18,34,-24,24,.3,(8,14));grass(-7,7,1.7,6,4200,M((.05,.12,.05),.9))
    m=Man(.0,-.05,.18,'man');h=handset((.03,.03,.035));holdear(m,1,h);hand(m,1,h);light('AREA',(-.5,-2.4,2.6),16,(1,.75,.5),.8,(0,0,2.2));return m,h
def p_booth(c,t,u):
    m,h=c;m.face('O' if t>1.0 else 'o',.25,.05 if t>1 else .02,wide=1.15 if t>1 else 1);m.head.rotation_euler=(.03*S(t*2),0,-.10+.12*ez(u));m.body.location.z=1+.008*S(t*4);hand(m,1,h);m.arm(0,(-.62,-.35,.25))
    cset(Vector(mix((-1.5,-5.6,2.1),(-.7,-3.7,2.45),ez(u)))+shake(t),mix((0,0,2.25),(0,0,2.5),ez(u)),34,2.0,(0,-.3,2.4))
def b_clock():
    world((.02,.03,.07),.4);box((0,1,2),(9,.1,9),wallpaper((.20,.17,.10),(.30,.20,.09)),None,0);w=WOOD((.22,.10,.045));g=M((.78,.56,.24),.25,me=1)
    e=emp((0,.8,2));cyl((0,.80,2),.92,.16,w,bev=.05,rot=(PI/2,0,0));o=bpy.ops.mesh.primitive_torus_add(location=(0,.70,2),rotation=(PI/2,0,0),major_radius=.80,minor_radius=.055,major_segments=64);add(bpy.context.object,g)
    cyl((0,.72,2),.78,.04,M((.85,.76,.58),.6),rot=(PI/2,0,0));K=M((.03,.02,.02),.5)
    for i,n in enumerate(('XII','I','II','III','IIII','V','VI','VII','VIII','IX','X','XI')):t=i*PI/6;text(n,(.60*S(t),.690,2+.60*C(t)),.15,K,(PI/2,0,0))
    for i in range(60):t=i*PI/30;box((.72*S(t),.695,2+.72*C(t)),(.010,.01,.04 if i%5 else .055),K,None,0,rot=(0,t,0))
    hh=emp((0,.675,2));mm=emp((0,.66,2));ss=emp((0,.645,2));o=pb((.045,.012,.42),(0,0,.17),K,hh,.01);o=pb((.030,.012,.62),(0,0,.26),K,mm,.01);pb((.010,.010,.68),(0,0,.24),M((.6,.04,.03),.5),ss,.002);cyl((0,.64,2),.045,.05,g,rot=(PI/2,0,0))
    box((0,.75,.75),(.95,.2,.9),w,None,.05);box((0,.64,.72),(.7,.03,.65),M((.02,.015,.01),.2),None,.01);pe=emp((0,.58,1.25));tp=pb((.02,.02,.55),(0,0,-.3),g,pe,.003);b=cyl((0,0,-.62),.12,.03,g,rot=(PI/2,0,0));b.parent=pe
    light('AREA',(-2.2,-2.2,3.6),120,(1,.60,.28),.7,(0,.8,1.9));light('AREA',(2.6,-1.5,1.2),26,(.35,.5,1),.8,(0,.8,2));return hh,mm,ss,pe
def p_clock(c,t,u):
    hh,mm,ss,pe=c;k=min(1,max(0,(t-.45)/.10));mm.rotation_euler[1]=-.105+.105*(k+.25*S(PI*k));hh.rotation_euler[1]=-.01+.01*k;ss.rotation_euler[1]=-.3+min(.3,int(t*6)*.105);pe.rotation_euler[1]=.35*S(t*5)
    cset(Vector(mix((-.75,-3.3,1.75),(-.35,-2.35,1.95),ez(u)))+shake(t,.008),(0,.8,1.9),42,2.2,(0,.7,2))
def b_bed():
    room((.045,.075,.15),(.06,.10,.20),True,True,True)
    for o in list(bpy.data.objects):
        if o.type=='LIGHT':pass
    w=WOOD((.20,.10,.05));box((.0,1.5,.45),(3.0,2.2,.5),w,None,.03);box((0,1.45,.80),(2.9,2.15,.32),M((.50,.47,.42),.9),None,.10);box((.0,1.2,.98),(3.0,1.8,.14),knit((.10,.16,.34),5,.7),None,.06)
    for a in(-1,1):box((.85*a,2.35,1.15),(1.1,.5,.45),M((.62,.58,.52),.95),None,.16)
    box((-2.35,2.2,.55),(.9,.8,1.1),w,None,.03);frame((0,2.92,3.3),1.1,1.3,(.08,.25,.25))
    m=Man(0,.35,0,'boy');m.root.location=(0,.15,.0);tr=emp((0,-.56,.30),m.body);lathe([(0,.0),(.34,.0),(.37,.03),(.36,.035)],(0,0,0),M((.75,.72,.66),.3)).parent=tr
    lathe([(0,.03),(.17,.03),(.22,.20)],(0,0,0),M((.55,.16,.12),.7)).parent=tr
    for i in range(4):o=lathe([(0,.1),(.24-.055*i,.06),(.25-.055*i,.02),(.20-.055*i,-.02),(0,-.02)],(0,0,.24+.07*i),M((.85,.70,.60),.6));o.parent=tr
    for a,s_ in((-1,'1'),(1,'8')):o=text(s_,(.075*a,-.02,.60),.26,M((.95,.55,.12),.4),(PI/2,0,0));o.data.extrude=.025;o.data.bevel_depth=.008;o.parent=tr;q=ball((.075*a,-.02,.76),(.022,.022,.05),M((1,.6,.2),.5,em=45,ec=(1,.55,.15)),sub=3);q.parent=tr
    l=bpy.data.lights.new('l','POINT');l.energy=16;l.color=(1,.55,.22);l.shadow_soft_size=.06;o=bpy.data.objects.new('l',l);bpy.context.collection.objects.link(o);o.parent=tr;o.location=(0,-.14,.80)
    light('AREA',(1.8,1.6,4.0),60,(.30,.45,1),1.2,(0,.2,1.5));light('AREA',(-2.5,-2.6,3.6),34,(.42,.5,1),1.4,(0,.3,1.9));light('POINT',(-2.3,2.0,1.7),30,(1,.6,.28),.15);return m,tr,l
def p_bed(c,t,u):
    m,tr,l=c;m.arm(0,(-.20,-.54,.24),(-.9,.3,-.6));m.arm(1,(.20,-.54,.24),(.9,.3,-.6));l.energy=16*(1+.12*S(t*23)+.08*S(t*37));m.body.location.z=1+.008*S(t*4);k=ez((t-.45)/.25)
    m.head.rotation_euler=(.20*(1-k),0,.28*k);m.face('smile' if t<.5 else 'flat',.0 if t<.5 else .22,.0 if t<.5 else .02,blink=.18<t<.26,look=(k*.8,0 if k else -.5))
    cset(Vector(mix((.9,-3.9,2.25),(.45,-3.2,2.2),ez(u)))+shake(t),(0,0,1.9),36,2.2,(0,-.3,2.1))
def b_sis():
    room((.34,.20,.19),(.44,.28,.22));m=Man(-.1,.3,.25,'sis');h=handset((.80,.62,.50));holdear(m,0,h);hand(m,0,h);box((2.0,1.9,.55),(.9,.9,1.1),WOOD((.24,.12,.055)),None,.03);cyl((2.0,1.9,1.35),.05,.5,M((.7,.5,.25),.3,me=1));lampshade((2.0,1.9,1.78),60)
    box((-2.0,1.6,.5),(2.4,1.2,1.0),knit((.13,.30,.28),5,.7),None,.15);box((-2.0,2.1,1.1),(2.4,.45,1.2),knit((.13,.30,.28),5,.7),None,.15)
    light('AREA',(2.4,-2.6,3.6),110,(1,.68,.40),1.2,(0,.3,2));light('AREA',(-2.8,-1.6,2.6),30,(.9,.45,.6),1,(0,.3,2));cord((-.55,.1,2.0),(-1.5,.0,.6),M((.80,.62,.50),.4),.1);return m,h
def p_sis(c,t,u):
    m,h=c;g=t>.95;m.body.location.z=1+(.06*abs(S((t-.95)*9)) if g else .008*S(t*4));m.head.rotation_euler=(.02+.03*S(t*6),.06*S(t*3.0),-.20+.10*S(t*2));m.face('grin' if g else 'o',.10 if g else .05,.05 if g else .02,blink=.55<t<.63,look=(.5 if t<.9 else 0,0),wide=1.12 if g else 1);hand(m,0,h);m.arm(1,(.45,-.55,.75+.05*S(t*9)) if g else (.72,-.25,.05),(.9,0,-.7))
    cset(Vector(mix((.5,-3.5,2.35),(.2,-2.7,2.45),ez(u)))+shake(t),(-.03,.2,2.2),36,2.0,(0,0,2.4))
def b_dad():
    room((.10,.15,.10),(.16,.21,.12),True,True,False);m=Man(.1,.3,-.25,'dad');h=handset((.03,.03,.035));holdear(m,1,h);hand(m,1,h);box((-1.9,1.9,.55),(.9,.9,1.1),WOOD((.24,.12,.055)),None,.03);cyl((-1.9,1.9,1.35),.05,.5,M((.7,.5,.25),.3,me=1));lampshade((-1.9,1.9,1.78),70)
    light('AREA',(-2.6,-2.2,3.2),80,(1,.60,.30),1.0,(0,.3,2));light('AREA',(2.8,-1.0,2.8),40,(.30,.45,1),1,(0,.3,2));cord((.62,.1,2.0),(1.5,.0,.6),M((.03,.03,.035),.4),.1);return m,h
def p_dad(c,t,u):
    m,h=c;m.head.rotation_euler=(.06,0,.14-.05*u);m.body.location.z=1+.008*S(t*4);m.face('flat' if t<.5 else 'sad',.30,.0,blink=.42<t<.50,look=(-.6 if t>.5 else 0,0));hand(m,1,h);m.arm(0,(-.72,-.1,-.1))
    cset(Vector(mix((-.55,-3.3,2.3),(-.30,-2.6,2.4),ez(u)))+shake(t),(.05,.2,2.25),36,2.0,(0,0,2.4))
def b_road():
    nightsky();AS=M((.030,.034,.050),.5,c2=(.045,.05,.065),cs=2);box((0,20,-.16),(90,90,.1),M((.025,.05,.03),.95,c2=(.03,.04,.025),cs=1.5),None,0);box((0,8,-.07),(5,60,.1),AS,None,0)
    for a in(-1,1):box((2.3*a,8,-.01),(.12,60,.01),M((.55,.55,.52),.8),None,0)
    for a in(-1,1):tube([(a*.75+a*.0+.5*S((y+3)*.22),y,.0) for y in [(-3+i*.5) for i in range(24)]],.055,M((.008,.008,.010),.7))
    WTE=M((.78,.75,.68),.6);RDD=M((.60,.05,.03),.5);w=WOOD((.3,.2,.12))
    for a in(-1,1):box((1.55*a,5,.75),(.14,.14,1.6),w,None,.02);box((1.55*a,5,.04),(.3,1.2,.10),w,None,.02);ball((1.55*a,4.95,1.72),.14,M((1,.35,.05),.3,em=12,ec=(1,.25,.03)),sub=3)
    for z in(.72,1.25):
        box((0,4.9,z),(3.7,.08,.34),WTE,None,.01)
        for i in range(7):mesh([(-1.75+i*.55,4.85,z-.165),(-1.48+i*.55,4.85,z-.165),(-1.28+i*.55,4.85,z+.165),(-1.55+i*.55,4.85,z+.165)],[(0,1,2,3)],RDD,th=.008)
    box((0,4.82,1.95),(2.3,.08,.80),M((.75,.48,.05),.6),None,.02);text('ROAD',(0,4.77,2.11),.34,M((.02,.02,.02)),(PI/2,0,0));text('CLOSED',(0,4.77,1.78),.34,M((.02,.02,.02)),(PI/2,0,0))
    for a in(-1,1):box((.85*a,4.92,1.6),(.09,.06,1.3),w,None,.01)
    pines(46,0,34,-16,-3.9,.0,(6,11));pines(46,0,34,3.9,16,.0,(6,11),seed=9);pines(50,36,55,-30,30,.5,(9,15));grass(-4.5,-2.5,-3,9,2500,M((.05,.12,.05),.9));grass(2.5,4.5,-3,9,2500,M((.05,.12,.05),.9))
    a=[];
    for s in(-1,1):light('SPOT',(s*.8,-3.6,.9),900,(1,.88,.66),.08,(s*.3,5,1.2))
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.data.type=='SPOT':o.data.spot_size=.75;o.data.spot_blend=.8
    for s in(-1,1):light('POINT',(1.55*s,4.7,1.8),12,(1,.25,.03),.1);a.append([o for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='POINT'][-1].data)
    return [o.data for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='POINT']
def p_road(c,t,u):
    for i,l in enumerate(c):l.energy=40 if (int(t*5)+i)%2 else 3
    cset(Vector(mix((.5,-3.6,1.5),(.15,-.6,1.75),ez(u)))+shake(t,.012),(0,5,1.75),30,4,(0,4.8,1.8))
def rig(dark=1):
    light('AREA',(-1.6,-2.8,3.8),70*dark,(1,.62,.32),.9,(0,0,2.0));light('AREA',(1.9,2.6,3.2),60*dark,(.32,.45,1),.6,(0,0,2.2));light('AREA',(-1.9,4.2,2.6),55*dark,(1,.50,.20),.8,(1.5,7,1.6))
def b_ring():
    hall();rig(.45);table((1.45,1.0,1.35));e,h=phone((1.45,.95,1.37),-.35);light('SPOT',(.4,-.9,4.2),420,(1,.62,.32),.12,(1.45,.95,1.4));
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.data.type=='SPOT':o.data.spot_size=.6;o.data.spot_blend=.8
    m=Man(-.35,-.95,-.62,'boy');return e,h,m
def p_ring(c,t,u):
    e,h,m=c;r=(t%.9)<.62;k=.012 if r else 0;h.location=(k*S(t*95),.09,.50+abs(k*1.6*S(t*70)));e.rotation_euler[2]=-.35+k*.5*S(t*83);m.face('flat')
    g=ez((t-.75)/.6);m.arm(1,mix((.75,-.3,.15),(.70,-.86,.62),g),(.9,.2,-.6));m.arm(0,(-.75,-.1,-.1));m.head.rotation_euler=(.18,0,-.1)
    cset(Vector(mix((.15,-2.35,2.35),(.45,-1.75,2.25),ez(u)))+shake(t,.01),(1.35,.9,1.62),34,2.0,(1.45,.8,1.6))
def b_talk():
    d=hall(SHOT in('door',));rig(1 if SHOT!='ecu' else .8);m=Man(0,0,0,'boy');h=handset(RED);holdear(m,1,h);hand(m,1,h);cb=cord((.60,-.02,2.0),(1.75,.35,1.5),M(RED,.3),.28);table((1.9,.5,1.35));phone((1.9,.45,1.37),-.35,False);mo=None
    if SHOT in('listen','red','ecu'):m.tears()
    rl=[o.data for o in bpy.data.objects if o.type=='LIGHT' and o.data.type=='AREA'];x=bpy.data.lights.new('r','AREA');x.size=1;x.color=(1,.03,.015);x.energy=0;o=bpy.data.objects.new('r',x);bpy.context.collection.objects.link(o);o.location=(-.9,-2.6,2.6);o.rotation_euler=(Vector((0,0,2.2))-o.location).to_track_quat('-Z','Y').to_euler()
    if SHOT=='door':mo=Man(.02,6.6,0,'mom');light('AREA',(.9,4.4,3.3),40,(1,.55,.28),.5,(0,6.6,2.2))
    return m,h,d,mo,rl,x
def p_talk(c,t,u):
    m,h,d,mo,rl,x=c;m.body.location.z=1+.010*S(t*5)
    if SHOT=='pick':
        k=ez(u);m.head.rotation_euler=(.05,0,-.25+.25*k);m.face('flat',.12,.01,look=(.5*(1-k),0));cset(Vector((-.5,-3.4,2.3))+shake(t),(.1,0,2.05),35,2.0,(0,-.3,2.3))
    if SHOT=='listen':
        m.head.rotation_euler=(.05+.03*S(t*3),.03*S(t*2),.08*S(t*1.4));g=t>.75;m.face('wob' if g else 'flat',.30 if g else .18,.02+.02*g,blink=.5<t<.58 or 1.35<t<1.43,wide=1.1 if g else 1)
        for o in m.tear:o.hide_render=t<.95;o.location.z=.285-.12*max(0,t-.95)
        cset(Vector(mix((-.35,-3.0,2.35),(-.12,-2.15,2.4),ez(u)))+shake(t),mix((.08,0,2.18),(.05,0,2.3),ez(u)),36,1.8,(0,-.3,2.35))
    if SHOT in('red','ecu'):
        g=SHOT=='ecu';k=ez((t-.1)/.35) if not g else 1;x.energy=62*k
        for l in rl:l.energy=l.energy if k==0 else 9
        m.head.rotation_euler=(.04,(.02 if g else 0)*S(t*31)*(t>.75),.03*S(t*2));wd=1.05+(.28*ez((t-.72)/.10) if g else 0);m.face('wob' if not g else ('O' if t>.74 else 'wob'),.36,.03+(.05 if g and t>.74 else 0),blink=(not g and .6<t<.68),look=(0,0) if not(g and t>1.1) else (-.9,0),wide=wd)
        for o in m.tear:o.location.z=.25-(.03 if g else 0)
        cset(Vector(mix((.0,-2.2,2.42),(0,-1.75,2.44),ez(u)) if not g else mix((.05,-1.62,2.44),(.0,-1.18,2.45),ez(u)))+shake(t,.008),(.04,0,2.34),38,1.8,(0,-.33,2.4))
    if SHOT=='door':
        for l in rl:l.energy=26
        d.rotation_euler[2]=1.75*ez((t+.25)/.75);mo.face('talk' if (.05<t<.25 or .4<t<.75) else 'smile');m.face('flat',.34,.03,look=(-.9,0),wide=1.22);m.head.rotation_euler=(.03,0,.10);mo.arm(0,(-.72,-.1,-.1));mo.arm(1,(.72,-.1,-.1));cset(Vector(mix((-1.35,-3.9,2.55),(-1.28,-3.3,2.55),ez(u)))+shake(t),(.22,2.5,2.25),38,4.5,(0,.5,2.3))
    hand(m,1,h)
def b_mom():
    d=hall(True);d.rotation_euler[2]=1.75;m=Man(0,7.3,0,'mom');light('AREA',(0,9.6,3.4),60,(1,.5,.18),1.0,(0,7.3,2.3));light('AREA',(-1.3,4.6,1.2),52,(1,.55,.30),.6,(0,7.3,2.3));light('AREA',(1.6,4.9,3.2),14,(.35,.5,1),.6,(0,7.3,2.3));return m
def p_mom(c,t,u):
    m=c;k=ez((t-.7)/.35);m.head.rotation_euler=(.02,.22*k,0);w=[(.05,.10),(.12,.25),(.33,.50)];tk=any(a<t<b for a,b in w);m.face('talk' if tk else ('grin' if t>.62 else 'smile'),-.05-.12*k,.01,wide=1+.16*k);m.arm(0,(-.16,-.46,.34),(-.9,.3,-.6));m.arm(1,(.16,-.46,.34),(.9,.3,-.6))
    cset(Vector(mix((.0,4.5,2.3),(0,5.55,2.40),ez(u)))+shake(t),(0,7.3,2.28),36,2.0,(0,7.0,2.35))
SHOTS={k:(globals()['b_'+k],globals()['p_'+k]) for k in('town','booth','clock','bed','sis','dad','road','ring','mom')}
for k in('pick','listen','red','ecu','door'):SHOTS[k]=(b_talk,p_talk)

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

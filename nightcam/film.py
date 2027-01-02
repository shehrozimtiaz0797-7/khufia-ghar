"""Nobody Leaves "night cameras":  python nightcam/film.py ITEM.json PLATES_DIR VOICE_DIR OUT_DIR  st | part A B | sound | info"""
import json,math,os,subprocess,sys
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1);W,H=1080,1920;IT=json.load(open(sys.argv[1]));PD,V,OD=[x.rstrip('/')+'/' for x in sys.argv[2:5]];CMD=sys.argv[5:];os.makedirs(OD,exist_ok=True)
fnt=lambda n:next((d+n for d in('/usr/share/fonts/truetype/google-fonts/',os.path.expanduser('~/.fonts/')) if os.path.exists(d+n)),None)
MO=next(p for p in('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',fnt('Poppins-Bold.ttf')) if p and os.path.exists(p));PB=fnt('Poppins-Bold.ttf')
w=json.load(open(V+'words.json'));SP=IT.get('speed',1.06)
for x in w:
    for q in x['words']:q[1]/=SP;q[2]/=SP
end=[x['words'][-1][1]+x['words'][-1][2] for x in w];gap=[.45,2.0,1.95,.55,1.45,.35,0];S=[];t=.35
for i in range(7):S.append(t);t+=end[i]+gap[i]
TEND=round(S[6]+end[6]+2.1,2);C=IT['cams'];C4=IT['cam4']
L=lambda n:cv2.resize(cv2.imread(f'{PD}{n}.png')[...,:3][...,::-1].astype(np.float32)/255,(W,H),interpolation=cv2.INTER_CUBIC)
nm=lambda k,i:f"{C[k]['room']}{C[k]['seq'][i]}"
I={n:L(n) for n in {f"{c['room']}{q}" for c in C for q in c['seq']}|{f"desk{q}" for q in C4['seq']}};MK={f'desk{q}':cv2.resize(cv2.imread(PD+(f'deskmask{q}.png' if os.path.exists(PD+f'deskmask{q}.png') else 'deskmask.png'))[...,:3][...,::-1].astype(np.float32)/255,(W,H),interpolation=cv2.INTER_NEAREST) for q in C4['seq']}
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);rg=np.random.default_rng(2)
# what each second shows
c1,c2,c3,c4=S[1]-.25,S[2]-.25,S[3]-.25,S[6]-.15
wd=lambda i,d:S[i]+w[i]['words'][min(d,len(w[i]['words'])-1)][1]
E1=wd(1,C[0]['at']) if 'at' in C[0] else S[1]+end[1]+.35;E2=wd(2,C[1]['at'])+.05 if 'at' in C[1] else S[2]+end[2]+.3;n3=len(C[2]['seq'])-1;E3={1:[S[4]+end[4]+.4],2:[S[3]+end[3]-.4,S[4]+end[4]+.45],3:[S[3]+end[3]-.5,S[4]+.95,S[4]+end[4]+.55]}[n3]
SEQ=[(0,'quad',0),(c1,nm(0,0),1),(E1,nm(0,1),1),(c2,nm(1,0),2),(E2,nm(1,1),2),(c3,nm(2,0),3)]+[(e,nm(2,i+1),3) for i,e in enumerate(E3)]+[(S[5]-.2,'none',4),(c4,f"desk{C4['seq'][0]}",4)]+([(S[6]+end[6]+.45,f"desk{C4['seq'][1]}",4)] if len(C4['seq'])>1 else [])+[(TEND-.40,'none',4)]
SCARE=(E3[-1],SEQ[-2][0])
def where(a,b):
    'the place where two pictures of one room differ'
    d=np.abs(cv2.GaussianBlur(cv2.resize(I[a],(135,240)),(0,0),2)-cv2.GaussianBlur(cv2.resize(I[b],(135,240)),(0,0),2)).sum(2);g=cv2.GaussianBlur(cv2.resize(I[a],(135,240)),(0,0),2).sum(2)+cv2.GaussianBlur(cv2.resize(I[b],(135,240)),(0,0),2).sum(2)+.15;d=cv2.GaussianBlur(d/g,(0,0),3);m=(d>d.max()*.55).astype(np.uint8);n,l,q,c=cv2.connectedComponentsWithStats(m);k=1+int(np.argmax(q[1:,4]));x,y,a_,b_=q[k,:4]
    return (x+a_/2)*8,(y+b_/2)*8,min(330,max(105,a_*4*1.25+20)),min(400,max(110,b_*4*1.2+20))
KN={'cinema':(690,865,120,170),'museum':(500,835,175,250),'lift':(505,885,170,235),'hallway':(735,900,120,215),'nursery':(600,930,150,190),'playground':(645,960,110,170),'classroom':(400,700,270,110),'garage':(790,930,90,170),'stairs':(560,830,110,210),'shop':(560,880,430,210)}
rg_=lambda k:C[k].get('ring') or (KN.get(C[k]['room']) if C[k]['seq'][:2]==[0,1] else None) or where(nm(k,0),nm(k,1))
RI=[(E1+.55,c2-.1,rg_(0)),(E2+.7,c3-.1,rg_(1))]
def at(t):
    k=0
    for i,s in enumerate(SEQ):
        if t>=s[0]:k=i
    return SEQ[k],k
def look(im,t,cam,z=1.):
    'an old night camera: green grey, bent glass, lines and dirt'
    g=im@np.array([.34,.52,.14],np.float32);g=np.clip(g*2.3,0,None);g=g/(1+g*.55);g=np.clip(g*1.35-.02,0,1.25);u=(xx-W/2)/(W/2);v=(yy-H/2)/(H/2);r=u*u*.55+v*v*.62;k=(1+.13*r)/z/1.10;g=cv2.remap(g,W/2+u*k*W/2,H/2+v*k*H/2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    return g
def shade(g,t,am=1.):
    b=cv2.resize(np.clip(g-.75,0,1),(270,480));g=g+cv2.resize(cv2.GaussianBlur(b,(0,0),8),(W,H))*.9
    r=np.random.default_rng(int(t*24)+5);n=r.standard_normal((H//2,W//2)).astype(np.float32);g=g+cv2.resize(n,(W,H),interpolation=cv2.INTER_NEAREST)*.055*am;g=g*(.90+.10*np.sin(yy*math.pi*2/4));g=g*(1+.05*np.exp(-((yy-(t*310)%(H+500)+250)/90)**2));g*=np.clip(1.12-.62*((xx/W-.5)**2*2.4+(yy/H-.5)**2*2.6),0,1)
    return np.clip(np.stack([g*.80,g*1.0,g*.86],2)+np.array([.010,.018,.014],np.float32),0,1)
def static(t):
    r=np.random.default_rng(int(t*30));n=r.random((H//4,W//4)).astype(np.float32);return cv2.resize(n,(W,H),interpolation=cv2.INTER_NEAREST)*.55
FT={}
def f(p,s):return FT.setdefault((p,s),ImageFont.truetype(p,s))
QB=[(0,250,540,1100),(540,250,1080,1100),(0,1100,540,1950),(540,1100,1080,1950)]
def tear(g,a,t):
    r=np.random.default_rng(int(t*30)+99);g=g.copy()
    for _ in range(int(3+9*a)):y=int(r.integers(0,H-20));h=int(r.integers(10,160));g[y:y+h]=np.roll(g[y:y+h],int(r.normal()*190*a),1)
    return g*(1-.45*a)+static(t)*a*.9
def frame(t):
    (t0,n,cam),k=at(t);u=t-t0;nx=SEQ[k+1][0] if k+1<len(SEQ) else TEND;q=nx-t
    if n=='quad':
        g=np.zeros((H,W),np.float32)
        for i,m in enumerate((nm(0,0),nm(1,0),nm(2,0))):x0,y0,x1,y1=QB[i];s=look(I[m],t,i+1);s=cv2.resize(s,(540,960))[55:905];g[y0:min(H,y1),x0:x1]=s[:min(H,y1)-y0]
        x0,y0,x1,y1=QB[3];g[y0:H,x0:x1]=static(t)[y0:H,x0:x1]*.75
        for x0,y0,x1,y1 in QB:g[y0:y0+5]=0;g[y0:,x0:x0+4]=0
        g[:250]=0
    elif n=='none':g=static(t)
    else:
        z=1+.045*min(1,u/4);im=I[n]
        if cam==1:im=im*(1-.30*(math.sin(t*47)>.86))
        if cam==4:
            sc=[I[nm(0,1)],I[nm(1,1)],I[nm(2,n3)],I[n]];im=im*.92;im=im.copy()
            for i,c in enumerate(((1,0,0),(0,1,0),(0,0,1),(1,1,0))):
                m=np.all(np.abs(MK[n]-np.array(c))<.3,2);ys,xs=np.where(m)
                if len(xs)>50:
                    x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1;h=y1-y0;ww=x1-x0;s=sc[i];ch=int(W*h/ww);cy=[930,1000,900,760][i];s=cv2.resize(s[max(0,cy-ch//2):cy+ch//2],(ww,h),interpolation=cv2.INTER_AREA);mm=m[y0:y1,x0:x1,None];im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-mm)+(s*1.1+.02)*mm
            z=1.02+.10*min(1,u/3) if t<SCARE[1] else 1.12+.05*u
        g=look(im,t,cam,z)
        if any(abs(t0-q_)<.01 for q_ in SCARE) and u<.6:g=np.roll(np.roll(g,int(22*math.sin(t*70)*(1-u/.6)),1),int(18*math.cos(t*61)*(1-u/.6)),0)
    e=max(0,1-u/.22) if k else 0;e=max(e,max(0,1-q/.10)*.8)
    if e>0 and n!='none':g=tear(g,min(1,e),t)
    im=shade(g,t);ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov);c=(225,255,235,235);sec=int(t)+11
    if n=='quad':
        for i,(x0,y0,x1,y1) in enumerate(QB):d.text((x0+26,y0+24),'CAM %d'%(i+1),font=f(MO,54),fill=c if i<3 or int(t*3)%2 else (255,70,60,255))
        d.text((W/2,120),IT.get('place','NIGHT DESK')+'  '+IT.get('clock','03:07')+':%02d'%sec,font=f(MO,64),fill=c,anchor='mm')
        if t>S[0]+2.2:x0,y0,x1,y1=QB[3];d.rectangle((x0+10,y0+12,W-8,H-14),outline=(255,60,50,255 if int(t*4)%2 else 90),width=9)
    else:
        bad=cam==4;d.text((54,92),'CAM %d'%cam,font=f(MO,92),fill=(255,80,66,255) if bad else c);d.text((54,182),{1:C[0]['name'],2:C[1]['name'],3:C[2]['name'],4:C4.get('name','NOT IN LIST')}[cam],font=f(MO,54),fill=c);d.text((W-54,100),IT.get('clock','03:07')+':%02d'%sec,font=f(MO,64),fill=c,anchor='ra',stroke_width=5,stroke_fill=(0,0,0,200))
        if int(t*1.6)%2==0:d.ellipse((W-196,190,W-166,220),fill=(255,50,44,255))
        d.text((W-54,176),'REC',font=f(MO,54),fill=c,anchor='ra',stroke_width=5,stroke_fill=(0,0,0,200))
        for x,y,a,b in((40,280,1,1),(W-40,280,-1,1),(40,H-300,1,-1),(W-40,H-300,-1,-1)):d.line((x,y,x+70*a,y),fill=c,width=5);d.line((x,y,x,y+70*b),fill=c,width=5)
    # words, three at a time
    for i,x in enumerate(w):
        ws=x['words'];s=x['text'].split();s=s if len(s)==len(ws) else [q[0] for q in ws];G_=[[]]
        for j in range(len(ws)):
            G_[-1].append(j)
            if s[j][-1] in '.?!' or (len(G_[-1])>=3 and len(ws)-j>2):G_.append([])
        G_=[g_ for g_ in G_ if g_]
        for n_,g_ in enumerate(G_):
            j=g_[0];a=S[i]+ws[j][1];b=S[i]+(ws[G_[n_+1][0]][1] if n_+1<len(G_) else ws[-1][1]+ws[-1][2]+.35)
            if a-.02<=t<b-.02:
                tx=' '.join(s[k_] for k_ in g_).upper().strip('.,');z=92
                while d.textlength(tx,font=f(PB,z))>940:z-=2
                hot=any(k_ in tx for k_ in IT['hot']);d.text((W/2,1500 if n!='quad' else 175+0),tx,font=f(PB,z if n!='quad' else min(z,78)),fill=(255,82,66,255) if hot else (255,255,255,255),anchor='mm',stroke_width=8,stroke_fill=(0,0,0,255)) if n!='quad' else d.text((W/2,1000),tx,font=f(PB,z),fill=(255,82,66,255) if hot else (255,255,255,255),anchor='mm',stroke_width=9,stroke_fill=(0,0,0,255))
    # a ring where it changed
    for a,b,(cx,cy,rx,ry) in RI:
        if a<t<b:p=min(1,(t-a)/.3);d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),outline=(255,70,58,int(255*p)),width=9)
    a=np.asarray(ov).astype(np.float32)/255;im=im*(1-a[...,3:])+a[...,:3]*a[...,3:]
    if t>TEND-.12:im=im*0
    return (np.clip(im,0,1)*255).astype(np.uint8)
def sound():
    import wave
    sr=48000;n=int(TEND*sr);o=np.zeros(n);r=np.random.default_rng(1);tt=np.arange(n)/sr;v=np.zeros(n)
    for i in range(7):x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',V+f's{i}.mp3','-af',f'atempo={SP},highpass=f=90','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,np.float32);a=int(S[i]*sr);x=x[:n-a];v[a:a+len(x)]+=x
    v*=.16/np.sqrt((v[np.abs(v)>.01]**2).mean())
    def lp(x,k):return np.convolve(x,np.hanning(k)/np.hanning(k).sum(),'same')
    def add(x,t,g=1):a=max(0,int(t*sr));x=x[:max(0,n-a)];o[a:a+len(x)]+=x*g
    z=r.standard_normal(n);lo=lp(z,1400);lo/=lo.std();hi=z-lp(z,10);hi/=hi.std();o+=lo*.035+hi*.0028+np.sin(2*np.pi*50*tt)*.012+np.sin(2*np.pi*100*tt)*.006;o+=np.sin(2*np.pi*(41+2*np.sin(tt*.7))*tt)*.03*np.minimum(1,tt/8)
    for i,s in enumerate(SEQ[1:],1):k=int(.24*sr);u=np.arange(k)/sr;add(r.standard_normal(k)*np.exp(-u*13),s[0]-.05,.11);add(np.sign(np.sin(2*np.pi*60*u))*np.exp(-u*16),s[0]-.03,.05)
    def low(t,g,l=2.0):k=int(l*sr);u=np.arange(k)/sr;x=lp(r.standard_normal(k),300);x/=x.std();add((np.sin(2*np.pi*(34*u+10*(1-np.exp(-u*9))))*.8+x*.18)*np.exp(-u*2.0)*np.minimum(1,u*90),t,g)
    def scream(t,g):
        k=int(1.3*sr);u=np.arange(k)/sr;x=sum(np.sin(2*np.pi*(f0*(1+.05*np.sin(u*37+f0)))*u) for f0 in(311,329,466,494,698,740))/6;add(x*np.exp(-u*2.2)*np.minimum(1,u*200),t,g)
    low(E1,.35);low(E2,.35);[low(e,.35+.1*i) for i,e in enumerate(E3)];scream(E3[-1],.10);b=SCARE[1];low(b,.6,2.4);scream(b,.22)
    k=int(1.4*sr);u=np.arange(k)/sr;add(lp(np.sign(np.sin(2*np.pi*(70+25*np.sin(u*5))*u)),40)*np.sin(np.pi*u/1.4),E1-.2,.05)
    for j in range(5):
        k=int(.35*sr);u=np.arange(k)/sr;add(lp(r.standard_normal(k),30)*np.sin(np.pi*u/.35),E2+.3+j*.62,.22)
    q=S[4]
    while q<c4+2.5:
        for g,dq in((.28,0),(.18,.19)):k=int(.2*sr);u=np.arange(k)/sr;add(np.sin(2*np.pi*50*u)*np.exp(-u*18),q+dq,g)
        q+=.8 if q<S[5] else .6
    for j in range(6):k=int(.5*sr);u=np.arange(k)/sr;add((r.standard_normal(k)-0)*np.sin(np.pi*u/.5)**2,c4+.2+j*.55,.010+.004*j)
    sil=(tt>S[5]+end[5]+.02)&(tt<S[6]-.02);o[sil]*=.15
    o*=1-.45*np.clip(lp(np.abs(v),4800)/.05,0,1);o+=v;o[-6000:]*=np.linspace(1,0,6000);f_=wave.open(OD+'mix.wav','wb');f_.setnchannels(1);f_.setsampwidth(2);f_.setframerate(sr);f_.writeframes((np.clip(o,-1,1)*32767).astype('<i2').tobytes());f_.close()
if __name__=='__main__':
    if CMD[0]=='info':print(int(TEND*30),TEND,[round(x,2) for x in S])
    elif CMD[0]=='st':
        ts=[float(x) for x in CMD[1:]] or [2.9,c1+.8,E1+1.0,c2+1,E2+1.2,c3+.8]+[e+.45 for e in E3]+[S[5]+.3,c4+1.2,SCARE[1]+.8];o=Image.new('RGB',(320*len(ts),569))
        for i,t in enumerate(ts):o.paste(Image.fromarray(frame(t)).resize((320,569),Image.LANCZOS),(i*320,0))
        o.save(OD+'sheet.jpg',quality=88)
    elif CMD[0]=='part':
        a,b=int(CMD[1]),int(CMD[2]);p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-vf','hqdn3d=1.5:1.5:2:2','-c:v','libx264','-crf','23','-maxrate','11M','-bufsize','20M','-preset','fast','-pix_fmt','yuv420p',OD+f'p{a:05d}.mp4'],stdin=subprocess.PIPE)
        for i in range(a,min(b,int(TEND*30))):p.stdin.write(frame(i/30).tobytes())
        p.stdin.close();p.wait()
    else:sound()

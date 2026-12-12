"""Original port town hairstyles, eyewear and headwear. All dimensions in metres."""
from math import pi,tau,sin,cos,sqrt,exp
from mathutils import Vector
import bpy
from forms import Solid,Tailor
from sculpt import smooth, expression


def sweep(c,t):
    # Cubic Bezier guide and tapered tube.
    return sum((Vector(p)*k for p,k in zip(c,((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3))),Vector())


def curl(layer,c,width,thin=.51):
    n=18
    layer.cord([sweep(c,i/n) for i in range(n+1)],
               [width*(.06+.94*sin(pi*(.18+.82*i/n))**.78) for i in range(n+1)],10,flatten=thin)


def hairdo(d,hair,glint,band):
    bob=d['hair']=='bob'
    bun=d['hair']=='bun'
    split=-.33 if bob else .29
    def scalp(a,t):
        a=(a+pi)%tau-pi
        side=abs(a)
        hairline=1.709-.023*min(1,side)-.09*smooth((side-.64)/.92)-.036*smooth((side-1.8)/.97)
        hairline+=.01*exp(-((a-split)/.32)**2)
        if bob:hairline-=.126*smooth((side-.68)/.57)+.012*sin(7*a)*smooth((side-.7)/.36)
        # Flow from the parting to a soft asymmetrical edge.
        angle=a+.17*sin(t*pi)
        top=1.795 if bob else 1.788
        z=top-(top-hairline)*t*t
        r=sqrt(max(.001,1-max(0,(z-1.68)/(top-1.68))**2))
        r+=.021*sin(19*a+1.8*t)*sin(pi*t)
        if bob:r*=1+.115*smooth((1.7-z)/.16)-.09*smooth((1.51-z)/.07)
        else:r*=1-.064*smooth((1.61-z)/.065)
        return Vector((.096*r*sin(angle),.014-(.117 if cos(angle)>0 else .137)*r*cos(angle),z))
    n=96
    first=prev=None
    for j in range(25):
        ring=hair.ring([scalp(tau*i/n,.014+.986*j/24) for i in range(n)])
        if prev:hair.connect(prev,ring)
        else:first=ring
        prev=ring
    hair.f.append(first)
    for scale in (.94,.71,.31):
        cur=[]
        for i in range(n):
            p=scalp(tau*i/n,1)
            cur.append((p.x*scale,p.y*scale,1.66+(p.z-1.66)*scale))
        curr=hair.ring(cur)
        hair.connect(prev,curr)
        prev=curr
    hair.f.append(prev[::-1])
    for j in range(29):
        a=tau*(j+.18*sin(j))/29
        pts=[scalp(a,.16+.807*i/16) for i in range(17)]
        (glint if j%4==1 else hair).cord(pts,[.00025+.0016*sin(pi*i/16) for i in range(17)],6)
    for sign in [-1,1]:
        k=sign
        for j in range(5):
            c=[(split*.064,-.074,1.764-j*.002),
               (.062*k,-.116,1.758-j*.011),
               (.083*k,-.078,1.69-j*.008),
               ((.088+j*.002)*k,-.042,1.497 if bob else 1.605+j*.009)]
            if bun or bob:curl(hair,c,.015-j*.001)
            if (bob or bun) and j in (1,4):curl(glint,[(x,y-.006,z) for x,y,z in c],.0028)
        if bob:
            for j in range(6):
                c=[(.075*k,-.05+j*.015,1.708),(.11*k,-.059+j*.015,1.62),
                   (.119*k,-.07+j*.02,1.54),(.075*k,-.06+j*.02,1.467+.012*cos(j))]
                curl(hair,c,.017)
    if bob:
        # A swept fringe breaks up the central part.
        for i in range(8):
            t=i/7
            curl(hair,[(.046,-.082,1.749),(.037,-.126,1.726-t*.016),
                  (-.065,-.108,1.713-t*.06),(-.089,-.052,1.68-t*.087)],.0115)
    if bun:
        hair.ell((0,.081,1.78),(.078,.074,.071),36,24)
        band.lathe([(0,.078,z,.069,.067) for z in (1.747,1.76)])
        for i in range(9):
            a=tau*i/9
            hair.cord([(.074*cos(a+t*.51)*sin(pi*t),.081+.072*sin(a+t*.51)*sin(pi*t),1.782+.067*cos(pi*t))
                       for t in (j/19 for j in range(20))],.009,9)
    if d['hair']=='braid':
        def hairband(p,a,j):
            p.z-=.044*(1-cos(a))
            return p
        band.lathe([(0,.012,1.709,.099,.12),(0,.012,1.712,.1,.122),
                    (0,.012,1.732,.097,.114),(0,.012,1.734,.094,.112),
                    (0,.012,1.73,.09,.105),(0,.012,1.712,.086,.106)],72,False,hairband)
        band.ell((0,.131,1.689),(.043,.038,.046))
        for k in range(3):
            pts=[]
            for i in range(50):
                t=i/49
                a=tau*(t*1.67+k/3)
                pts.append((.02*sin(a)*(1-.58*t),.144+.046*sin(pi*t)+.011*cos(a),1.68-.259*t))
            (hair if k!=2 else glint).cord(pts,[.022-.012*i/49 for i in range(50)],10)
        band.ell((0,.145,1.42),(.021,.022,.015))
        hair.ell((0,.137,1.4),(.018,.019,.022))


def hats(d,shell,rim,thread):
    if d['hair']=='watchcap':
        rows=[(0,-.037,z,rx,ry) for z,rx,ry in [
             (1.513,.081,.110),(1.519,.085,.114),(1.545,.085,.115),(1.554,.081,.112),
             (1.557,.078,.109),(1.58,.075,.102),(1.603,.067,.084),(1.625,.05,.06),
             (1.637,.028,.035),(1.64,.009,.012)]]
        shell.lathe(rows,72,wave=lambda p,a,j: p+Vector((.017*(j/9)**3,.038*(j/9)**3,0)))
        for i in range(84):
            a=tau*i/84
            shell.cord([(.085*sin(a),-.037-.115*cos(a),z) for z in (1.52,1.547)],.0016,6)
        thread.ell((-.042,-.136,1.532),(.011,.006,.011))
    if d['hair']=='straw':
        def edge(p,a,j):
            p.z+=.011*sin(a*2+.6)-.009*cos(a)
            return p
        shell.lathe([(0,-.036,z,r,s) for z,r,s in [(1.534,.081,.112),(1.54,.093,.119),
                     (1.534,.145,.162),(1.528,.175,.195),(1.523,.178,.198),(1.522,.17,.193),(1.531,.089,.118)]],72,False,edge)
        for r in (.107,.124,.141,.158,.174):
            thread.cord([edge(Vector((r*sin(a),-.036-(r+.021)*cos(a),1.54-.15*(r-.096))),a,0)
                         for a in (i*tau/72 for i in range(72))],.0011,6,True)
        shell.lathe([(0,-.036,z,r,s) for z,r,s in [(1.525,.09,.117),(1.55,.087,.114),
                    (1.618,.08,.104),(1.627,.075,.097),(1.63,.059,.085),(1.624,.033,.049)]],64)
        rim.lathe([(0,-.036,1.539,.09,.118),(0,-.036,1.56,.087,.115),
                   (0,-.036,1.56,.084,.111),(0,-.036,1.539,.086,.115)],56,False)


def head(rig,d,m):
    female=d['base'].startswith('harbor')
    bone='Head' if female else 'head'
    parts=[]
    def layer(key,mat):
        o=Solid(rig,key,m[mat],bone)
        parts.append(o)
        return o
    dark=layer('Hair','hair')
    light=layer('Highlights','strand')
    brass=layer('Hardware','brass')
    frame=layer('Frame','graphite')
    cap=layer('Crown','inlay')
    gold=layer('Edges','thread')
    iris=layer('Iris','iris')
    pupil=layer('Pupils','graphite')
    shine=layer('Catchlight','white')
    if female:
        hairdo(d,dark,light,cap if d['hair']=='braid' else gold)
    else:
        hats(d,cap,frame,gold)
    point=lambda x,y,z:expression(Vector((x,y,z)),d)
    if female:face=Tailor(bpy.data.objects['LinXi_Anatomy'])
    for s in [-1,1]:
        if female:
            brow=[]
            for j in range(16):
                t=j/15
                z=1.676+.0055*sin(pi*t)-.0015*t+d['face']['brow_mm']*.001
                x=s*(.015+.045*t)
                p,_=face.point(x,z,.0012)
                brow.append(p)
            dark.cord(brow,[.00045+.0028*sin(pi*(.19+.8*t/15))**.67 for t in range(16)],9,flatten=.63)
            # Small eye gleams on the native brown iris.
            shine.ell(point(s*.0357-.002,-.0755,1.658),(.0011,.00044,.0011))
            brass.ell((s*.087,-.0015,1.608),(.005,.005,.006))
            if d['hair']=='bun':
                brass.cord([(.087*s+.010*cos(a),-.002,1.596+.013*sin(a)) for a in (tau*j/28 for j in range(28))],.00145,8,True)
        else:
            # The original two-shell eye exported with a white cornea. Build actual
            # inset irises on the front of the measured shell, clear of both lids.
            for part,x,y,z,rx,ry,rz in (
                (iris,.027,-.1291,1.487,.00585,.0016,.00585),
                (pupil,.027,-.1305,1.487,.003,.00064,.003),
                (shine,.0254,-.1311,1.4889,.001,.00045,.001)):
                part.ell(point(x*s,y,z),(rx,ry,rz))
            curl(dark,[point(x*s,y,z) for x,y,z in [(.009,-.137,1.496),(.024,-.141,1.502),(.04,-.13,1.503),(.052,-.111,1.494)]],.0032)
            if d['hair'] in ('watchcap','straw'):
                curl(dark,[point(x*s,y,z) for x,y,z in [(.001,-.142,1.43),(.012,-.144,1.428),(.024,-.138,1.426),(.03,-.121,1.41)]],.009)
                if d['hair']=='watchcap':
                    for j in range(13):
                        t=j/12
                        x=(.002+.042*t)*s
                        y=-.138+.030*t*t
                        curl(light if j%5==0 else dark,
                           [(x*1.09,y+.011,1.412+.026*t*t),(x*1.12,y,1.396+.014*t*t),
                            (x,y-.002,1.371+.019*t*t),(x*.75,y+.041,1.372+.03*t*t)],.0056)
        if d['frames']:
            cx,cy,cz=(.036,-.105,1.655) if female else (.032,-.151,1.486)
            rx,rz=(.030,.020) if female else (.026,.023)
            frame.cord([(s*(cx+rx*cos(a)),cy+.009*cos(a),cz+rz*sin(a)) for a in (tau*j/44 for j in range(44))],.00205,8,True)
            frame.cord([(s*(cx+rx),cy+.009,cz+.003),(s*(cx+rx+.009),cy+.014,cz+.004),
                        (s*(.085 if female else .073),-.032 if female else -.067,cz+.003),
                        (s*(.085 if female else .071),-.005 if female else -.045,cz-.013)],.00185)
            brass.ell((s*(cx+rx),cy+.008,cz+.003),(.0037,.0028,.0028))
    if d['frames']:
        brass.cord([(-.008,cy-.008,cz+.003),(0,cy-.013,cz+.007),(.008,cy-.008,cz+.003)],.0016)
    for part in parts:part.finish()

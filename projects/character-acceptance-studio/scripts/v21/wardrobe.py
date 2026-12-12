"""Pattern drafting on the sculpted shoulder, chest and waist. Native weights only."""
from forms import Solid,Tailor
from math import pi,tau,sin,cos
import bpy,bmesh
from sculpt import smooth


def bodice(rig,d,m,sleeves):
    # Keep both original sleeve islands. Replace the creased fitted front/back
    # with a continuous new shell, modelling bust ease instead of scaling the mesh.
    bm=bmesh.new()
    bm.from_mesh(sleeves.data)
    arms=set(v for v in bm.verts if abs((sleeves.matrix_world@v.co).x)>.35)
    todo=list(arms)
    while todo:
        v=todo.pop()
        for e in v.link_edges:
            w=e.other_vert(v)
            if w not in arms:
                arms.add(w)
                todo.append(w)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in arms],context='VERTS')
    bm.to_mesh(sleeves.data)
    bm.free()
    sleeves.data.update()
    s=d['silhouette']
    garment=Solid(rig,'Jacket_body',m['shell'],'spine_02')
    # height, half width, front depth, back depth
    rows=[(1.006,.18,.103,.157),(1.009,.181,.105,.159),(1.017,.18,.104,.158),
          (1.048,.168,.1,.141),(1.088,.15,.099,.121),(1.131,.141,.101,.108),
          (1.169,.14,.108,.102),(1.212,.146,.121,.106),(1.25,.154,.136,.117),
          (1.29,.16,.143,.124),(1.323,.164,.141,.129),(1.355,.166,.131,.13),
          (1.386,.176,.11,.132),(1.415,.188,.084,.132),(1.444,.188,.055,.128),
          (1.46,.174,.033,.119),(1.474,.143,.02,.117),
          (1.483,.095,.011,.108),(1.49,.069,.004,.106)]
    prev=None
    for z,rx,front,back in rows:
        hi=smooth((z-1.335)/.083)
        mid=smooth((z-1.144)/.133)
        low=smooth((z-1.006)/.127)
        change=((s['hip']-.97)*(1-low)+(s['waist']-1.05)*low)*(1-mid)
        change+=((s['rib']-.98)*(1-hi)+(s['shoulder']-1)*hi)*mid
        rx*=1+change
        cy=(back-front)/2
        ry=(front+back)*.5*(1+change*.68)
        pts=[]
        for i in range(64):
            a=tau*i/64
            x,y=rx*sin(a),cy-ry*cos(a)
            y+=.0015*sin(9*a+.32*z)*smooth((1.17-z)/.17)
            if z>1.384:y+=.009*sin(a)**2
            pts.append((x,y,z))
        p=smooth((z-1.042)/.16)
        q=smooth((z-1.205)/.163)
        f=smooth((1.115-z)/.114)
        weights={'pelvis':f*.85,'spine_01':(1-p)-f*.85,'spine_02':p*(1-q),'spine_03':q}
        curr=garment.ring(pts,[weights]*len(pts))
        if prev:garment.connect(prev,curr)
        prev=curr
    shell=garment.finish()
    shell.data.materials.append(m['pocket'])
    shell.data.materials.append(m['inlay'])
    for p in shell.data.polygons:
        x,y,z=p.center
        if z<1.017:p.material_index=1
        elif d['key']=='lan' and z>1.384:p.material_index=1
        elif d['key']=='rui' and z>1.408-.30*abs(x):p.material_index=1
    return shell


def dress(rig,d,m):
    female=d['base'].startswith('harbor')
    key=d['key']
    shirt=next(o for o in bpy.context.scene.objects if 't-shirt' in o.name or 'Jacket' in o.name)
    if female:
        shirt=bodice(rig,d,m,shirt)
        bpy.context.view_layer.update()
    fit=Tailor(shirt)
    details=Solid(rig,'Piping',m['inlay'],'spine_03')
    border=Solid(rig,'Selvedge',m['thread'],'spine_03')
    pockets=Solid(rig,'Welt',m['pocket'],'spine_03')
    buttons=Solid(rig,'Snaps',m['brass'],'spine_03')
    def trim(layer,x,width,z1,z2,depth=.003,end=0):
        n=max(2,int((z2-z1)/.007))
        rows=[]
        for j in range(n+1):
            c=x+end*j/n
            rows.append((c-width/2,c+width/2,z1+(z2-z1)*j/n))
        layer.panel(fit,rows,depth)
    def button(x,z,radius=.007):
        p,w=fit.point(x,z,.006)
        start=len(buttons.v)
        buttons.ell(p,(radius,radius*.46,radius),12,8)
        for i in range(start,len(buttons.w)):buttons.w[i]=w
    def pocket(x,z,width):
        rows=[]
        for i in range(14):
            w=width/2*(.75 if not i else 1)
            rows.append((x-w,x+w,z-.081+i*.006))
        pockets.panel(fit,rows,.0038,10)
        trim(details,x,width+.004,z-.014,z,.005)
        button(x,z-.011,.004)
    if female:
        for sign,bone in [(1,'foot_l'),(-1,'foot_r')]:
            lace=Solid(rig,'Laces_'+bone,m['thread'],bone)
            for j in range(3):
                y=-.087+j*.025
                z=.066+j*.004
                lace.cord([(sign*.111+dx,y,z-.003*(dx/.027)**2) for dx in (-.026,-.014,0,.014,.026)],.0028)
            lace.finish()
        if key=='lan':
            for s in (-1,1):
                trim(pockets,s*.046,.005,1.054,1.399,.003,s*.008)
                for j in range(5):button(s*(.046+.0016*j),1.079+.071*j,.0085)
                trim(details,s*.087,.041,1.109,1.121,.005,s*.009)
        if key=='qing':
            trim(pockets,0,.022,1.048,1.428)
            for i in range(5):
                z=1.106+i*.067
                trim(details,0,.05,z-.003,z+.003,.005)
                button(-.022,z,.006)
                button(.022,z,.006)
            for s in (-1,1):pocket(s*.074,1.171,.078)
        if key=='rui':
            trim(details,0,.012,1.048,1.423)
            trim(border,0,.0025,1.05,1.418,.004)
            for s in (-1,1):
                trim(pockets,s*.09,.022,1.06,1.39,.003,s*.019)
                trim(details,s*.079,.005,1.06,1.39,.004,s*.019)
            trim(border,.076,.057,1.304,1.317,.005)
            button(0,1.384,.006)
    else:
        # Use the original T-shirt neckline and sleeve seams as the pattern.
        shirt.data.materials.append(m['pocket'])
        shirt.data.materials.append(m['inlay'])
        for face in shirt.data.polygons:
            x,y,z=shirt.matrix_world@face.center
            if z>1.286 and abs(x)<.1 and y<-.051:
                face.material_index=1
            elif abs(x)>.176 and (abs(x)*.71-z*.70)>-.665:
                face.material_index=1
        if key=='wen':
            trim(pockets,0,.023,.978,1.30)
            for i in range(5):button(0,1.012+.068*i,.0055)
            pocket(.078,1.218,.08)
        elif key=='hai':
            for s in (-1,1):pocket(s*.076,1.216,.084)
            trim(pockets,0,.026,1.152,1.292)
            for i in range(3):button(0,1.175+i*.047,.006)
        elif key=='song':
            trim(details,0,.012,1.195,1.297)
            for i in range(3):
                z=1.212+i*.033
                trim(border,0,.046,z,z+.004,.005)
                button(-.022,z,.004)
            pocket(.076,1.145,.071)
    for layer in (details,border,pockets,buttons):layer.finish()
    if not female:return
    # Raised collar. Interior and exterior walls belong to a closed ring.
    collar=Solid(rig,'Neckband',m['shell'] if key=='qing' else m['pocket'],'spine_03')
    c=.047
    dz=.008 if key=='qing' else -.004
    pattern=[(0,c,1.45,.095,.087),(0,c,1.476,.093,.085),
             (0,c,1.508+dz,.079,.071),(0,c,1.511+dz,.076,.069),
             (0,c,1.51+dz,.070,.065),(0,c,1.47,.072,.069)]
    def fall(p,a,j):
        p.z-=.018*max(0,cos(a))**2
        return p
    collar.lathe(pattern,56,False,fall)
    collar.finish()

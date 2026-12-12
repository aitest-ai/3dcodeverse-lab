"""Pattern drafting on the sculpted shoulder, chest and waist. Native weights only."""
from forms import Solid,Tailor
from math import pi,tau,sin,cos
import bpy


def dress(rig,d,m):
    female=d['base'].startswith('harbor')
    key=d['key']
    shirt=next(o for o in bpy.context.scene.objects if 't-shirt' in o.name or 'Jacket' in o.name)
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
    # Raised collar. Interior and exterior walls belong to a closed ring.
    collar=Solid(rig,'Neckband',m['shell'] if key in ('qing','song') else m['pocket'],'spine_03')
    if female:
        c=.047
        dz=.008 if key=='qing' else -.009
        pattern=[(0,c,1.45,.095,.087),(0,c,1.476,.093,.085),
                 (0,c,1.508+dz,.079,.071),(0,c,1.511+dz,.076,.069),
                 (0,c,1.51+dz,.070,.065),(0,c,1.47,.072,.069)]
    else:
        c=-.043
        pattern=[(0,c,1.294,.087,.093),(0,c,1.332,.083,.087),
                 (0,c,1.364,.073,.079),(0,c,1.367,.071,.077),
                 (0,c,1.365,.065,.072),(0,c,1.329,.069,.077)]
    def fall(p,a,j):
        p.z-=(.029 if female else .038)*max(0,cos(a))**2
        return p
    collar.lathe(pattern,56,False,fall)
    collar.finish()

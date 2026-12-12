"""Local rest-space edits. Every expression target is evaluated with the same field."""
from math import exp
from mathutils import Vector
import bpy
import bmesh
from forms import assign,colour


def smooth(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)


def bell(value,center,width):
    return exp(-((value-center)/width)**2)


def expression(p,design):
    x,y,z=p
    a=design['face']
    female=design['base'].startswith('harbor')
    eye=1.656 if female else 1.488
    front=smooth(((.019 if female else -.038)-y)/.065)
    influence=front*smooth((z-eye+.15)/.05)*smooth((eye+.08-z)/.05)
    if not influence:return p
    side=abs(x)
    jaw=bell(z,eye-.074,.047)
    cheek=bell(z,eye-.023,.023)*bell(side,.044,.025)
    nose=bell(side,0,.013)*bell(z,eye-.033,.021)
    chin=bell(z,eye-.103,.024)
    corner=bell(z,eye-.071,.013)*bell(side,.018,.009)
    ridge=bell(z,eye+.023,.012)*bell(side,.031,.026)
    dx=x*(a['jaw']*jaw+a['cheek']*cheek)
    dy=-.001*(a['bridge_mm']*nose+26*a['cheek']*cheek+12*a['jaw']*chin)
    dz=.001*(a['chin_mm']*chin+a['brow_mm']*ridge+a['mouth_mm']*corner)
    if female:
        # Open the upper lid a little, attenuating towards both corners.
        dz+=.0026*bell(side,.036,.014)*bell(z,eye+.005,.005)
    return p+Vector((dx,dy,dz))*influence


def warp(p,o,d):
    x,y,z=p
    ax=abs(x)
    female=d['base'].startswith('harbor')
    if z>(1.508 if female else 1.367) and ax<.132:
        return expression(p,d)
    if z<.057 or ax>.616:return p
    s=d['silhouette']
    if female:
        if 'Trousers' in o.name:
            # Width about the leg axis, rather than scaling the gap between ankles.
            axis=(1 if x>=0 else -1)*(.111+.009*bell(z,.36,.13))
            calf=bell(z,.356,.108)
            f=s['leg']-.136*calf+.15*bell(z,.17,.070)
            w=smooth((z-.64)/.2)
            cx=axis+(x-axis)*f
            cy=.042+.047*bell(z,.23,.21)
            x=cx*(1-w)+x*w*s['hip']
            x*=1-.044*smooth((z-.949)/.063)
            y-=.008*bell(z,.985,.071)*smooth(y/.1)
            y=cy+(y-cy)*((1-w)*(f+.018)+w*(s['hip']-.046))
            y-=.014*bell(z,.89,.12)*smooth(y/.12)
            z-=.043*smooth((.25-z)/.1)
            return Vector((x,y,z))
        if 'cuff' in o.name:
            # The source wrist breaks the end of the rolled cuff in flexion.
            w=smooth((ax-.553)/.05)
            return Vector((x*(1+.011*w),.053+(y-.053)*(1+.127*w),1.414+(z-1.414)*(1+.127*w)))
        if 'Sneaker' in o.name or ax>=.545:return p
        if 'Jacket' not in o.name:return p
        shoulder=bell(z,1.426,.094)
        rib=bell(z,1.309,.088)
        waist=bell(z,1.136,.092)
        hem=bell(z,1.022,.062)
        core=smooth((.245-ax)/.105)
        # Attenuate the chest shelf and excessive concavity at the waist.
        dx=(s['shoulder']-1)*shoulder+(s['rib']-1)*rib+(s['waist']-1)*waist+(s['hip']-.985)*hem
        x*=1+dx*core
        y+=core*(.021*bell(z,1.32,.079)*smooth(-y/.09)
                 -.014*bell(z,1.39,.052)*smooth(-y/.065)
                 +y*((s['waist']-.98)*waist-.048*hem))
        arm=smooth((ax-.207)/.115)*smooth((.535-ax)/.065)
        y+=(.054-y)*arm*.10
        z+=(1.416-z)*arm*.10
        return Vector((x,y,z))
    if ax>.305 or 'shoes03' in o.name:return p
    if z<.765:
        if 'pants' in o.name and .15<z<.68:
            # Relax the inherited protruding calf on both sides.
            sgn=1 if x>=0 else -1
            center=sgn*(.154-.016*smooth((z-.28)/.30))
            r=bell(z,.369,.125)
            x+=(center-x)*r*.095
            y+=(-.014-y)*r*.075
        if 'pants' in o.name and z<.24:
            # Extra ease over the boot tops, preserving the measured sole mesh.
            sign=1 if x>0 else -1
            x+=(x-sign*.156)*.125*smooth((.251-z)/.11)
            y+=y*.125*smooth((.251-z)/.11)
        t=smooth((z-.18)/.22)*(1-smooth((z-.65)/.115))
        axis=(1 if x>0 else -1)*.139
        return Vector((x+(x-axis)*(s['leg']-1)*t,y+y*(s['leg']-1)*t,z))
    core=smooth((.222-ax)/.069)
    shoulder=bell(z,1.272,.078)
    rib=bell(z,1.162,.094)
    waist=bell(z,1.046,.098)
    hip=bell(z,.859,.107)
    amount=((s['shoulder']-1)*shoulder+(s['rib']-1)*rib+(s['waist']-1)*waist+
            (s['hip']-1)*hip)*smooth((z-.765)/.057)*smooth((1.377-z)/.064)
    amp=amount*core
    x*=1+amp
    y+=(y+.021)*amp
    if 't-shirt' in o.name:
        # A longer untucked hem bridges the gap over the front waistband.
        w=smooth((1.044-z)/.115)
        # Redistribute the formerly tucked-in waist to a continuous curved hem.
        cy=-.018
        rx=.167*(1+(s['waist']-1)*.46)
        ry=.141*(1+(s['waist']-1)*.52)
        r=max(.4,((x/rx)**2+((y-cy)/ry)**2)**.5)
        blend=smooth((1.109-z)/.169)
        x*=1+blend*(1/r-1)
        y=cy+(y-cy)*(1+blend*(1/r-1))
        z-=.047*w
    elif 'pants' in o.name:
        w=smooth((z-.817)/.09)
        x*=1-.076*w
        y*=1-.119*w
    return Vector((x,y,z))


def modify(o,d):
    matrix=o.matrix_world.copy()
    inverse=matrix.inverted()
    mesh=o.data
    keys=mesh.shape_keys.key_blocks if mesh.shape_keys else []
    changes=[]
    for v in mesh.vertices:
        p=matrix@v.co
        q=warp(p,o,d)
        if (q-p).length>1e-7:
            changes.append((q-p).length)
    for key in keys:
        for v in key.data:
            v.co=inverse@warp(matrix@v.co,o,d)
    for i,v in enumerate(mesh.vertices):
        v.co=keys[0].data[i].co if keys else inverse@warp(matrix@v.co,o,d)
    mesh.update()
    return dict(mesh=o.name,vertices=len(mesh.vertices),moved=len(changes),
                max_mm=round(max(changes,default=0)*1000,3),expression_targets=max(0,len(keys)-1))


def prune_skin(body):
    # Keep all vertices and blend shapes. Remove only faces inside these opaque clothes.
    # The untouched full skin remains in the pinned master.
    bm=bmesh.new()
    bm.from_mesh(body.data)
    covered=[]
    for f in bm.faces:
        p=body.matrix_world@f.calc_center_median()
        if p.z<.845 or (.845<=p.z<1.268 and abs(p.x)<.181):
            covered.append(f)
    n=len(covered)
    bmesh.ops.delete(bm,geom=covered,context='FACES_ONLY')
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()
    return n


def tint(body,mat,d):
    mesh=body.data
    layer=mesh.color_attributes.new(name='Cheek_lip_tone',type='FLOAT_COLOR',domain='POINT')
    mesh.color_attributes.active_color=layer
    skin=colour(d['palette']['skin'])
    lip=colour(d['palette']['lip'])
    for v in mesh.vertices:
        x,y,z=body.matrix_world@v.co
        f=smooth((-y-.048)/.025)
        mouth=f*bell(z,1.585,.009)*bell(x,0,.024)
        cheek=f*bell(z,1.627,.019)*bell(abs(x),.046,.023)
        lid=f*bell(z,1.666,.008)*bell(abs(x),.036,.019)
        layer.data[v.index].color=tuple(skin[i]*(1-.13*lid)+
            (lip[i]-skin[i])*min(1,mouth*1.35+cheek*.24) for i in range(3))+(1.,)
    tree=mat.node_tree
    node=tree.nodes.new('ShaderNodeVertexColor')
    node.layer_name=layer.name
    bsdf=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value=(1,1,1,1)
    tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])


def leg_fit(o):
    # Native left/right skinning in the lower trouser only. No retargeted tracks.
    count=0
    for v in o.data.vertices:
        p=o.matrix_world@v.co
        if p.z>=.605:continue
        old={o.vertex_groups[g.group].name:g.weight for g in v.groups}
        leg='l' if p.x>0 else 'r'
        knee=smooth((p.z-.407)/.158)
        edit=smooth((.605-p.z)/.057)
        weights={name:w*(1-edit) for name,w in old.items()}
        for stem,w in [('calf_',1-knee),('thigh_',knee)]:
            name=stem+leg
            weights[name]=weights.get(name,0)+w*edit
        for name in old:o.vertex_groups[name].remove([v.index])
        for name,w in weights.items():
            if w>1e-6:
                group=o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
                group.add([v.index],w,'REPLACE')
        count+=1
    return count


def prepare(d,mats):
    female=d['base'].startswith('harbor')
    result={'removed':[],'sculpt':[],'skin_faces_under_opaque_outfit':0}
    for o in list(bpy.context.scene.objects):
        if o.type!='MESH':continue
        name=o.name
        if name.startswith(('V27_oldman_','Merged_','Original_magnetic','Original_thin',
                            'Review_jacket','V03_surface','V03_continuous')):
            result['removed'].append(name)
            bpy.data.objects.remove(o,do_unlink=True)
            continue
        if name=='TrueMPFBBody_oldman':
            result['skin_faces_under_opaque_outfit']=prune_skin(o)
        if name=='LinXi_Anatomy':assign(o,mats['skin'])
        if 'Jacket' in name or 't-shirt' in name:assign(o,mats['shell'])
        if 'Trousers' in name or 'pants' in name:assign(o,mats['trousers'])
        if 'cuff' in name:assign(o,mats['inlay'])
        if 'high-poly' in name:assign(o,mats['white'])
        if 'shoes03' in name:
            # Preserve the boots, their UVs and diffuse texture. Use opaque leather.
            tree=o.data.materials[0].node_tree
            b=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
            for link in list(b.inputs['Alpha'].links):tree.links.remove(link)
            b.inputs['Alpha'].default_value=1.
            b.inputs['Roughness'].default_value=.58
        result['sculpt'].append(modify(o,d))
        if 'wool_pants' in name:result['lower_pants_weight_fit']=leg_fit(o)
        if name=='LinXi_Anatomy':tint(o,mats['skin'],d)
    return result

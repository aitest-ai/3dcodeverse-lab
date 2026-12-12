"""Small editable skinned solids. Author in metres in the rig's native rest frame."""
from math import tau, sin, cos, pi, exp, sqrt
import bpy
import bmesh
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree


def colour(hexcode):
    s = [int(hexcode[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in s)+(1.,)


def fabric(name, color, rough=.68, metal=0):
    mat=bpy.data.materials.new('Port_'+name)
    mat.use_nodes=True
    b=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    mat.diffuse_color=b.inputs['Base Color'].default_value=colour(color)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    return mat


def assign(obj,material):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.material_index=0


class Tailor:
    """Front-panel pattern traced on actual triangles with matching interpolated weights."""
    def __init__(self,o):
        o.data.calc_loop_triangles()
        self.pos=[o.matrix_world@v.co for v in o.data.vertices]
        self.tris=[tuple(t.vertices) for t in o.data.loop_triangles]
        self.weights=[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices]
        self.bvh=BVHTree.FromPolygons(self.pos,self.tris,all_triangles=True)

    def point(self,x,z,depth):
        p,_,i,_=self.bvh.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)),1.)
        if p is None:
            raise ValueError(('pattern extends beyond fabric',x,z))
        tri=self.tris[i]
        coeff=geometry.barycentric_transform(p,*(self.pos[j] for j in tri),
                        Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
        w={}
        for j,f in zip(tri,coeff):
            for b,v in self.weights[j].items():
                w[b]=w.get(b,0.)+f*v
        p.y-=depth
        return p,w


class Solid:
    def __init__(self,rig,part,material,bone):
        self.rig=rig
        self.label='Port_'+part
        self.material=material
        self.bone=bone
        self.v=[]
        self.f=[]
        self.w=[]

    def ring(self,pts,weights=None):
        base=len(self.v)
        self.v.extend(pts)
        self.w.extend(weights if weights is not None else [{self.bone:1.}]*len(pts))
        return list(range(base,len(self.v)))

    def connect(self,a,b,closed=True):
        for i in range(len(a) if closed else len(a)-1):
            j=(i+1)%len(a)
            self.f.append((a[i],a[j],b[j],b[i]))

    def lathe(self,rows,n=40,cap=True,wave=None):
        first=prev=None
        for j,(x,y,z,rx,ry) in enumerate(rows):
            pts=[]
            for i in range(n):
                a=tau*i/n
                p=Vector((x+rx*sin(a),y-ry*cos(a),z))
                if wave:
                    p=wave(p,a,j)
                pts.append(p)
            curr=self.ring(pts)
            if prev:
                self.connect(prev,curr)
            else:
                first=curr
            prev=curr
        if cap:
            self.f.extend((first[::-1],prev))
        else:
            self.connect(prev,first)

    def ell(self,centre,radii,n=20,m=12):
        x,y,z=centre
        rx,ry,rz=radii
        angles=[-.5*pi+.035+(pi-.07)*j/m for j in range(m+1)]
        self.lathe([(x,y,z+rz*sin(a),rx*cos(a),ry*cos(a)) for a in angles],n)

    def cord(self,pts,r,n=8,closed=False,flatten=1):
        points=[Vector(p) for p in pts]
        prev=first=axis=None
        for j,p in enumerate(points):
            a=points[j-1] if j or closed else p
            b=points[(j+1)%len(points)] if j+1<len(points) or closed else p
            t=(b-a).normalized()
            if axis is None:
                axis=Vector((0,1,0)) if abs(t.y)<.88 else Vector((1,0,0))
            axis=(axis-axis.dot(t)*t).normalized()
            normal=t.cross(axis).normalized()
            radius=r[j] if isinstance(r,list) else r
            curr=self.ring([p+radius*(axis*flatten*cos(tau*i/n)+normal*sin(tau*i/n)) for i in range(n)])
            if prev:
                self.connect(prev,curr)
            else:
                first=curr
            prev=curr
        if closed:
            self.connect(prev,first)
        else:
            self.f.extend((first[::-1],prev))

    def panel(self,fit,rows,depth=.003,across=6):
        prev=None
        for left,right,z in rows:
            pw=[fit.point(left+(right-left)*j/across,z,depth) for j in range(across+1)]
            pts,w=zip(*pw)
            curr=self.ring(pts,w)
            if prev:
                self.connect(prev,curr,False)
            prev=curr

    def finish(self):
        if not self.v:return
        data=bpy.data.meshes.new(self.label)
        world_to_rig=self.rig.matrix_world.inverted()
        data.from_pydata([world_to_rig@Vector(p) for p in self.v],[],self.f)
        bm=bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
        data.update()
        obj=bpy.data.objects.new(self.label,data)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent=self.rig
        data.materials.append(self.material)
        for f in data.polygons:
            f.use_smooth=True
        groups={}
        for i,weights in enumerate(self.w):
            top=sorted([(w,b) for b,w in weights.items() if w>1e-6 and b in self.rig.data.bones], reverse=True)[:4]
            if not top:raise ValueError((self.label,'unbound',i))
            for w,b in top:
                if b not in groups:groups[b]=obj.vertex_groups.new(name=b)
                groups[b].add([i],w/sum(v[0] for v in top),'REPLACE')
        obj.modifiers.new('Fit to native skeleton','ARMATURE').object=self.rig
        return obj

import bpy, sys, math
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
blend,out=args[0],args[1]; yaw=float(args[2]) if len(args)>2 else 0.5
bpy.ops.wm.open_mainfile(filepath=blend)
sc=bpy.context.scene
for o in sc.objects: o.rotation_euler=(math.pi/2,0,0)  # y-up data -> blender z-up
import mathutils
for o in sc.objects:
    o.location=mathutils.Vector((o.location.x,-o.location.z,o.location.y))
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam
cam.data.lens=60
r=95;cam.location=(math.sin(yaw)*r,-math.cos(yaw)*r,32)
d=Vector((0,0,22))-cam.location;cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
def light(t,loc,e,size=10,col=(1,1,1)):
    l=bpy.data.objects.new(t,bpy.data.lights.new(t,'AREA'));l.data.energy=e;l.data.size=size;l.data.color=col;l.location=loc
    l.rotation_euler=(Vector((0,0,20))-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(l)
light('key',(40,-50,60),60000,20);light('rim',(-40,40,50),40000,15,(0.6,.75,1));light('fill',(-50,-30,20),12000,20,(1,.85,.7))
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.025,.05,1)
pl=bpy.data.meshes.new('pl');import bmesh;bm=bmesh.new();bmesh.ops.create_grid(bm,x_segments=1,y_segments=1,size=200);bm.to_mesh(pl)
po=bpy.data.objects.new('pl',pl);sc.collection.objects.link(po);m=bpy.data.materials.new('f');m.use_nodes=True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.03,.035,.06,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.3;pl.materials.append(m)
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=48;sc.cycles.use_denoising=True
sc.render.resolution_x=640;sc.render.resolution_y=800;sc.render.filepath=out
sc.view_settings.view_transform='AgX'
bpy.ops.render.render(write_still=True)

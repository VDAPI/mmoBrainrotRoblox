import bpy, math
from mathutils import Vector

def pv(C, yaw=25, dist=11.5, h=0.0, lens=50):
    for c in bpy.data.collections:
        vis = (c.name==C)
        c.hide_viewport = not vis; c.hide_render = not vis
    for o in bpy.context.scene.collection.objects:
        if o.type=='MESH': o.hide_render=True; o.hide_viewport=True
    cam=bpy.data.objects.get("PrevCam")
    if not cam:
        cd=bpy.data.cameras.new("PVCam"); cam=bpy.data.objects.new("PVCam",cd); bpy.context.scene.collection.objects.link(cam)
    cam.data.lens=lens
    a=math.radians(yaw); tgt=Vector((0,0,h-0.3))
    cam.location=tgt+Vector((math.sin(a)*dist, math.cos(a)*dist, 1.5))
    cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=cam
    sun=bpy.data.objects.get("PVSun")
    if not sun:
        ld=bpy.data.lights.new("PVSun","SUN"); ld.energy=3.5; sun=bpy.data.objects.new("PVSun",ld); bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler=(math.radians(50),0,math.radians(30+yaw))

    for w in bpy.context.window_manager.windows:
        for ar in w.screen.areas:
            if ar.type=='VIEW_3D':
                ar.spaces.active.region_3d.view_perspective='CAMERA'

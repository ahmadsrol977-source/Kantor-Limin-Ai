#!/usr/bin/env python3
"""ANK STUDIO 3D renderer. Run inside Blender:
blender -b --python mesin/render_3d.py -- plan.json audio.wav output.mp4
Stylized 3D characters, scene geometry, animated blocking and cinematic lighting.
"""
import bpy, sys, os, json, math, subprocess, tempfile
from mathutils import Vector

FPS = 15
W, H = 360, 640
ROOT = os.path.abspath(os.getcwd())

def args_after_dash():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(a) != 3:
        raise SystemExit("Pemakaian: -- plan.json audio.wav output.mp4")
    return [os.path.abspath(x) for x in a]

def mat(name, color, rough=0.55, metal=0.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if emission:
        em = bs.inputs.get("Emission Color") or bs.inputs.get("Emission")
        if em: em.default_value = (*color, 1)
        strength = bs.inputs.get("Emission Strength")
        if strength: strength.default_value = emission
    return m

INK = mat("Midnight ink", (0.025, 0.045, 0.075), .35)
WHITE = mat("Warm porcelain", (.91, .94, .96), .32)
TEAL = mat("Deep teal", (.035, .42, .40), .38)
CORAL = mat("Coral", (.91, .24, .18), .4)
GOLD = mat("Warm gold", (.92, .61, .19), .3, .25)
SKIN = mat("Soft warm skin", (.78, .55, .39), .48)
DARK = mat("Dark charcoal", (.055, .075, .10), .62)
GRASS = mat("Garden green", (.08, .25, .16), .85)
ROAD = mat("Road", (.075, .09, .12), .92)
WALL = mat("Warm concrete", (.32, .37, .41), .8)
GLASS = mat("Window glow", (.95, .66, .28), .25, .1, 1.2)
BLUE = mat("Sky blue", (.10, .22, .34), .85)

def smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons: p.use_smooth = True
    return obj

def parent(obj, p):
    obj.parent = p
    return obj

def cube(name, loc, scale, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("Soft machined edges", "BEVEL")
        mod.width, mod.segments = bevel, 3
        o.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return o

def sphere(name, loc, scale, material, p=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    smooth(o)
    if p: parent(o, p)
    return o

def cylinder(name, loc, radius, depth, material, p=None, bevel=.025):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    smooth(o)
    if bevel:
        b = o.modifiers.new("Rounded ends", "BEVEL")
        b.width, b.segments = bevel, 3
        o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    if p: parent(o, p)
    return o

def key_visibility(obj, start, end):
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=max(1, start-1))
    obj.hide_render = False
    obj.keyframe_insert(data_path="hide_render", frame=start)
    obj.keyframe_insert(data_path="hide_render", frame=end)
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=end+1)

def make_bone(pivot, name, length, radius, material):
    cylinder(name, (0, 0, -length/2), radius, length, material, pivot, .045)

def make_rig(index, accent):
    root = bpy.data.objects.new("Character_%02d_root" % index, None)
    bpy.context.collection.objects.link(root)
    cloth = accent
    sphere("Torso_%02d" % index, (0, 0, 1.62), (.34, .25, .58), cloth, root)
    sphere("Pelvis_%02d" % index, (0, 0, 1.12), (.28, .24, .22), cloth, root)
    cylinder("Neck_%02d" % index, (0, 0, 2.17), .105, .22, SKIN, root, .035)
    sphere("Head_%02d" % index, (0, -.005, 2.52), (.32, .29, .36), SKIN, root)
    # Face points toward camera (-Y).
    for side in (-1, 1):
        sphere("Eye_%02d" % index, (side*.115, -.274, 2.56), (.035, .022, .052), INK, root)
    sphere("Mouth_%02d" % index, (0, -.294, 2.40), (.075, .018, .025), CORAL, root)
    # Hair cap, subtle and consistent.
    sphere("Hair_%02d" % index, (0, .005, 2.78), (.30, .27, .13), INK, root)
    limbs = {}
    for side, label in ((-1, "L"), (1, "R")):
        sh = bpy.data.objects.new("Arm_%s_%02d" % (label,index), None)
        bpy.context.collection.objects.link(sh); sh.parent=root
        sh.location=(side*.31, 0, 2.04)
        make_bone(sh, "UpperArm_"+label, .53, .095, cloth)
        sphere("Elbow_"+label, (0,0,-.53), (.105,.105,.105), cloth, sh)
        el = bpy.data.objects.new("Forearm_%s_%02d" % (label,index), None)
        bpy.context.collection.objects.link(el); el.parent=sh; el.location=(0,0,-.53)
        make_bone(el, "Forearm_"+label, .47, .078, cloth)
        sphere("Hand_"+label, (0,0,-.49), (.105,.095,.105), SKIN, el)
        limbs["arm"+label]=(sh,el)
        hip = bpy.data.objects.new("Leg_%s_%02d" % (label,index), None)
        bpy.context.collection.objects.link(hip); hip.parent=root
        hip.location=(side*.15, 0, 1.06)
        make_bone(hip, "Thigh_"+label, .57, .125, cloth)
        sphere("Knee_"+label, (0,0,-.57), (.13,.13,.13), cloth, hip)
        knee = bpy.data.objects.new("Shin_%s_%02d" % (label,index), None)
        bpy.context.collection.objects.link(knee); knee.parent=hip; knee.location=(0,0,-.57)
        make_bone(knee, "Shin_"+label, .55, .095, cloth)
        sphere("Foot_"+label, (0,-.10,-.57), (.13,.23,.10), DARK, knee)
        limbs["leg"+label]=(hip,knee)
    return {"root":root,"limbs":limbs}

def pose_values(pose, phase):
    wave = math.sin(phase)
    if pose in ("jalan","walk","walking"):
        return (.48*wave, -.48*wave, -.52*wave, .52*wave)
    if pose in ("lari","run","running"):
        return (.92*wave, -.92*wave, -.95*wave, .95*wave)
    if pose in ("lompat","jump","senang"):
        return (-1.7, 1.7, .15, -.15)
    if pose in ("tunjuk","point"):
        return (-.1, -1.65, .0, .0)
    if pose in ("angkat","kaget","react","surprised"):
        return (1.8, -1.8, .0, .0)
    if pose in ("pikir","think","look"):
        return (.05, -.55, .0, .0)
    if pose in ("jelaskan","talk","speak","gesture"):
        return (.1, -1.05 + .16*wave, .0, .0)
    if pose in ("sedih","sad"):
        return (-.12, .12, .12, -.12)
    return (.08*wave, -.08*wave, .035*wave, -.035*wave)

def animate_rig(rig, start, end, x, slot, pose, move):
    root, limbs = rig["root"], rig["limbs"]
    root.scale=(.001,.001,.001); root.keyframe_insert(data_path="scale", frame=max(1,start-1))
    root.scale=(1,1,1); root.keyframe_insert(data_path="scale", frame=start)
    root.scale=(1,1,1); root.keyframe_insert(data_path="scale", frame=end)
    root.scale=(.001,.001,.001); root.keyframe_insert(data_path="scale", frame=end+1)
    duration=max(1,end-start)
    walking = pose in ("jalan","walk","walking","lari","run","running") or move in ("walk","run","walking","running")
    for f in range(start, end+1, 3):
        p=(f-start)/duration
        ph=p*math.pi*8
        a,b,c,d=pose_values("lari" if move in ("run","running") else ("jalan" if move in ("walk","walking") else pose), ph)
        root.location=(x + ((p-.5)*.9 if walking else 0), 0, .035*abs(math.sin(ph)) if walking else .018*math.sin(ph))
        root.rotation_euler=(0, 0, .035*math.sin(ph*.5))
        root.keyframe_insert(data_path="location", frame=f)
        root.keyframe_insert(data_path="rotation_euler", frame=f)
        for key,val in (("armL",a),("armR",b),("legL",c),("legR",d)):
            upper, lower=limbs[key]
            upper.rotation_euler[1]=val
            upper.rotation_euler[0]=(-.65 if key.startswith("arm") and abs(val)>1.3 else .0)
            upper.keyframe_insert(data_path="rotation_euler", frame=f)
            lower.rotation_euler[1]=(-val*.45 if key.startswith("leg") else val*.25)
            lower.keyframe_insert(data_path="rotation_euler", frame=f)
    # Hold final key to prevent interpolation beyond the scene.
    root.keyframe_insert(data_path="location", frame=end)

def look_at(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def area_light(name, loc, energy, color, size, target=(0,0,1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o=bpy.context.object; o.name=name; o.data.energy=energy; o.data.color=color; o.data.shape="DISK"; o.data.size=size
    # Disable costly real-time shadows on software-rendered CI; retain three-point lighting.
    if hasattr(o.data, "use_shadow"): o.data.use_shadow=False
    look_at(o,target)
    return o

def scene_environment(loc, start, end, props):
    made=[]
    def add(o):
        made.append(o); key_visibility(o,start,end); return o
    loc=(loc or "jalan_kota").lower()
    # A real 3D floor, perspective props and set dressing.
    floor_mat = GRASS if loc in ("taman","lapangan") else ROAD if loc in ("jalan_kota","halte","pasar") else WALL
    add(cube("Set floor",(0,1,-.18),(18,24,.3),floor_mat,.08))
    if loc in ("jalan_kota","halte","pasar"):
        for side in (-1,1):
            for i in range(3):
                xx=side*(3.4+i*.9); yy=2.5+i*2.2; hh=3.0+(i%3)*1.2
                add(cube("City building",(xx,yy,hh/2-.05),(1.15,1.25,hh),BLUE if i%2 else DARK,.07))
                for z in (1, 2, 3):
                    for wx in (-.28,.28):
                        add(cube("Lit window",(xx+wx,yy-.635,z*.62),( .18,.025,.25),GLASS,.015))
            add(cylinder("Street lamp",(side*2.5,1.8,2.15),.045,4.3,GOLD))
            add(sphere("Street lamp glow",(side*2.5,1.8,4.25),(.12,.12,.12),GLASS))
        for i in range(5):
            add(cube("Road marking",(0,-2+i*1.0,.0),(.12,.55,.025),GOLD,.01))
        if loc=="halte":
            add(cube("Bus stop roof",(0,2.2,2.5),(4,.7,.15),DARK,.08))
            for x in (-1.8,1.8): add(cylinder("Bus stop post",(x,2.2,1.25),.055,2.5,GOLD))
        if loc=="pasar":
            for x in (-2,0,2):
                add(cube("Market awning",(x,2.5,2.1),(1.5,.9,.12),CORAL,.06))
    elif loc in ("taman","lapangan"):
        for x,y in ((-3,2),(3,3),(-4,6),(4,7)):
            add(cylinder("Tree trunk",(x,y,1.0),.16,2.0,mat("Bark_%s_%s"%(x,y),(.22,.12,.065))))
            add(sphere("Tree canopy",(x,y,2.55),(1.0,.9,1.05),GRASS))
        add(sphere("Distant hill",(0,8,1.0),(7,2,1.5),GRASS))
    elif loc in ("masjid","halaman_masjid"):
        add(cube("Mosque body",(0,3,1.35),(5,3,2.7),WALL,.12))
        add(sphere("Mosque dome",(0,3,3.0),(1.55,1.45,1.0),GOLD))
        for x in (-2.1,2.1):
            add(cylinder("Minaret",(x,3,2.4),.18,4.8,WHITE))
            add(sphere("Minaret cap",(x,3,4.9),(.25,.25,.32),GOLD))
        add(cube("Mosque door",(0,1.47,1.0),(.9,.08,1.8),DARK,.08))
    else:
        add(cube("Interior back wall",(0,3,2.2),(9,.25,4.5),WALL,.08))
        add(cube("Window frame",(-2.4,2.82,2.7),(1.8,.08,1.6),BLUE,.04))
        add(cube("Window light",(-2.4,2.75,2.7),(1.55,.04,1.35),GLASS,.02))
        if loc in ("kelas","sekolah","classroom"):
            add(cube("Classroom board",(0,2.75,2.2),(3,.1,1.1),DARK,.04))
            for x in (-2,2): add(cube("Student desk",(x,.7,.65),(1.4,.7,.12),GOLD,.04))
        else:
            add(cube("Room table",(1,1,.7),(2,.9,.12),GOLD,.05))
            add(cube("Room sofa",(-2,1,.55),(1.6,.8,.8),TEAL,.12))
    # Optional props from visual director, represented by simple 3D set objects.
    for i,p in enumerate((props or [])[:3]):
        if str(p).lower() in ("mobil","bus","car"):
            add(cube("Vehicle body",(2.3,-.2,.55),(1.7,.8,.65),CORAL,.18))
            for wx in (1.75,2.85): add(sphere("Vehicle wheel",(wx,-.65,.25),(.22,.12,.22),INK))
        elif str(p).lower() in ("bangku","kursi","bench"):
            add(cube("Bench seat",(-2,.5,.55),(1.5,.45,.12),GOLD,.04))
            for x in (-2.55,-1.45): add(cube("Bench leg",(x,.5,.25),(.1,.12,.5),DARK))
    return made

def srt_time(sec):
    ms=max(0,int(round(sec*1000))); h=ms//3600000; ms%=3600000; m=ms//60000; ms%=60000; s=ms//1000; ms%=1000
    return "%02d:%02d:%02d,%03d"%(h,m,s,ms)

def make_srt(plan, path, total):
    rows=[]; idx=1; scenes=plan["adegan"]
    for i,sc in enumerate(scenes):
        st=float(sc.get("start",0))
        en=float(scenes[i+1]["start"]) if i+1<len(scenes) else float(plan["durasi"])
        lines=sc.get("kalimat") or []
        if isinstance(lines,str): lines=[lines]
        if not lines: continue
        span=max(.6,en-st)/len(lines)
        for j,line in enumerate(lines):
            a=st+j*span; b=min(en,a+span+.12)
            txt=str(line).strip()
            if txt:
                rows += [str(idx),srt_time(a)+" --> "+srt_time(b),txt,""]
                idx+=1
    with open(path,"w",encoding="utf-8") as f: f.write("\n".join(rows))

def main():
    plan_path,audio_path,out_path=args_after_dash()
    with open(plan_path,encoding="utf-8") as f: plan=json.load(f)
    scenes=plan.get("adegan") or []
    if not scenes: raise SystemExit("plan.json tidak memiliki adegan")
    duration=float(plan.get("durasi",0))
    test_seconds=int(os.environ.get("ANK_TEST_SECONDS","0") or "0")
    if test_seconds>0:
        duration=min(duration,float(test_seconds))
        plan["durasi"]=duration
        scenes=[sc for sc in scenes if float(sc.get("start",0))<duration]
        plan["adegan"]=scenes
        print("ANK UJI: render dibatasi menjadi %.1f detik" % duration,flush=True)
    if duration<=0: raise SystemExit("Durasi plan tidak valid")
    total=duration+3.0
    # Clear default scene.
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    # Eevee keeps the scene fully 3D while avoiding the multi-second-per-frame
    # Cycles CPU cost on GitHub-hosted runners.
    engine_ids={item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in engine_ids:
        scene.render.engine="BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in engine_ids:
        scene.render.engine="BLENDER_EEVEE"
    else:
        raise SystemExit("Blender tidak menyediakan Eevee; engine tersedia: "+", ".join(sorted(engine_ids)))
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples=4
    # CPU-only GitHub runners are very slow at high pixel counts. Render a clean
    # 360x640 3D master at 15 fps, then upscale and conform to 30 fps in FFmpeg.
    scene.render.resolution_x=W; scene.render.resolution_y=H; scene.render.resolution_percentage=100
    scene.render.fps=FPS
    # Render to PNG frames: some Blender builds (including certain 5.x CI builds)
    # are compiled without the FFmpeg image-output enum. Encode the frames with
    # the system ffmpeg binary after Blender finishes.
    frame_dir=os.path.join(tempfile.gettempdir(),"ank_3d_frames")
    os.makedirs(frame_dir,exist_ok=True)
    for old in os.listdir(frame_dir):
        if old.startswith("frame_") and old.endswith(".png"):
            try: os.remove(os.path.join(frame_dir,old))
            except OSError: pass
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.filepath=os.path.join(frame_dir,"frame_")
    scene.view_settings.view_transform="Standard"
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    scene.render.threads_mode="FIXED"; scene.render.threads=2
    scene.world=bpy.data.worlds.new("ANK cinematic world")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.025,.04,.07,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=.35
    # Floor and studio lighting.
    cube("Infinite ground",(0,0,-.38),(200,200,.3),DARK)
    area_light("Key softbox",(-4,-5,7),1150,(1.0,.82,.65),5)
    area_light("Cool fill",(4,-3,4),850,(.55,.72,1.0),4)
    area_light("Rim light",(0,4,6),1300,(1.0,.68,.34),3)
    bpy.ops.object.camera_add(location=(0,-9,3.25))
    cam=bpy.context.object; cam.name="Cinematic camera"; cam.data.lens=48
    scene.camera=cam
    rigs=[make_rig(0,TEAL),make_rig(1,CORAL),make_rig(2,GOLD)]
    all_env=[]
    for i,sc in enumerate(scenes):
        st=float(sc.get("start",0))
        en=float(scenes[i+1]["start"]) if i+1<len(scenes) else duration
        sf=1+int(round(st*FPS)); ef=max(sf+1,int(round(en*FPS)))
        visual=sc.get("visual") or {}
        loc=visual.get("lokasi","jalan_kota")
        env=scene_environment(loc,sf,ef,visual.get("properti",[]))
        all_env.extend(env)
        actors=sc.get("tokoh") or []
        if not actors:
            move=str(visual.get("gerak") or "walk")
            actors=[{"pose":{"walk":"jalan","run":"lari","talk":"jelaskan","point":"tunjuk","think":"pikir","react":"kaget","jump":"lompat"}.get(move, "jalan")}]
        actors=actors[:3]
        xs=[-1.15,0,1.15] if len(actors)==3 else ([-.72,.72] if len(actors)==2 else [0])
        for slot,rig in enumerate(rigs):
            if slot<len(actors):
                actor=actors[slot]
                pose=str(actor.get("pose") or "diam")
                move=str(visual.get("gerak") or "")
                emotion=str(visual.get("emosi") or "tenang")
                # Emosi sutradara memengaruhi bahasa tubuh bila adegan bukan aksi berpindah tempat.
                if move not in ("walk","run") and pose in ("diam","jelaskan"):
                    pose={"cemas":"kaget","sedih":"sedih","marah":"tunjuk","terkejut":"kaget","berpikir":"pikir","senang":"senang"}.get(emotion,pose)
                animate_rig(rig,sf,ef,xs[slot],slot,pose,move)
            else:
                root=rig["root"]
                root.scale=(.001,.001,.001); root.keyframe_insert(data_path="scale",frame=max(1,sf-1))
                root.scale=(.001,.001,.001); root.keyframe_insert(data_path="scale",frame=ef+1)
        shot=str(visual.get("shot") or "medium")
        dist={"wide":11.5,"medium":9.0,"close":7.0,"low":9.3,"over_shoulder":8.2}.get(shot,9.0)
        # Lensa ditentukan oleh arahan sutradara per adegan, dengan fallback menurut shot.
        lens=float(visual.get("lensa") or {"wide":24,"medium":35,"close":85,"low":35,"over_shoulder":50}.get(shot,35))
        cam.data.lens=lens
        cam.data.keyframe_insert(data_path="lens",frame=sf)
        cam.data.keyframe_insert(data_path="lens",frame=ef)
        camera_move=str(visual.get("kamera") or "push")
        pan=({"pan_left":-.8,"pan_right":.8}.get(camera_move,0))
        loc_cam=(pan,-dist,3.0 if shot!="low" else 1.9)
        cam.location=loc_cam
        look_at(cam,(0,0,1.45))
        cam.keyframe_insert(data_path="location",frame=sf)
        cam.keyframe_insert(data_path="rotation_euler",frame=sf)
        if camera_move=="push": cam.location=(pan,-max(6.2,dist-.65),3.0 if shot!="low" else 1.9)
        elif camera_move=="pull": cam.location=(pan,-dist-.65,3.0)
        elif camera_move=="pan_left": cam.location=(pan-.45,-dist,3.0)
        elif camera_move=="pan_right": cam.location=(pan+.45,-dist,3.0)
        look_at(cam,(0,0,1.45))
        cam.keyframe_insert(data_path="location",frame=ef)
        cam.keyframe_insert(data_path="rotation_euler",frame=ef)
    # 3D closing title for the final three seconds.
    bpy.ops.object.text_add(location=(0,-.25,1.55), rotation=(math.radians(90),0,0))
    title=bpy.context.object; title.name="ANK STUDIO closing title"; title.data.body="ANK STUDIO"
    title.data.align_x="CENTER"; title.data.align_y="CENTER"; title.data.size=.38; title.data.extrude=.012
    title.data.materials.append(GOLD)
    title.hide_render=True; title.keyframe_insert(data_path="hide_render",frame=max(1,int(duration*FPS)))
    title.hide_render=False; title.keyframe_insert(data_path="hide_render",frame=int((duration+.3)*FPS))
    title.hide_render=True; title.keyframe_insert(data_path="hide_render",frame=int((duration+3.1)*FPS))
    scene.frame_start=1; scene.frame_end=int(total*FPS)
    # Keep animated motion smooth and avoid overshooting at scene cuts.
    for ob in bpy.data.objects:
        action = ob.animation_data.action if ob.animation_data else None
        # Blender 5.x uses layered Actions and no longer exposes action.fcurves
        # on every Action. Preserve compatibility with legacy Actions when present;
        # boolean hide_render channels are discrete and do not need manual easing.
        for fc in getattr(action, "fcurves", ()) if action else ():
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
    scene.frame_set(1)
    silent=os.path.join(tempfile.gettempdir(),"ank_3d_silent.mp4")
    scene.render.filepath=os.path.join(frame_dir,"frame_")
    print("ANK 3D: rendering %d frame PNG pada %dx%d" % (scene.frame_end,W,H),flush=True)
    bpy.ops.render.render(animation=True)
    first_frame=os.path.join(frame_dir,"frame_%04d.png" % scene.frame_start)
    if not os.path.exists(first_frame):
        raise SystemExit("Blender tidak menghasilkan frame PNG: "+first_frame)
    encode=["ffmpeg","-y","-v","error","-framerate",str(FPS),"-start_number",str(scene.frame_start),
            "-i",os.path.join(frame_dir,"frame_%04d.png"),"-frames:v",str(scene.frame_end),
            "-vf","fps=30,scale=720:1280:flags=lanczos","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",silent]
    print("ANK 3D: menggabungkan frame PNG menjadi video sementara",flush=True)
    subprocess.run(encode,check=True)
    if not os.path.exists(silent): raise SystemExit("FFmpeg tidak menghasilkan video 3D sementara.")
    srt=os.path.join(tempfile.gettempdir(),"ank_subtitles.srt")
    make_srt(plan,srt,total)
    cmd=["ffmpeg","-y","-v","error","-i",silent,"-i",audio_path,"-vf","fps=30,scale=1080:1920:flags=lanczos,subtitles='%s':force_style='FontName=DejaVu Sans,FontSize=42,Bold=1,Outline=3,Shadow=1,Alignment=2,MarginV=250'" % srt.replace("\\","/"),"-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-af","apad","-t","%.2f"%total,"-c:a","aac","-b:a","192k","-movflags","+faststart",out_path]
    print("ANK 3D: menyatukan subtitle dan narasi",flush=True)
    subprocess.run(cmd,check=True)
    print("ANK 3D selesai:",out_path,flush=True)

if __name__=="__main__":
    main()

import bpy, os, sys, time
a = sys.argv[sys.argv.index("--")+1:]
pct, smp, f0, f1, out = int(a[0]), int(a[1]), int(a[2]), int(a[3]), a[4]; step = int(a[5]) if len(a) > 5 else 1
sc = bpy.context.scene
sc.render.engine = "CYCLES"; c = sc.cycles
c.device = "CPU"; c.samples = smp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.05
c.use_denoising = True
try: c.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
c.max_bounces = 3; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 6
c.use_light_tree = True
sc.render.resolution_percentage = pct
sc.render.use_motion_blur = False
sc.render.threads_mode = "AUTO"; sc.render.use_persistent_data = True
sc.render.use_overwrite = False; sc.render.use_placeholder = True
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
sc.frame_start, sc.frame_end = f0, f1; sc.frame_step = step
sc.render.filepath = os.path.join(out, "")
t = time.time(); bpy.ops.render.render(animation=True)
print(f"FASTRENDER {f1-f0+1} frames {time.time()-t:.1f}s")

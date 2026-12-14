"""studio.py: the Blender side of the kit. story/scene.py does `from studio import *` and builds the whole Short with it.

Run through kit/render.py, never by hand:
    BLENDER -b --factory-startup --python kit/render.py -- story --stills auto      one still per shot (fast look check)
    BLENDER -b --factory-startup --python kit/render.py -- story                    the full render, frames to story/frames/

What is in here (all free, all built in code, no downloads):
    timing      T.at("word"), T.end("word"), T.line(i), T.dur   word times from story/timing.json
    looks       day / golden / night / dusk / indoor / overcast skies and sun, switched per shot
    materials   M(color, kind=...) paint wood planks brick stone cobble grass dirt sand water metal gold glass glow fabric rock snow
    shapes      box cyl cone ball rock_shape prism plane tube text3d, all with soft bevels
    props       tree bush rock lamp_post fence bench barrel crate cart flag house house_row window door table chair shelf
                candle lantern sign clouds mountains terrain water road rails chain arrow crowd_spots
    characters  C = char("name", at, face) then C.walk C.move C.say C.expr C.gesture C.gag C.tilt C.hide C.show
    camera      shot(t0, t1, target, yaw, pitch, dist, lens, ...): every shot moves; hard cut at each shot start
The 2.5D look: 3D sets with soft light and depth of field, flat 2D people who always turn to the camera.

v2 (richer 3D sets; every v1 call still works the same way):
    PBR(name, scale, tint, tint_k, sat, val, contrast, disp, ...)   a Poly Haven CC0 texture material (kit/assets.py fetches them)
    M(color, kind, pbr="brick")       any old M() call can opt into a texture; use_pbr(True) upgrades brick/stone/planks/... for the whole scene
    relief(ob, disp, res, near)       real geometry relief: the mesh is split finer near `near`, then a Displace modifier
    world(hdri=True, strength, show)  Poly Haven sky light mixed with the kit's own sun and painted sky
    haze(amount, start, depth)        distance haze (cheap, from the mist pass); fog(density) = real volumetric fog
    PBR(..., soft=0.6) / use_pbr(soft=)  blur the colour map so textures read hand-painted (the stylized game-art look)
    sets        canyon_wall(style="painted"|"strata") pebbles cactus tunnel_portal telegraph_line rails(..., pbr=True, pebble_r=)
                curtain carpet(pattern=) panelling smoke prop_model (Poly Haven models) kit_model (Kenney CC0 packs)
    characters  now get a soft inner shadow, a light edge on hats and bodies, and a contact shadow (char(..., shadow=False) turns it off)"""
import bpy, bmesh, json, math, os, random
from mathutils import Vector, Euler, Matrix

STORY = os.environ["STUDIO_STORY"]
KIT = os.path.dirname(os.path.abspath(__file__))
FPS = 30
PREVIEW = os.environ.get("STUDIO_PREVIEW") == "1"
ASSETS = os.path.abspath(os.path.expanduser(os.environ.get("STUDIO_ASSETS", "~/.cache/stickman-studio/polyhaven")))
OPTS = {"hdri": os.environ.get("STUDIO_HDRI", "1") == "1", "hdri_k": 1.0, "hdri_show": False,
        "shade": os.environ.get("STUDIO_SHADE", "1") == "1", "pbr_auto": os.environ.get("STUDIO_PBR") == "auto",
        "haze": 0.0, "haze_start": 20.0, "haze_depth": 160.0, "pbr_soft": 0.6,
        "painted": False, "paint_line": 0.58, "paint_patch": 0.07, "toon": False, "house_extras": False}
_MANI = None
_MATS, _IMGS = {}, {}
_CHARS, _SHOTS, _LOOKS_AT = [], [], []
_RNG = random.Random(11)

# ------------------------------------------------------------------ small helpers

def fr(t):
    """time in seconds -> frame number (frame 1 = 0.0 s)"""
    return int(round(t * FPS)) + 1


def ease(s, kind="inout"):
    s = max(0.0, min(1.0, s))
    if kind == "in": return s * s * s
    if kind == "out": return 1 - (1 - s) ** 3
    if kind == "linear": return s
    if kind == "back":
        c = 1.70158 * 1.15
        return 1 + (c + 1) * (s - 1) ** 3 + c * (s - 1) ** 2
    return s * s * (3 - 2 * s)


def lerp(a, b, s):
    if isinstance(a, (int, float)): return a + (b - a) * s
    return Vector(a).lerp(Vector(b), s)


def V(*a):
    return Vector(a[0]) if len(a) == 1 else Vector(a)


def _try(obj, name, value):
    try:
        setattr(obj, name, value)
        return True
    except Exception:
        return False


def shash(text):
    """a stable number from a name (Python's own hash() changes every run)"""
    import zlib
    return zlib.crc32(str(text).encode("utf-8"))


def rnd(seed=None):
    return random.Random(seed) if seed is not None else _RNG


# ------------------------------------------------------------------ timing

class Timing:
    """word times from story/timing.json (written by kit/voice.py)"""

    def __init__(self, path):
        d = json.load(open(path, encoding="utf-8"))
        self.lines = d["lines"]
        self.words = []
        for li, L in enumerate(self.lines):
            for w in L["words"]:
                self.words.append({"w": w["w"], "n": _norm(w["w"]), "s": w["s"], "e": w["e"], "line": li})
        self.dur = float(d.get("video_end", d["voice_end"] + 0.35))
        self.voice_end = float(d["voice_end"])

    def _find(self, word, n=None, after=None):
        k = _norm(word)
        hits = [w for w in self.words if w["n"] == k and w["s"] >= (after or 0.0) - 1e-6]
        if len(hits) < (n or 1):
            near = sorted({w["w"] for w in self.words if k[:3] and w["n"].startswith(k[:3])})
            raise KeyError(f"word '{word}' (#{n or 1}, after {after or 0:.2f} s) is not in the narration. Similar: {near[:8]}")
        if n is None and after is None and len(hits) > 1:
            # "Every" also matches the "every" said 10 seconds earlier: a silent wrong time breaks shots, so stop here
            raise KeyError(f"word '{word}' is said {len(hits)} times (at " + ", ".join(f"{w['s']:.2f}" for w in hits) +
                           f" s): write T.at('{word}', after=SECONDS) with a time just before the one you mean")
        return hits[(n or 1) - 1]

    def at(self, word, n=None, after=None):
        """start time of this word. Said more than once? Add after=seconds (the first time it is said after that) or n=2"""
        return self._find(word, n, after)["s"]

    def end(self, word, n=None, after=None):
        return self._find(word, n, after)["e"]

    def line(self, i):
        L = self.lines[i]
        return L["start"], L["end"]

    def words_in(self, t0, t1):
        return [w for w in self.words if t0 - 1e-6 <= w["s"] < t1]


def _norm(w):
    return "".join(ch for ch in w.lower() if ch.isalnum())


T = Timing(os.path.join(STORY, "timing.json"))

# ------------------------------------------------------------------ scene setup and looks

LOOKS = {
    # zenith, horizon, ground bounce, world strength, sun energy, sun colour, sun elevation, sun azimuth (deg)
    # v2: hdri = the Poly Haven sky that lights this look (kit/assets.py alias), hdri_k = its strength (the painted sky
    # still fills in with world * (1 - mix)), mix = how much of the light comes from the HDRI, haze = distance haze colour
    "day":      dict(zen=(0.035, 0.20, 0.80), hor=(0.36, 0.62, 0.96), gnd=(0.30, 0.28, 0.22), world=1.0, sun=4.6, sun_col=(1.0, 0.93, 0.80), elev=42, azim=-35,
                     hdri="day", hdri_k=0.9, mix=0.6, haze=(0.55, 0.72, 1.0)),
    "golden":   dict(zen=(0.10, 0.22, 0.66), hor=(1.0, 0.58, 0.30), gnd=(0.36, 0.25, 0.16), world=0.95, sun=4.6, sun_col=(1.0, 0.72, 0.44), elev=16, azim=-60,
                     hdri="golden", hdri_k=0.9, mix=0.55, haze=(1.0, 0.66, 0.42)),
    "dusk":     dict(zen=(0.08, 0.08, 0.32), hor=(0.95, 0.42, 0.36), gnd=(0.16, 0.12, 0.14), world=0.85, sun=2.2, sun_col=(1.0, 0.55, 0.45), elev=7, azim=-70,
                     hdri="dusk", hdri_k=1.2, mix=0.5, haze=(0.85, 0.45, 0.45)),
    "night":    dict(zen=(0.010, 0.025, 0.11), hor=(0.06, 0.10, 0.30), gnd=(0.03, 0.04, 0.07), world=1.0, sun=1.1, sun_col=(0.55, 0.66, 1.0), elev=40, azim=140,
                     hdri="night", hdri_k=6.0, mix=0.35, haze=(0.08, 0.12, 0.30)),
    "overcast": dict(zen=(0.40, 0.48, 0.60), hor=(0.70, 0.73, 0.76), gnd=(0.30, 0.30, 0.30), world=1.3, sun=1.4, sun_col=(0.9, 0.92, 1.0), elev=60, azim=-20,
                     hdri="day", hdri_k=0.7, mix=0.4, haze=(0.72, 0.75, 0.80)),
    "indoor":   dict(zen=(0.30, 0.24, 0.18), hor=(0.36, 0.30, 0.24), gnd=(0.20, 0.16, 0.12), world=0.55, sun=0.0, sun_col=(1.0, 0.9, 0.8), elev=50, azim=0,
                     hdri="indoor", hdri_k=0.6, mix=0.5, haze=(0.36, 0.30, 0.24)),
    # v2 looks: sat = the final grade's saturation (the format reads muted next to v1's 1.12), haze_k = distance haze amount
    # interior: muted warm, low ambient so practical lights and window shafts do the work
    "interior": dict(zen=(0.26, 0.21, 0.17), hor=(0.30, 0.25, 0.20), gnd=(0.16, 0.12, 0.09), world=0.42, sun=0.0, sun_col=(1.0, 0.9, 0.8), elev=50, azim=0,
                     hdri="indoor", hdri_k=0.5, mix=0.45, haze=(0.42, 0.32, 0.24), sat=0.98),
    # sunny exterior: warm sun, a cool blue-violet sky fill in the shade (the format's exterior)
    "sunny":    dict(zen=(0.07, 0.13, 0.52), hor=(0.42, 0.55, 0.85), gnd=(0.26, 0.24, 0.24), world=1.25, sun=4.2, sun_col=(1.0, 0.86, 0.66), elev=38, azim=-40,
                     hdri="day", hdri_k=0.8, mix=0.45, haze=(0.62, 0.70, 0.92), sat=1.02),
    "sunny_gold": dict(zen=(0.12, 0.16, 0.48), hor=(1.0, 0.66, 0.42), gnd=(0.30, 0.22, 0.18), world=1.1, sun=4.0, sun_col=(1.0, 0.70, 0.45), elev=17, azim=-62,
                     hdri="golden", hdri_k=0.8, mix=0.45, haze=(0.95, 0.66, 0.52), sat=1.02),
    "dusk2":    dict(zen=(0.10, 0.09, 0.30), hor=(0.92, 0.48, 0.42), gnd=(0.18, 0.14, 0.16), world=1.0, sun=2.4, sun_col=(1.0, 0.58, 0.45), elev=8, azim=-70,
                     hdri="dusk", hdri_k=1.1, mix=0.45, haze=(0.70, 0.45, 0.55), sat=1.0),
    # round 3 golden hour (the format's exterior): sun 20-30 degrees up and warm, a violet sky fill so the shade goes violet,
    # peach haze beyond 20 m (haze_k = the haze amount this look keys in), lit windows and lamps read as glowing practicals
    "golden_hour": dict(zen=(0.24, 0.40, 0.76), hor=(1.0, 0.63, 0.40), gnd=(0.32, 0.22, 0.19), world=1.05, sun=5.6, sun_col=(1.0, 0.62, 0.34), elev=14, azim=-62,
                        hdri="golden", hdri_k=0.7, mix=0.22, fill=(0.70, 0.70, 1.10), sky_pow=1.5, haze=(1.0, 0.68, 0.50), haze_k=0.5, sat=1.1, sun_glow=1.0),
    "golden_low":  dict(zen=(0.27, 0.36, 0.70), hor=(1.0, 0.56, 0.36), gnd=(0.30, 0.20, 0.19), world=1.0, sun=5.2, sun_col=(1.0, 0.56, 0.30), elev=11, azim=-70,
                        hdri="golden", hdri_k=0.75, mix=0.22, fill=(0.70, 0.66, 1.06), sky_pow=1.6, haze=(1.0, 0.62, 0.46), haze_k=0.55, sat=1.1, sun_glow=1.2),
}


def setup(duration=None, samples=None):
    """empty scene, EEVEE, 1080x1920 at 30 fps, sky, sun, colour management, depth of field"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    dur = duration or T.dur
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, fr(dur) - 1
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 50 if PREVIEW else 100
    ee = sc.eevee
    _try(ee, "taa_render_samples", 8 if PREVIEW else int(samples or os.environ.get("STUDIO_SAMPLES", "24")))
    # v2 light (names checked against Blender 5.2's EEVEE): screen-space ray tracing for reflections and bounce light,
    # horizon-scan AO / GI for contact darkening in corners, more shadow rays and steps for soft contact shadows
    _try(ee, "use_raytracing", True)
    _try(ee, "ray_tracing_method", "SCREEN")
    rto = getattr(ee, "ray_tracing_options", None)
    if rto is not None:
        _try(rto, "resolution_scale", "2"); _try(rto, "trace_max_roughness", 0.6); _try(rto, "use_denoise", True)
    _try(ee, "use_shadows", True)
    _try(ee, "shadow_ray_count", 2 if PREVIEW else 3)
    _try(ee, "shadow_step_count", 8 if PREVIEW else 12)
    _try(ee, "shadow_pool_size", "1536")       # round 3: the palace filled 1024 MB (4890 of 4096 pages)
    _try(ee, "shadow_resolution_scale", 1.0)
    _try(ee, "use_fast_gi", True)
    _try(ee, "fast_gi_method", "GLOBAL_ILLUMINATION")
    _try(ee, "fast_gi_distance", 4.0)
    _try(ee, "fast_gi_resolution", "2")
    _try(ee, "fast_gi_step_count", 8 if PREVIEW else 10)
    _try(ee, "fast_gi_ray_count", 2 if PREVIEW else 3)
    _try(ee, "fast_gi_quality", 0.5)
    _try(ee, "volumetric_tile_size", "8")
    _try(ee, "volumetric_samples", 48)
    _try(ee, "volumetric_end", 250.0)
    _try(ee, "use_volumetric_shadows", True)
    sc.render.use_motion_blur = not PREVIEW
    _try(sc.render, "motion_blur_shutter", 0.5)
    _try(sc.render, "motion_blur_position", "START")
    _try(sc.view_settings, "view_transform", os.environ.get("STUDIO_VIEW", "Standard"))
    _try(sc.view_settings, "look", os.environ.get("STUDIO_LOOK", "Medium High Contrast"))
    _try(sc.view_settings, "exposure", float(os.environ.get("STUDIO_EXPOSURE", "-0.3")))
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    _world()
    sd = bpy.data.lights.new("sun", "SUN"); sd.angle = math.radians(2.0)
    _try(sd, "shadow_maximum_resolution", 0.001)
    _try(sd, "use_shadow_jitter", not PREVIEW)          # soft, physically sized penumbra (needs the TAA samples)
    _try(sd, "shadow_jitter_overblur", 10.0)
    _try(sd, "shadow_filter_radius", 1.0)
    sun = bpy.data.objects.new("sun", sd); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
    cam.data.clip_start = 0.05; cam.data.clip_end = 900
    cam.data.dof.use_dof = True
    for k, v in (("bokeh_max_size", 160.0), ("bokeh_threshold", 1.0), ("use_bokeh_high_quality_slight_defocus", True),
                 ("bokeh_neighbor_max", 10.0), ("bokeh_overblur", 5.0)):
        _try(sc.eevee, k, v)
    cam.data.dof.aperture_fstop = 4.0
    _bloom(sc)
    _apply_look("day", 1)
    return sc


def _world():
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links; N.clear()
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # up = max(z, 0) ** 0.55 blends horizon -> zenith; below the horizon: ground bounce
    up = N.new("ShaderNodeMath"); up.operation = "MAXIMUM"; up.inputs[1].default_value = 0.0; L.new(sep.outputs["Z"], up.inputs[0])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.name = "SKYPOW"; pw.inputs[1].default_value = 0.55; L.new(up.outputs[0], pw.inputs[0])
    zen = N.new("ShaderNodeRGB"); zen.name = "ZEN"; hor = N.new("ShaderNodeRGB"); hor.name = "HOR"; gnd = N.new("ShaderNodeRGB"); gnd.name = "GND"
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; L.new(pw.outputs[0], mix.inputs["Factor"])
    L.new(hor.outputs[0], mix.inputs["A"]); L.new(zen.outputs[0], mix.inputs["B"])
    below = N.new("ShaderNodeMath"); below.operation = "LESS_THAN"; below.inputs[1].default_value = -0.02; L.new(sep.outputs["Z"], below.inputs[0])
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"; L.new(below.outputs[0], mix2.inputs["Factor"])
    L.new(mix.outputs["Result"], mix2.inputs["A"]); L.new(gnd.outputs[0], mix2.inputs["B"])
    bg = N.new("ShaderNodeBackground"); bg.name = "BG"
    # round 3: a sun glow in the painted sky the camera sees (a hot core and a wide warm halo round the sun's direction;
    # SUNDIR / SUNC / SUNK are keyed per look, SUNK = 0 turns it off). The light on the set does not change.
    nrm = N.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; L.new(tc.outputs["Generated"], nrm.inputs[0])
    sdir = N.new("ShaderNodeCombineXYZ"); sdir.name = "SUNDIR"
    dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L.new(nrm.outputs[0], dt.inputs[0]); L.new(sdir.outputs[0], dt.inputs[1])
    def _m(op, a, b):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        (L.new(a, n_.inputs[0]) if not isinstance(a, (int, float)) else n_.inputs[0].__setattr__("default_value", a))
        (L.new(b, n_.inputs[1]) if not isinstance(b, (int, float)) else n_.inputs[1].__setattr__("default_value", b))
        return n_.outputs[0]
    d0 = _m("MAXIMUM", dt.outputs["Value"], 0.0)
    gl_ = _m("ADD", _m("MULTIPLY", _m("POWER", d0, 1400.0), 7.0), _m("ADD", _m("MULTIPLY", _m("POWER", d0, 90.0), 0.9), _m("MULTIPLY", _m("POWER", d0, 7.0), 0.45)))
    sk = N.new("ShaderNodeValue"); sk.name = "SUNK"; sk.outputs[0].default_value = 0.0
    gk = _m("MULTIPLY", gl_, sk.outputs[0])
    sc_ = N.new("ShaderNodeRGB"); sc_.name = "SUNC"; sc_.outputs[0].default_value = (1.0, 0.75, 0.5, 1)
    sm = N.new("ShaderNodeVectorMath"); sm.operation = "SCALE"; L.new(sc_.outputs[0], sm.inputs[0]); L.new(gk, sm.inputs["Scale"])
    ad = N.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; ad.inputs["Factor"].default_value = 1.0
    L.new(mix2.outputs["Result"], ad.inputs["A"]); L.new(sm.outputs["Vector"], ad.inputs["B"])
    L.new(ad.outputs["Result"], bg.inputs["Color"])
    out = N.new("ShaderNodeOutputWorld")
    # v2: the camera sees the painted sky (BG); the light on the set comes from the painted sky (BGL) plus a Poly Haven
    # HDRI sky per look (added lazily by _hdri_bg). Camera rays and light rays split with Light Path > Is Camera Ray.
    fill = N.new("ShaderNodeRGB"); fill.name = "FILL"; fill.outputs[0].default_value = (1, 1, 1, 1)
    fm = N.new("ShaderNodeMix"); fm.data_type = "RGBA"; fm.blend_type = "MULTIPLY"; fm.inputs["Factor"].default_value = 1.0
    L.new(mix2.outputs["Result"], fm.inputs["A"]); L.new(fill.outputs[0], fm.inputs["B"])
    bgl = N.new("ShaderNodeBackground"); bgl.name = "BGL"; L.new(fm.outputs["Result"], bgl.inputs["Color"])
    lp = N.new("ShaderNodeLightPath")
    camk = N.new("ShaderNodeMath"); camk.name = "CAMK"; camk.operation = "MULTIPLY"; camk.inputs[1].default_value = 0.0 if OPTS["hdri_show"] else 1.0
    L.new(lp.outputs["Is Camera Ray"], camk.inputs[0])
    cm = N.new("ShaderNodeMixShader"); cm.name = "CAMMIX"
    L.new(camk.outputs[0], cm.inputs[0]); L.new(bgl.outputs[0], cm.inputs[1]); L.new(bg.outputs[0], cm.inputs[2])
    L.new(cm.outputs[0], out.inputs["Surface"])
    w["light_tail"] = "BGL"            # the node whose output feeds CAMMIX's light input (the end of the HDRI add chain)
    _try(w, "sun_threshold", 1000.0)   # the HDRI sun is clamped out (our own sun lamp gives the direct light and shadows)
    _try(w, "probe_resolution", "512")


_HDRI_SUN = {}


def _hdri_sun_angle(im):
    """horizontal angle (radians, atan2 y/x in world terms) of the brightest spot of an equirectangular HDRI"""
    if im.name in _HDRI_SUN: return _HDRI_SUN[im.name]
    import numpy as np
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    lum = a.reshape(h, w, 4)[..., :3].sum(-1)
    y, x = np.unravel_index(int(np.argmax(lum)), lum.shape)
    phi = ((x + 0.5) / w - 0.5) * 2 * math.pi          # Blender: u = atan2(d.y, -d.x) / 2pi + 0.5
    ang = math.atan2(math.sin(phi), -math.cos(phi))
    _HDRI_SUN[im.name] = ang
    return ang


def _hdri_bg(alias):
    """the Background node lighting the set with one Poly Haven sky (created on first use), or None if not cached"""
    w = bpy.context.scene.world; N = w.node_tree.nodes; L = w.node_tree.links
    name = "HDRI_" + alias
    if name in N: return N[name]
    rec = asset(alias)
    if rec is None or "hdri" not in rec["files"]:
        print(f"world: HDRI '{alias}' is not cached (python kit/assets.py fetch); the painted sky lights this look alone")
        return None
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.name = "HMAP_" + alias; L.new(tc.outputs["Generated"], mp.inputs["Vector"])
    env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(ASSETS, rec["files"]["hdri"]), check_existing=True)
    L.new(mp.outputs["Vector"], env.inputs["Vector"])
    cl = N.new("ShaderNodeVectorMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = (4.0, 4.0, 4.0)   # clamp the sun disc out
    L.new(env.outputs["Color"], cl.inputs[0])
    hb = N.new("ShaderNodeBackground"); hb.name = name; L.new(cl.outputs[0], hb.inputs["Color"])
    hb.inputs["Strength"].default_value = 0.0
    hb["sun_angle"] = _hdri_sun_angle(env.image)
    add = N.new("ShaderNodeAddShader")
    L.new(N[w["light_tail"]].outputs[0], add.inputs[0]); L.new(hb.outputs[0], add.inputs[1])
    L.new(add.outputs[0], N["CAMMIX"].inputs[1])
    add.name = "ADD_" + alias; w["light_tail"] = add.name
    hb.inputs["Strength"].keyframe_insert("default_value", frame=1)     # off until its look starts
    return hb


def _bloom(sc):
    """a soft glow on bright things (lamps, windows, the sun on water). Skipped quietly if this Blender can't."""
    try:
        if hasattr(sc, "compositing_node_group"):
            tree = bpy.data.node_groups.new("comp", "CompositorNodeTree")
            sc.compositing_node_group = tree
            gi = tree.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
            go = tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            bpy.context.view_layer.use_pass_mist = True
            rl = tree.nodes.new("CompositorNodeRLayers")
            gl = tree.nodes.new("CompositorNodeGlare"); gl.name = "BLOOM"
            out = tree.nodes.new("NodeGroupOutput")
            for k, v in (("glare_type", "BLOOM"), ("quality", "MEDIUM")):
                _try(gl, k, v)
            for nm, vs in (("Type", ("BLOOM", "Bloom")), ("Quality", ("MEDIUM", "Medium"))):     # 5.x: menu sockets
                if nm in gl.inputs:
                    any(_try(gl.inputs[nm], "default_value", v) for v in vs)
            for nm, v in (("Threshold", 1.0), ("Strength", 0.45), ("Size", 0.65)):
                if nm in gl.inputs: gl.inputs[nm].default_value = v
            # v2 distance haze: the mist pass (0 near, 1 far) blends the picture toward the look's haze colour
            hf = tree.nodes.new("ShaderNodeMath"); hf.name = "HAZE_AMT"; hf.operation = "MULTIPLY"; hf.use_clamp = True
            hf.inputs[1].default_value = OPTS["haze"]
            bl = tree.nodes.new("CompositorNodeBlur"); bl.name = "HAZE_BLUR"
            if "Size" in bl.inputs:
                try: bl.inputs["Size"].default_value = (6, 6)
                except Exception: _try(bl.inputs["Size"], "default_value", 6)
            tree.links.new(rl.outputs["Mist"], bl.inputs["Image"])
            # round 3: the haze is for things, not the sky (the painted sky keeps its own gradient): depth < 5 km = geometry
            bpy.context.view_layer.use_pass_z = True
            gm = tree.nodes.new("ShaderNodeMath"); gm.name = "HAZE_GEO"; gm.operation = "LESS_THAN"; gm.inputs[1].default_value = 5000.0
            hm2 = tree.nodes.new("ShaderNodeMath"); hm2.operation = "MULTIPLY"
            try:
                tree.links.new(rl.outputs["Depth"], gm.inputs[0])
                tree.links.new(bl.outputs["Image"], hm2.inputs[0]); tree.links.new(gm.outputs[0], hm2.inputs[1])
                tree.links.new(hm2.outputs[0], hf.inputs[0])
            except Exception as e:
                print("haze sky mask skipped:", e); tree.links.new(bl.outputs["Image"], hf.inputs[0])
            hc = tree.nodes.new("CompositorNodeRGB"); hc.name = "HAZE_COL"; hc.outputs[0].default_value = (0.6, 0.75, 1.0, 1.0)
            hm = tree.nodes.new("ShaderNodeMix"); hm.name = "HAZE_MIX"; hm.data_type = "RGBA"
            sock = lambda n, ident: next(s for s in list(n.inputs) + list(n.outputs) if s.identifier == ident)
            tree.links.new(hf.outputs[0], sock(hm, "Factor_Float"))
            tree.links.new(rl.outputs["Image"], sock(hm, "A_Color")); tree.links.new(hc.outputs[0], sock(hm, "B_Color"))
            tree.links.new(sock(hm, "Result_Color"), gl.inputs["Image"])
            sat = float(os.environ.get("STUDIO_SAT", "1.12"))
            hs = tree.nodes.new("CompositorNodeHueSat"); hs.name = "GRADE_SAT"
            for nm, v in (("Saturation", sat), ("Value", 1.0), ("Hue", 0.5), ("Factor", 1.0), ("Fac", 1.0)):
                if nm in hs.inputs: hs.inputs[nm].default_value = v
            tree.links.new(gl.outputs["Image"], hs.inputs["Image"])
            tree.links.new(hs.outputs["Image"], out.inputs[0])
        else:
            sc.use_nodes = True
            tree = sc.node_tree; tree.nodes.clear()
            rl = tree.nodes.new("CompositorNodeRLayers"); gl = tree.nodes.new("CompositorNodeGlare"); comp = tree.nodes.new("CompositorNodeComposite")
            _try(gl, "glare_type", "BLOOM") or _try(gl, "glare_type", "FOG_GLOW")
            _try(gl, "mix", -0.75); _try(gl, "threshold", 1.0)
            tree.links.new(rl.outputs["Image"], gl.inputs["Image"]); tree.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception as e:
        print("bloom skipped:", e)


def _apply_look(name, frame):
    L = LOOKS[name]
    w = bpy.context.scene.world; N = w.node_tree.nodes
    for key, node in (("zen", "ZEN"), ("hor", "HOR"), ("gnd", "GND")):
        N[node].outputs[0].default_value = (*L[key], 1)
        N[node].outputs[0].keyframe_insert("default_value", frame=frame)
    N["BG"].inputs["Strength"].default_value = L["world"]; N["BG"].inputs["Strength"].keyframe_insert("default_value", frame=frame)
    if "SKYPOW" in N:      # how high the horizon colour climbs (golden looks: peach up to half the sky)
        N["SKYPOW"].inputs[1].default_value = L.get("sky_pow", 0.55); N["SKYPOW"].inputs[1].keyframe_insert("default_value", frame=frame)
    if "FILL" in N:
        N["FILL"].outputs[0].default_value = (*L.get("fill", (1.0, 1.0, 1.0)), 1); N["FILL"].outputs[0].keyframe_insert("default_value", frame=frame)
    if "SUNDIR" in N:       # round 3: the sky's sun glow follows the look's sun
        e_, a_ = math.radians(L["elev"]), math.radians(L["azim"])
        for i_, v_ in enumerate((math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_))):
            N["SUNDIR"].inputs[i_].default_value = v_; N["SUNDIR"].inputs[i_].keyframe_insert("default_value", frame=frame)
        N["SUNK"].outputs[0].default_value = L.get("sun_glow", 0.0); N["SUNK"].outputs[0].keyframe_insert("default_value", frame=frame)
        N["SUNC"].outputs[0].default_value = (*L["sun_col"], 1); N["SUNC"].outputs[0].keyframe_insert("default_value", frame=frame)
    sun = bpy.data.objects["sun"]
    sun.data.energy = L["sun"]; sun.data.keyframe_insert("energy", frame=frame)
    sun.data.color = L["sun_col"]; sun.data.keyframe_insert("color", frame=frame)
    sun.rotation_euler = Euler((math.radians(90 - L["elev"]), 0, math.radians(L["azim"])))
    sun.keyframe_insert("rotation_euler", frame=frame)
    # v2: HDRI sky light for this look, turned so its bright side sits where our sun is
    hb = _hdri_bg(L["hdri"]) if (OPTS["hdri"] and L.get("hdri") and "BGL" in N) else None
    mixk = L.get("mix", 0.5) if hb is not None else 0.0
    if "BGL" in N:
        N["BGL"].inputs["Strength"].default_value = L["world"] * (1 - mixk)
        N["BGL"].inputs["Strength"].keyframe_insert("default_value", frame=frame)
    for n in N:
        if n.name.startswith("HDRI_"):
            n.inputs["Strength"].default_value = (L.get("hdri_k", 1.0) * mixk * OPTS["hdri_k"]) if n == hb else 0.0
            n.inputs["Strength"].keyframe_insert("default_value", frame=frame)
    if hb is not None:
        a = math.radians(L["azim"])
        mp = N["HMAP_" + L["hdri"]]
        mp.inputs["Rotation"].default_value = (0, 0, hb["sun_angle"] - math.atan2(-math.cos(a), math.sin(a)))
        mp.inputs["Rotation"].keyframe_insert("default_value", frame=frame)
    tree = getattr(bpy.context.scene, "compositing_node_group", None)
    if tree is not None and "HAZE_COL" in tree.nodes:
        hc = tree.nodes["HAZE_COL"].outputs[0]
        hc.default_value = (*L.get("haze", L["hor"]), 1.0); hc.keyframe_insert("default_value", frame=frame)
    if tree is not None and "HAZE_AMT" in tree.nodes and (L.get("haze_k") is not None or OPTS["haze"] > 0):
        ha = tree.nodes["HAZE_AMT"].inputs[1]
        ha.default_value = L.get("haze_k", OPTS["haze"]); ha.keyframe_insert("default_value", frame=frame)
    if tree is not None and "GRADE_SAT" in tree.nodes and "Saturation" in tree.nodes["GRADE_SAT"].inputs:
        si = tree.nodes["GRADE_SAT"].inputs["Saturation"]
        si.default_value = L.get("sat", float(os.environ.get("STUDIO_SAT", "1.12"))); si.keyframe_insert("default_value", frame=frame)


def world(hdri=True, strength=1.0, show=False):
    """v2 sky light. hdri=True: each look's Poly Haven sky (kit/assets.py) lights the set together with the painted sky
    and the sun lamp; False: the painted sky alone, as in v1. strength scales the HDRI light.
    show=True lets the camera see the HDRI photo sky instead of the painted one (the painted one is closer to the style)."""
    OPTS["hdri"], OPTS["hdri_k"], OPTS["hdri_show"] = bool(hdri), float(strength), bool(show)
    w = bpy.context.scene.world
    if w is not None and "CAMK" in w.node_tree.nodes:
        w.node_tree.nodes["CAMK"].inputs[1].default_value = 0.0 if show else 1.0
    _apply_look("day", 1)


def haze(amount=0.35, start=20.0, depth=160.0, falloff="QUADRATIC"):
    """distance haze: things fade toward the look's haze colour from `start` metres to start + depth.
    Cheap (the mist pass, mixed in the compositor). amount 0 turns it off. Interiors are inside `start`, so they stay clear."""
    OPTS.update(haze=amount, haze_start=start, haze_depth=depth)
    ms = bpy.context.scene.world.mist_settings
    ms.start, ms.depth = start, depth
    _try(ms, "falloff", falloff)
    tree = getattr(bpy.context.scene, "compositing_node_group", None)
    if tree is not None and "HAZE_AMT" in tree.nodes:
        tree.nodes["HAZE_AMT"].inputs[1].default_value = amount


def fog(density=0.02, color=(0.85, 0.80, 0.75), at=None, size=(30, 30, 8), anisotropy=0.3):
    """real volumetric fog (light shafts from windows and lamps, depth in interiors). at=None fills the whole world
    (all sets); at=(x, y, z) + size fills one box (the bottom centre at `at`), which is what a single set usually wants.
    Costs render time: keep density low (0.01 to 0.05)."""
    m = bpy.data.materials.new("fog"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Density"].default_value = density; pv.inputs["Color"].default_value = (*color, 1)
    _try(pv.inputs["Anisotropy"], "default_value", anisotropy)
    if at is None:
        w = bpy.context.scene.world; o = next(n for n in w.node_tree.nodes if n.type == "OUTPUT_WORLD")
        wpv = w.node_tree.nodes.new("ShaderNodeVolumePrincipled")
        wpv.inputs["Density"].default_value = density; wpv.inputs["Color"].default_value = (*color, 1)
        _try(wpv.inputs["Anisotropy"], "default_value", anisotropy)
        w.node_tree.links.new(wpv.outputs[0], o.inputs["Volume"])
        return None
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(pv.outputs[0], o.inputs["Volume"])
    ob = box(size, at, m, bevel=0, name="fog_volume")
    ob.visible_shadow = False
    return ob


def _constant(idblock):
    ad = getattr(idblock, "animation_data", None)
    if not ad or not ad.action: return
    for fc in _fcurves(ad.action):
        for k in fc.keyframe_points: k.interpolation = "CONSTANT"


def _fcurves(action):
    """F-curves of an action in Blender 4.x (action.fcurves) and 5.x (layered actions)"""
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            return list(action.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out += list(cb.fcurves)
    return out


# ------------------------------------------------------------------ materials

def _hex(c):
    if isinstance(c, str):
        h = c.lstrip("#")
        return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
    return tuple(c[:3])


PBR_AUTO = {"brick": "brick", "stone": "castle_stone", "cobble": "cobblestone", "planks": "planks", "wood": "rough_wood",
            "grass": "grass", "dirt": "dirt", "sand": "sandstone", "rock": "red_rock", "fabric": "velvet"}


def use_pbr(on=True, kinds=None, soft=0.6):
    """v2: from here on, M() calls of these kinds use Poly Haven textures tinted to their colour
    (brick stone cobble planks wood grass dirt sand rock fabric). Glowing and see-through materials stay procedural.
    soft = how hand-painted the textures read (0 = photo, 0.6 default, 1.5 = very soft; see PBR)."""
    OPTS["pbr_auto"] = bool(on); OPTS["pbr_soft"] = float(soft)
    if kinds is not None:
        for k in list(PBR_AUTO):
            if k not in kinds: PBR_AUTO.pop(k)


PAINTED_KINDS = {"brick", "stone", "cobble", "planks", "wood", "paint", "grass", "dirt", "sand", "rock", "fabric", "snow", "tiles"}


def use_painted(on=True, kinds=None, line=0.46, patch=0.13):
    """round 3: from here on, M() calls of these kinds give a hand-painted material instead of a photo texture (the
    format's look; overrides use_pbr): every brick, stone, cobble, tile or plank gets one of three flat tones, mortar
    and seams are darker lines, bricks are about 3x real size, big soft value patches break up large walls, no fine noise.
    line = how dark the mortar and seams are (colour x line), patch = strength of the big patches (0 = none)."""
    OPTS["painted"] = bool(on); OPTS["paint_line"] = float(line); OPTS["paint_patch"] = float(patch)
    if kinds is not None:
        PAINTED_KINDS.clear(); PAINTED_KINDS.update(kinds)


def _painted_mat(color, kind, scale, color2, rough, key):
    k = "P|" + (key or f"{kind}|{color}|{color2}|{scale}|{rough}")
    if k in _MATS: return _MATS[k]
    c = _hex(color); c2 = _hex(color2) if color2 else None
    m = bpy.data.materials.new("p_" + kind); _MATS[k] = m
    m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    _try(b.inputs["Specular IOR Level"], "default_value", 0.12)
    b.inputs["Roughness"].default_value = rough if rough is not None else 0.92
    tc = N.new("ShaderNodeTexCoord")
    s = max(float(scale), 1e-3)
    lk = OPTS["paint_line"]

    def mth(op, a, b2=None):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        (L.new(a, n_.inputs[0]) if not isinstance(a, (int, float)) else n_.inputs[0].__setattr__("default_value", a))
        if b2 is not None:
            (L.new(b2, n_.inputs[1]) if not isinstance(b2, (int, float)) else n_.inputs[1].__setattr__("default_value", b2))
        return n_.outputs[0]

    def tone(col, kk):
        return tuple(max(0.0, min(1.0, v * kk)) for v in col)

    def tones(fac, ks, pos, base):
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
        els = cr.color_ramp.elements
        els[0].position = pos[0]; els[1].position = pos[1]
        for p_ in pos[2:]: els.new(p_)
        for e, kk in zip(sorted(els, key=lambda e: e.position), ks): e.color = (*tone(base, kk), 1)
        L.new(fac, cr.inputs["Fac"]); return cr.outputs["Color"]

    def mixc(f, a, bcol):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        (L.new(f, mx.inputs["Factor"]) if not isinstance(f, (int, float)) else mx.inputs["Factor"].__setattr__("default_value", f))
        (L.new(a, mx.inputs["A"]) if not isinstance(a, tuple) else mx.inputs["A"].__setattr__("default_value", (*a, 1)))
        (L.new(bcol, mx.inputs["B"]) if not isinstance(bcol, tuple) else mx.inputs["B"].__setattr__("default_value", (*bcol, 1)))
        return mx.outputs["Result"]

    def vscale(vec, f):
        vm = N.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; L.new(vec, vm.inputs[0]); vm.inputs["Scale"].default_value = f
        return vm.outputs["Vector"]

    def bump(height, strength):
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.invert = True
        L.new(height, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])

    # face-projected coordinates in metres (object space): floors use X/Y, walls facing Y use X/Z, walls facing X use Y/Z.
    # No Mapping node, so the scene's wallify() leaves these alone.
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Normal"], sn.inputs[0])
    ax, ay, az = (mth("ABSOLUTE", sn.outputs[i]) for i in range(3))
    wy = mth("MULTIPLY", mth("GREATER_THAN", ay, ax), mth("GREATER_THAN", ay, az))
    wx = mth("MULTIPLY", mth("GREATER_THAN", ax, ay), mth("GREATER_THAN", ax, az))
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    px, py, pz = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    u = mth("ADD", px, mth("MULTIPLY", wx, mth("SUBTRACT", py, px)))
    v = mth("ADD", py, mth("MULTIPLY", mth("ADD", wy, wx), mth("SUBTRACT", pz, py)))
    if kind == "tiles":     # roof slabs: courses run along the slab's long side (local Y), stacked down the slope (local X)
        u, v = py, px
    cv = N.new("ShaderNodeCombineXYZ"); L.new(u, cv.inputs[0]); L.new(v, cv.inputs[1])
    uv = vscale(cv.outputs[0], 1.0 / s)

    if kind in ("brick", "stone", "tiles"):
        bw, bh, ms = {"brick": (0.75, 0.26, 0.022), "stone": (1.1, 0.5, 0.03), "tiles": (0.42, 0.3, 0.03)}[kind]
        br = N.new("ShaderNodeTexBrick"); L.new(uv, br.inputs["Vector"])
        br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = ms
        _try(br.inputs["Mortar Smooth"], "default_value", 0.15)
        _try(br.inputs["Brick Width"], "default_value", bw); _try(br.inputs["Row Height"], "default_value", bh)
        _try(br.inputs["Bias"], "default_value", 0.0)
        br.inputs["Color1"].default_value = (0, 0, 0, 1); br.inputs["Color2"].default_value = (1, 1, 1, 1)
        br.inputs["Mortar"].default_value = (0.5, 0.5, 0.5, 1)
        col = tones(br.outputs["Color"], (0.76, 0.94, 1.13), (0.0, 0.34, 0.67), c)
        col = mixc(br.outputs["Fac"], col, tone(c2 or c, lk))
        bump(br.outputs["Fac"], 0.12)
    elif kind == "cobble":
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3.2; L.new(uv, vo.inputs["Vector"]); _try(vo, "feature", "F1")
        vo2 = N.new("ShaderNodeTexVoronoi"); vo2.inputs["Scale"].default_value = 3.2; _try(vo2, "feature", "DISTANCE_TO_EDGE"); L.new(uv, vo2.inputs["Vector"])
        _try(vo.inputs["Randomness"], "default_value", 0.85); _try(vo2.inputs["Randomness"], "default_value", 0.85)
        col = tones(vo.outputs["Color"], (0.79, 0.96, 1.12), (0.0, 0.34, 0.67), c)
        ed = N.new("ShaderNodeMapRange"); ed.inputs["From Min"].default_value = 0.018; ed.inputs["From Max"].default_value = 0.042
        ed.inputs["To Min"].default_value = 1.0; ed.inputs["To Max"].default_value = 0.0; L.new(vo2.outputs["Distance"], ed.inputs["Value"])
        col = mixc(ed.outputs["Result"], col, tone(c2 or c, min(0.85, lk * 1.25)))
        bump(ed.outputs["Result"], 0.15)
    elif kind in ("wood", "planks"):
        w_ = N.new("ShaderNodeTexWave"); w_.wave_type = "BANDS"; _try(w_, "bands_direction", "X"); w_.inputs["Scale"].default_value = 1.6
        w_.inputs["Distortion"].default_value = 2.5; w_.inputs["Detail"].default_value = 0.0; L.new(uv, w_.inputs["Vector"])
        if kind == "planks":
            br = N.new("ShaderNodeTexBrick"); L.new(uv, br.inputs["Vector"])
            br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = 0.014
            _try(br.inputs["Brick Width"], "default_value", 2.4); _try(br.inputs["Row Height"], "default_value", 0.5)
            _try(br.inputs["Bias"], "default_value", 0.0); br.offset = 0.5
            br.inputs["Color1"].default_value = (0, 0, 0, 1); br.inputs["Color2"].default_value = (1, 1, 1, 1)
            f = mth("ADD", mth("MULTIPLY", br.outputs["Color"], 0.65), mth("MULTIPLY", w_.outputs["Fac"], 0.35))
            col = tones(f, (0.84, 0.95, 1.06), (0.0, 0.36, 0.64), c)
            col = mixc(br.outputs["Fac"], col, tone(c, lk * 0.95))
            bump(br.outputs["Fac"], 0.1)
        else:
            col = tones(w_.outputs["Fac"], (0.86, 0.97, 1.06), (0.0, 0.4, 0.7), c)
    else:   # paint, fabric, snow, grass, dirt, sand, rock: flat colour in three soft bands
        gk = kind in ("grass", "dirt", "sand", "rock")
        n_ = N.new("ShaderNodeTexNoise"); n_.inputs["Scale"].default_value = 1.3 / s if gk else 0.5
        n_.inputs["Detail"].default_value = 2.0 if gk else 1.0; L.new(tc.outputs["Object"], n_.inputs["Vector"])
        ks = (0.84, 1.0, 1.13) if gk else (0.95, 1.0, 1.045)
        col = tones(n_.outputs["Fac"], ks, (0.0, 0.45, 0.56), c)
    pk = OPTS["paint_patch"]
    if pk > 0:      # big low-frequency value patches (posterised), so a long wall doesn't read as one flat print
        pn = N.new("ShaderNodeTexNoise"); pn.inputs["Scale"].default_value = 0.16; pn.inputs["Detail"].default_value = 0.0
        L.new(tc.outputs["Object"], pn.inputs["Vector"])
        pr = N.new("ShaderNodeMapRange"); pr.interpolation_type = "STEPPED"; _try(pr.inputs["Steps"], "default_value", 2.0)
        pr.inputs["From Min"].default_value = 0.4; pr.inputs["From Max"].default_value = 0.6
        pr.inputs["To Min"].default_value = 1 - pk; pr.inputs["To Max"].default_value = 1 + pk * 0.6
        L.new(pn.outputs["Fac"], pr.inputs["Value"])
        mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1.0
        L.new(col, mu.inputs["A"]); L.new(pr.outputs["Result"], mu.inputs["B"]); col = mu.outputs["Result"]
    if OPTS.get("paint_ground", 0.27) > 0:
        gp = N.new("ShaderNodeNewGeometry"); gs = N.new("ShaderNodeSeparateXYZ"); L.new(gp.outputs["Position"], gs.inputs[0])
        gr = N.new("ShaderNodeMapRange"); gr.inputs["From Min"].default_value = 0.0; gr.inputs["From Max"].default_value = 2.2
        gr.inputs["To Min"].default_value = 1 - OPTS.get("paint_ground", 0.27); gr.inputs["To Max"].default_value = 1.0
        L.new(gs.outputs[2], gr.inputs["Value"])
        fl = mth("GREATER_THAN", az, 0.9)
        gf = mth("ADD", gr.outputs["Result"], mth("MULTIPLY", fl, mth("SUBTRACT", 1.0, gr.outputs["Result"])))
        mu2 = N.new("ShaderNodeMix"); mu2.data_type = "RGBA"; mu2.blend_type = "MULTIPLY"; mu2.inputs["Factor"].default_value = 1.0
        L.new(col, mu2.inputs["A"]); L.new(gf, mu2.inputs["B"]); col = mu2.outputs["Result"]
    L.new(col, b.inputs["Base Color"])
    return m


def M(color="#bbbbbb", kind="paint", rough=None, scale=1.0, var=None, metal=None, emit=0.0, color2=None, bump=None, alpha=1.0, key=None, pbr=None):
    """a stylized procedural material. color: '#rrggbb' or (r, g, b) linear. kind:
    paint (soft mottled colour), wood, planks, brick, stone, cobble, grass, dirt, sand, rock, snow, water, metal, gold, glass,
    glow (emission), fabric (fine weave), stripes (color + color2), checker (color + color2). scale = metres per pattern.
    v2: pbr="brick" (a kit/assets.py alias or Poly Haven id) gives the same call a real texture tinted to `color`
    (the texture keeps its real size; falls back to the procedural kind when the asset isn't cached)."""
    if OPTS["painted"] and kind in PAINTED_KINDS and not emit and alpha >= 1 and metal is None:
        return _painted_mat(color, kind, scale, color2, rough, key)
    if kind == "tiles": kind = "brick"
    if pbr is None and OPTS["pbr_auto"] and kind in PBR_AUTO and not emit and alpha >= 1 and kind not in ("glow", "glass", "water"):
        pbr = PBR_AUTO[kind]
    if pbr and asset(pbr) is not None:
        return PBR(pbr, tint=color, tint_k=0.75, rough=rough, emit=emit, soft=OPTS["pbr_soft"], normal=0.6,
                   key=f"M|{pbr}|{color}|{rough}|{emit}|{OPTS['pbr_soft']}")
    k = key or f"{kind}|{color}|{color2}|{rough}|{scale}|{var}|{metal}|{emit}|{alpha}"
    if k in _MATS: return _MATS[k]
    c = _hex(color)
    c2 = _hex(color2) if color2 else None
    m = bpy.data.materials.new(kind); _MATS[k] = m
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    _try(b.inputs["Specular IOR Level"], "default_value", 0.3)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]

    def noise(sc=4.0, detail=3.0, rgh=0.55):
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = detail
        _try(n.inputs["Roughness"], "default_value", rgh); L.new(vec, n.inputs["Vector"]); return n

    def ramp(fac, a, bcol):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(fac, mx.inputs["Factor"]); mx.inputs["A"].default_value = (*a, 1); mx.inputs["B"].default_value = (*bcol, 1)
        return mx.outputs["Result"]

    def tone(col, k):
        return tuple(max(0.0, min(1.0, v * k)) for v in col)

    def bumpit(height, strength):
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
        L.new(height, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])

    v = var if var is not None else 0.18
    R = 0.6
    if kind in ("paint", "fabric", "snow"):
        n = noise(3.0 / max(scale, 1e-3) * scale, 3, 0.5)
        col = ramp(n.outputs["Fac"], tone(c, 1 - v), tone(c, 1 + v * 0.8))
        L.new(col, b.inputs["Base Color"]); R = 0.65 if kind != "snow" else 0.8
        if kind == "fabric":
            w = N.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 60; L.new(vec, w.inputs["Vector"]); bumpit(w.outputs["Fac"], 0.08)
        else:
            bumpit(n.outputs["Fac"], bump if bump is not None else 0.12)
    elif kind in ("wood", "planks"):
        w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; _try(w, "bands_direction", "Z") ; w.inputs["Scale"].default_value = 2.5
        w.inputs["Distortion"].default_value = 6.0; w.inputs["Detail"].default_value = 2.0; L.new(vec, w.inputs["Vector"])
        col = ramp(w.outputs["Fac"], tone(c, 0.72), tone(c, 1.15))
        if kind == "planks":
            br = N.new("ShaderNodeTexBrick"); L.new(vec, br.inputs["Vector"])
            br.inputs["Scale"].default_value = 1.0; br.inputs["Mortar Size"].default_value = 0.012
            _try(br.inputs["Brick Width"], "default_value", 1.6); _try(br.inputs["Row Height"], "default_value", 0.22)
            br.offset = 0.5; br.squash = 1.0
            br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (0.82, 0.82, 0.82, 1)
            br.inputs["Mortar"].default_value = (0.15, 0.15, 0.15, 1)
            mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
            L.new(col, mul.inputs["A"]); L.new(br.outputs["Color"], mul.inputs["B"]); col = mul.outputs["Result"]
            bumpit(br.outputs["Fac"], 0.35)
        else:
            bumpit(w.outputs["Fac"], 0.15)
        L.new(col, b.inputs["Base Color"]); R = 0.7
    elif kind in ("brick", "stone"):
        # the brick texture is flat (X/Y), so project it per face: floors use X/Y, walls facing Y use X/Z, walls facing X use Y/Z
        # (without this, walls show vertical stripes instead of courses)
        def mth(op, a, b2=None):
            n_ = N.new("ShaderNodeMath"); n_.operation = op
            (L.new(a, n_.inputs[0]) if not isinstance(a, (int, float)) else n_.inputs[0].__setattr__("default_value", a))
            if b2 is not None:
                (L.new(b2, n_.inputs[1]) if not isinstance(b2, (int, float)) else n_.inputs[1].__setattr__("default_value", b2))
            return n_.outputs[0]
        sn = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Normal"], sn.inputs[0])
        ax, ay, az = (mth("ABSOLUTE", sn.outputs[i]) for i in range(3))
        wy = mth("MULTIPLY", mth("GREATER_THAN", ay, ax), mth("GREATER_THAN", ay, az))
        wx = mth("MULTIPLY", mth("GREATER_THAN", ax, ay), mth("GREATER_THAN", ax, az))
        sp = N.new("ShaderNodeSeparateXYZ"); L.new(vec, sp.inputs[0])
        px, py, pz = sp.outputs[0], sp.outputs[1], sp.outputs[2]
        u = mth("ADD", px, mth("MULTIPLY", wx, mth("SUBTRACT", py, px)))
        v = mth("ADD", py, mth("MULTIPLY", mth("ADD", wy, wx), mth("SUBTRACT", pz, py)))
        cv = N.new("ShaderNodeCombineXYZ"); L.new(u, cv.inputs[0]); L.new(v, cv.inputs[1])
        br = N.new("ShaderNodeTexBrick"); L.new(cv.outputs[0], br.inputs["Vector"])
        br.inputs["Scale"].default_value = 1.0 if kind == "brick" else 0.6
        br.inputs["Mortar Size"].default_value = 0.02 if kind == "brick" else 0.03
        _try(br.inputs["Brick Width"], "default_value", 0.5 if kind == "brick" else 0.9)
        _try(br.inputs["Row Height"], "default_value", 0.2 if kind == "brick" else 0.45)
        n = noise(6, 2, 0.5)
        a = ramp(n.outputs["Fac"], tone(c, 0.8), tone(c, 1.12)); a2 = ramp(n.outputs["Fac"], tone(c, 0.68), tone(c, 0.95))
        L.new(a, br.inputs["Color1"]); L.new(a2, br.inputs["Color2"])
        br.inputs["Mortar"].default_value = (*tone(c2 or (0.8, 0.78, 0.72), 1.0), 1)
        L.new(br.outputs["Color"], b.inputs["Base Color"]); bumpit(br.outputs["Fac"], 0.4); R = 0.85
    elif kind == "cobble":
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3.5; L.new(vec, vo.inputs["Vector"])
        _try(vo, "feature", "F1")
        vo2 = N.new("ShaderNodeTexVoronoi"); vo2.inputs["Scale"].default_value = 3.5; _try(vo2, "feature", "DISTANCE_TO_EDGE"); L.new(vec, vo2.inputs["Vector"])
        col = ramp(vo.outputs["Color"], tone(c, 0.8), tone(c, 1.1))
        edge = N.new("ShaderNodeMapRange"); edge.inputs["From Max"].default_value = 0.06; L.new(vo2.outputs["Distance"], edge.inputs["Value"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(edge.outputs["Result"], mx.inputs["Factor"])
        mx.inputs["A"].default_value = (*tone(c, 0.45), 1); L.new(col, mx.inputs["B"])
        L.new(mx.outputs["Result"], b.inputs["Base Color"]); bumpit(edge.outputs["Result"], 0.5); R = 0.8
    elif kind in ("grass", "dirt", "sand", "rock"):
        n = noise({"grass": 8, "dirt": 5, "sand": 14, "rock": 3}[kind], 4, 0.6)
        n2 = noise(40, 2, 0.5)
        k1 = {"grass": (0.75, 1.2), "dirt": (0.7, 1.15), "sand": (0.88, 1.08), "rock": (0.62, 1.2)}[kind]
        col = ramp(n.outputs["Fac"], tone(c, k1[0]), tone(c, k1[1]))
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
        L.new(col, mx.inputs["A"]); L.new(n2.outputs["Color"], mx.inputs["B"])
        L.new(mx.outputs["Result"] if kind != "grass" else col, b.inputs["Base Color"])
        bumpit(n2.outputs["Fac"] if kind != "rock" else n.outputs["Fac"], 0.25 if kind != "rock" else 0.6); R = 0.9
    elif kind == "water":
        b.inputs["Base Color"].default_value = (*c, 1); R = 0.06
        _try(b.inputs["Transmission Weight"], "default_value", 0.0)
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 3
        mp2 = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp2.inputs["Vector"]); L.new(mp2.outputs["Vector"], n.inputs["Vector"])
        d = mp2.inputs["Location"].driver_add("default_value", 2).driver; d.type = "SCRIPTED"; d.expression = "frame/90"
        d = mp2.inputs["Location"].driver_add("default_value", 0).driver; d.type = "SCRIPTED"; d.expression = "frame/240"
        bumpit(n.outputs["Fac"], 0.35)
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        col = ramp(lw.outputs["Facing"], c, tuple(min(1, x * 1.8 + 0.08) for x in c))
        L.new(col, b.inputs["Base Color"])
    elif kind in ("metal", "gold"):
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Metallic"].default_value = 1.0
        n = noise(5, 3, 0.5); rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.22; rr.inputs["To Max"].default_value = 0.45
        L.new(n.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"]); R = None
    elif kind == "glass":
        b.inputs["Base Color"].default_value = (*c, 1); _try(b.inputs["Transmission Weight"], "default_value", 1.0); R = 0.05
        _try(m, "surface_render_method", "BLENDED")
    elif kind == "glow":
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit or 4.0; R = 0.5
    elif kind in ("stripes", "checker"):
        if kind == "stripes":
            w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = 2.0; L.new(vec, w.inputs["Vector"])
            st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.5; L.new(w.outputs["Fac"], st.inputs[0]); f = st.outputs[0]
        else:
            ch = N.new("ShaderNodeTexChecker"); ch.inputs["Scale"].default_value = 2.0; L.new(vec, ch.inputs["Vector"]); f = ch.outputs["Fac"]
        col = ramp(f, c, c2 or (0.95, 0.95, 0.92)); L.new(col, b.inputs["Base Color"]); R = 0.6
    else:
        b.inputs["Base Color"].default_value = (*c, 1)
    if R is not None:
        b.inputs["Roughness"].default_value = rough if rough is not None else R
    if metal is not None:
        b.inputs["Metallic"].default_value = metal
    if emit and kind != "glow":
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha; _try(m, "surface_render_method", "BLENDED")
    return m


# ------------------------------------------------------------------ v2: Poly Haven textures (PBR) and real relief

def asset(name):
    """the manifest record of a cached Poly Haven asset (id or alias from kit/assets.py), or None if it isn't on disk"""
    global _MANI
    if _MANI is None:
        p = os.path.join(ASSETS, "manifest.json")
        _MANI = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"assets": {}}
        _MANI["by_alias"] = {a.get("alias"): k for k, a in _MANI["assets"].items() if a.get("alias")}
    aid = name if name in _MANI["assets"] else _MANI["by_alias"].get(name)
    if not aid: return None
    rec = _MANI["assets"][aid]
    if not all(os.path.exists(os.path.join(ASSETS, p)) for p in rec["files"].values()): return None
    return rec


def _tex_img(rel, data=False):
    im = bpy.data.images.load(os.path.join(ASSETS, rel), check_existing=True)
    if data:
        _try(im.colorspace_settings, "name", "Non-Color")
    return im


_LUMA = {}


def _mean_luma(im):
    """average linear luminance of a texture (so a tint keeps the texture's light and dark but takes the new colour)"""
    if im.name in _LUMA: return _LUMA[im.name]
    import numpy as np
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    c = a.reshape(-1, 4)[::13, :3]
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)      # byte images hand back sRGB values
    v = float(np.clip((c @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean(), 0.02, 1.0))
    _LUMA[im.name] = v
    return v


def _soft_img(im, soft):
    """a painterly copy of a texture: box-blurred by soft x 1.2% of its size (fine grain gone, big shapes kept)"""
    key = f"soft|{im.name}|{soft}"
    if key in _IMGS: return _IMGS[key]
    import numpy as np
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    r = max(1, int(min(w, h) * 0.012 * soft))
    rgb = np.stack([_blur(a[..., c], r) for c in range(3)], -1)
    out = bpy.data.images.new(f"soft{soft}_{im.name}", w, h, alpha=False)
    out.pixels.foreach_set(np.concatenate([rgb, np.ones((h, w, 1), np.float32)], -1).ravel())
    try: out.pack()
    except Exception: pass
    _IMGS[key] = out
    return out


def PBR(name, scale=None, tint=None, tint_k=0.6, sat=1.35, val=1.0, contrast=0.12, rough=None, normal=1.0, ao=0.8,
        disp=None, emit=0.0, tint_attr=None, hue=0.0, key=None, fallback="#b0a090", soft=0.0):
    """a material from a Poly Haven texture (kit/assets.py fetches them; name = Poly Haven id or alias like "canyon").
    scale    metres one tile covers (default: the texture's real size)
    tint     '#rrggbb' to push the texture toward, tint_k 0..1 how far (keeps the texture's light and dark)
    sat/val/contrast  painterly grade: saturation x1.35 and a little contrast by default, so it never reads photo-grey
    rough    None = the texture's own roughness map; a number = flat roughness; normal / ao = map strengths
    disp     metres of relief that relief(ob) uses for objects with this material (default 4% of the tile)
    tint_attr  a colour attribute on the mesh to tint with instead of `tint` (canyon_wall's rock bands)
    soft     0..2: blur the colour map so it reads hand-painted instead of photographic (the format's look);
             use with a high tint_k and a low normal (0.3) for stylized surfaces
    Not cached? Falls back to M(fallback or tint) so the scene still renders. Objects need UVs: the kit's shapes get
    box-projected UVs in metres automatically (and finalize() adds them to any mesh that lacks them)."""
    rec = asset(name)
    if rec is None or "diffuse" not in rec["files"]:
        print(f"PBR: '{name}' is not cached (python kit/assets.py fetch): using a procedural material")
        return M(tint or fallback, "paint", rough=rough)
    scale = float(scale or rec.get("tile_m", 2.0))
    k = key or f"PBR|{rec['id']}|{scale}|{tint}|{tint_k}|{sat}|{val}|{contrast}|{rough}|{normal}|{ao}|{disp}|{emit}|{tint_attr}|{hue}|{soft}"
    if k in _MATS: return _MATS[k]
    f = rec["files"]
    m = bpy.data.materials.new(rec["id"]); _MATS[k] = m
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    _try(b.inputs["Specular IOR Level"], "default_value", 0.35)
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1)
    L.new(uv.outputs["UV"], mp.inputs["Vector"]); vec = mp.outputs["Vector"]

    def img(rel, data):
        t = N.new("ShaderNodeTexImage"); t.image = _tex_img(rel, data); t.interpolation = "Linear"; t.extension = "REPEAT"
        L.new(vec, t.inputs["Vector"]); return t

    def mix(fac, a, bb, blend="MIX"):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = blend
        sock = {s.identifier: s for s in mx.inputs}
        (L.new(fac, sock["Factor_Float"]) if not isinstance(fac, (int, float)) else setattr(sock["Factor_Float"], "default_value", fac))
        for ident, v in (("A_Color", a), ("B_Color", bb)):
            (L.new(v, sock[ident]) if not isinstance(v, (tuple, list)) else setattr(sock[ident], "default_value", (*v[:3], 1)))
        return next(s for s in mx.outputs if s.identifier == "Result_Color")

    d = img(f["diffuse"], False)
    if soft > 0:
        d.image = _soft_img(d.image, soft)
    hs = N.new("ShaderNodeHueSaturation")
    hs.inputs["Hue"].default_value = 0.5 + hue; hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
    L.new(d.outputs["Color"], hs.inputs["Color"])
    bc = N.new("ShaderNodeBrightContrast"); bc.inputs["Contrast"].default_value = contrast
    L.new(hs.outputs["Color"], bc.inputs["Color"]); col = bc.outputs["Color"]
    if tint is not None or tint_attr:
        # tinted = tint colour * (texture luminance / its average): the texture's detail in the new colour
        bw = N.new("ShaderNodeRGBToBW"); L.new(col, bw.inputs["Color"])
        dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; L.new(bw.outputs[0], dv.inputs[0])
        dv.inputs[1].default_value = _mean_luma(d.image) * val
        if tint_attr:
            ca = N.new("ShaderNodeVertexColor"); ca.layer_name = tint_attr; tc_ = ca.outputs["Color"]
        else:
            tc_ = _hex(tint)
        mm = N.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"
        ms = {s.identifier: s for s in mm.inputs}; ms["Factor_Float"].default_value = 1.0
        (L.new(tc_, ms["A_Color"]) if not isinstance(tc_, tuple) else setattr(ms["A_Color"], "default_value", (*tc_, 1)))
        cv = N.new("ShaderNodeCombineColor"); [L.new(dv.outputs[0], cv.inputs[i]) for i in range(3)]
        L.new(cv.outputs[0], ms["B_Color"])
        tinted = next(s for s in mm.outputs if s.identifier == "Result_Color")
        col = mix(tint_k, col, tinted)
    if "ao" in f and ao > 0:
        a_ = img(f["ao"], True)
        col = mix(ao, col, a_.outputs["Color"], "MULTIPLY")
    L.new(col, b.inputs["Base Color"])
    if rough is None and "rough" in f:
        r_ = img(f["rough"], True)
        rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.35; rr.inputs["To Max"].default_value = 1.0
        L.new(r_.outputs["Color"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = 0.75 if rough is None else rough
    if "normal" in f and normal > 0:
        n_ = img(f["normal"], True)
        nm = N.new("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; nm.inputs["Strength"].default_value = normal
        L.new(n_.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    if emit:
        L.new(col, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    m["pbr"] = rec["id"]; m["pbr_scale"] = scale
    if "disp" in f:
        m["pbr_disp_img"] = f["disp"]; m["pbr_disp"] = float(disp if disp is not None else 0.04 * scale)
    return m


def _is_pbr(mat):
    return mat is not None and not isinstance(mat, str) and mat.get("pbr") is not None


def _box_uv(me, layer="UVMap", k=1.0):
    """box-projected UVs in metres (times k): floors use X/Y, walls facing Y use X/Z, walls facing X use Y/Z.
    numpy, so it stays fast on big displaced meshes."""
    import numpy as np
    nl, npoly = len(me.loops), len(me.polygons)
    if not nl: return
    uvl = me.uv_layers.get(layer) or me.uv_layers.new(name=layer)
    lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    pn = np.empty(npoly * 3, np.float32); me.polygons.foreach_get("normal", pn); pn = pn.reshape(-1, 3)
    ls = np.empty(npoly, np.int32); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(npoly, np.int32); me.polygons.foreach_get("loop_total", lt)
    if ls[0] == 0 and np.all(np.diff(ls) == lt[:-1]):          # loops stored in polygon order (always, for kit meshes)
        lp = np.repeat(np.arange(npoly), lt)
    else:
        lp = np.empty(nl, np.int64)
        for i in range(npoly): lp[ls[i]:ls[i] + lt[i]] = i
    n = pn[lp]; c = co[lv]; a = np.abs(n)
    zdom = (a[:, 2] >= a[:, 0]) & (a[:, 2] >= a[:, 1])
    ydom = ~zdom & (a[:, 1] >= a[:, 0])
    u = np.where(zdom, c[:, 0], np.where(ydom, c[:, 0] * np.where(n[:, 1] > 0, -1, 1), c[:, 1] * np.where(n[:, 0] > 0, 1, -1)))
    v = np.where(zdom, c[:, 1] * np.where(n[:, 2] >= 0, 1, -1), c[:, 2])
    uvl.data.foreach_set("uv", (np.stack([u, v], 1) * k).astype(np.float32).ravel())


def relief(ob, disp=None, res=None, near=None, near_r=6.0, max_faces=250000):
    """real 3D relief on an object whose material is a PBR() texture with a displacement map:
    the mesh is cut finer (edges down to `res` metres near `near`, coarser with distance), then a Displace modifier pushes
    it out by up to `disp` metres from the texture's height map. Use it on walls, ground and rock close to the camera only:
    max_faces caps each object (an RTX 3070 is happy with a few million in view)."""
    m = next((s for s in ob.data.materials if s is not None and s.get("pbr_disp_img")), None)
    if m is None:
        print(f"relief: {ob.name} has no PBR material with a displacement map"); return ob
    disp = m["pbr_disp"] if disp is None else disp
    scale = m["pbr_scale"]
    res = res or max(0.02, scale / 40)
    bpy.context.view_layer.update()
    inv = ob.matrix_world.inverted()
    nl = (inv @ Vector(near)) if near is not None else None
    sfac = max(ob.scale)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for _ in range(14):
        long = []
        for e in bm.edges:
            Ln = e.calc_length() * sfac
            lim = res
            if nl is not None:
                mid = (e.verts[0].co + e.verts[1].co) * 0.5
                lim = res * max(1.0, (mid - nl).length * sfac / near_r)
            if Ln > lim: long.append(e)
        if not long or len(bm.faces) + 2 * len(long) > max_faces: break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
    bm.to_mesh(ob.data); bm.free()
    _box_uv(ob.data, "UVMap")
    _box_uv(ob.data, "UVrelief", 1.0 / scale)
    tex = bpy.data.textures.new(ob.name + "_relief", "IMAGE")
    tex.image = _tex_img(m["pbr_disp_img"], True); tex.extension = "REPEAT"; _try(tex, "use_interpolation", True)
    md = ob.modifiers.new("relief", "DISPLACE")
    md.texture = tex; md.texture_coords = "UV"; md.uv_layer = "UVrelief"; md.strength = disp; md.mid_level = 0.5
    for p in ob.data.polygons: p.use_smooth = True
    return ob


# ------------------------------------------------------------------ shapes

def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _finish(ob, mat, bevel, smooth=True):
    if mat is not None:
        mm = mat if not isinstance(mat, str) else M(mat)
        ob.data.materials.append(mm)
        if _is_pbr(mm): _box_uv(ob.data)          # v2: textures need UVs (box-projected, in metres)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 3; bv.limit_method = "ANGLE"
        _try(bv, "harden_normals", True)
    if smooth:
        for p in ob.data.polygons: p.use_smooth = True
        _try(ob.data, "set_sharp_from_angle", None)
        try:
            ob.data.set_sharp_from_angle(angle=math.radians(35))
        except Exception:
            try:
                ob.modifiers.new("autosmooth", "SMOOTH_BY_ANGLE")
            except Exception:
                pass
    return ob


def box(size, at, mat="#cccccc", bevel=0.03, origin="bottom", rot=(0, 0, 0), name="box"):
    """a box of size (x, y, z) metres. origin bottom: `at` is the centre of its bottom face."""
    sx, sy, sz = size
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if origin == "bottom": v.co.z += sz / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, min(bevel, min(size) * 0.45) if bevel else 0)


def cyl(r, h, at, mat="#cccccc", axis="Z", seg=32, r2=None, bevel=0.0, origin="bottom", rot=None, name="cyl"):
    """a cylinder (or a cone/frustum with r2) along axis X, Y or Z"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if origin == "bottom":
        for v in bm.verts: v.co.z += h / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at
    if rot is not None: ob.rotation_euler = [math.radians(a) for a in rot]
    elif axis == "X": ob.rotation_euler = (0, math.radians(90), 0)
    elif axis == "Y": ob.rotation_euler = (math.radians(-90), 0, 0)
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, bevel)


def cone(r, h, at, mat="#cccccc", seg=24, name="cone"):
    return cyl(r, h, at, mat, seg=seg, r2=0.0, name=name)


_SMOKEMAT = {}


def _smoke_mat(color, soft):
    """smoke puffs: flat colour whose alpha fades toward each puff's silhouette, so overlapping puffs read as one
    soft cloud instead of a stack of balls (no volume, no extra render cost)"""
    k = (color, soft)
    if k in _SMOKEMAT: return _SMOKEMAT[k]
    m = bpy.data.materials.new("smoke"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*_hex(color)[:3], 1.0); b.inputs["Roughness"].default_value = 1.0
    _try(b.inputs["Specular IOR Level"], "default_value", 0.0)
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], inv.inputs[1])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.0 + 2.5 * soft
    L.new(inv.outputs[0], pw.inputs[0])
    L.new(pw.outputs[0], b.inputs["Alpha"])
    _try(m, "surface_render_method", "DITHERED"); _try(m, "blend_method", "HASHED")
    _SMOKEMAT[k] = m
    return m


def smoke(at, height=15.0, n=30, color="#2e2629", seed=21, drift=(0.0, -2.0), r=(0.55, 2.9), soft=0.6, sway=0.4, name="smoke"):
    """a rising smoke column from `at` (a chimney top): n puffs growing from r[0] to r[1] metres while they climb
    `height` metres and drift by `drift` (x, y); soft 0..1 fades each puff's edge so the column reads as one cloud"""
    at = Vector(at); rs = rnd(seed); mat = _smoke_mat(color, soft); out = []
    for i in range(n):
        t = i / max(1, n - 1)
        p = at + Vector((sway * math.sin(t * 6) * t + drift[0] * t + rs.uniform(-0.3, 0.3) * t,
                         drift[1] * t, height * t ** 1.15))
        out.append(ball(r[0] + (r[1] - r[0]) * t * rs.uniform(0.8, 1.15), p, mat, squash=(1.2, 1.0, 0.9), seg=24,
                        noise=0.05, seed=seed + i, name=name))
    return group(out, name)


def ball(r, at, mat="#cccccc", squash=(1, 1, 1), noise=0.0, seg=24, seed=None, name="ball"):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    rr = rnd(seed if seed is not None else shash(name) & 0xffff)
    for v in bm.verts:
        v.co.x *= squash[0]; v.co.y *= squash[1]; v.co.z *= squash[2]
        if noise: v.co *= 1 + noise * (rr.random() - 0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, 0)


def rock_shape(size, at, mat=None, seed=1, flat=0.7, name="rock"):
    """a lumpy low-poly rock about `size` metres across"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=size / 2)
    rr = rnd(seed)
    for v in bm.verts:
        v.co *= 0.75 + 0.5 * rr.random()
        v.co.z *= flat
        if v.co.z < -size * 0.12: v.co.z = -size * 0.12
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at; ob.rotation_euler = (0, 0, rr.random() * 6.28)
    return _finish(ob, mat or M("#8b8478", "rock", scale=1.5), 0, smooth=False)


def prism(profile, depth, at, mat="#cccccc", axis="Y", bevel=0.0, name="prism"):
    """extrude a 2D outline [(u, v), ...] (counter-clockwise, u = x, v = z) by depth along Y (centred)"""
    bm = bmesh.new()
    a = [bm.verts.new((u, -depth / 2, z)) for u, z in profile]
    b = [bm.verts.new((u, depth / 2, z)) for u, z in profile]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[j], a[i], b[i], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at
    if axis == "X": ob.rotation_euler = (0, 0, math.radians(90))
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, bevel, smooth=False)


def plane(size, at, mat="#cccccc", rot=(0, 0, 0), name="plane", subdiv=0):
    sx, sy = size
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1 + subdiv, y_segments=1 + subdiv, size=0.5)
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    return _finish(ob, M(mat) if isinstance(mat, str) else mat, 0)


def tube(points, r, mat="#333333", seg=8, name="tube"):
    """a round tube through 3D points (ropes, cables, pipes, chains seen from afar)"""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = max(1, seg // 4)
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points): p.co = (*q, 1)
    ob = _link(bpy.data.objects.new(name, cu))
    ob.data.materials.append(M(mat) if isinstance(mat, str) else mat)
    return ob


def text3d(text, at, size=0.5, mat="#222222", depth=0.02, align="CENTER", rot=(90, 0, 0), font=None, name="text"):
    """3D text (signs, newspapers, labels). Standing up and facing -Y by default."""
    cu = bpy.data.curves.new(name, "FONT"); cu.body = text; cu.size = size; cu.extrude = depth
    cu.align_x = align; cu.align_y = "CENTER"
    f = font or os.environ.get("STUDIO_FONT")
    if f and os.path.exists(f):
        try: cu.font = bpy.data.fonts.load(f, check_existing=True)
        except Exception: pass
    ob = _link(bpy.data.objects.new(name, cu)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    ob.data.materials.append(M(mat) if isinstance(mat, str) else mat)
    return ob


def group(objs, name="group", at=None):
    """parent objects under one empty so they move together; returns the empty"""
    e = bpy.data.objects.new(name, None); _link(e)
    if at is not None: e.location = at
    inv = Matrix.LocRotScale(e.location, e.rotation_euler, e.scale).inverted()
    for o in objs:
        if o.parent is None:      # world = parent @ inverse @ own = own: nothing moves, no slow scene update needed
            o.parent = e; o.matrix_parent_inverse = inv
        else:
            bpy.context.view_layer.update()
            mw = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted(); o.matrix_world = mw
    return e


def light(kind, at, energy=200, color=(1, 0.8, 0.6), radius=0.2, reach=25, rot=(0, 0, 0), name="light"):
    """a local light: POINT, AREA or SPOT. reach = metres it affects (keeps far sets unlit by it)"""
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    _try(ld, "shadow_soft_size", radius); _try(ld, "use_custom_distance", True); _try(ld, "cutoff_distance", reach)
    if kind == "AREA": ld.size = radius
    ob = _link(bpy.data.objects.new(name, ld)); ob.location = at; ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


# ------------------------------------------------------------------ keyframe helpers for props

def key_move(ob, t0, t1, to=None, rot=None, scale=None, kind="inout", frm=None):
    """animate an object from its current (or `frm`) state at t0 to `to` / rot (degrees) / scale at t1"""
    f0, f1 = fr(t0), fr(t1)
    a_loc, a_rot, a_sc = (Vector(frm) if frm else ob.location.copy()), ob.rotation_euler.copy(), ob.scale.copy()
    b_loc = Vector(to) if to is not None else a_loc
    b_rot = Euler([math.radians(x) for x in rot]) if rot is not None else a_rot
    b_sc = Vector(scale) if scale is not None else a_sc
    step = 1 if (f1 - f0) < 90 else 2
    for f in list(range(f0, f1, step)) + [f1]:
        s = ease((f - f0) / max(1, f1 - f0), kind)
        ob.location = a_loc.lerp(b_loc, s); ob.keyframe_insert("location", frame=f)
        ob.rotation_euler = Euler([a + (b - a) * s for a, b in zip(a_rot, b_rot)]); ob.keyframe_insert("rotation_euler", frame=f)
        ob.scale = a_sc.lerp(b_sc, s); ob.keyframe_insert("scale", frame=f)
    return ob


def pop_in(ob, t, dur=0.35, final=None):
    """scale up from nothing with a small overshoot at time t"""
    sc = Vector(final) if final else ob.scale.copy()
    ob.scale = (0.001, 0.001, 0.001); ob.keyframe_insert("scale", frame=max(1, fr(t) - 1))
    f0, f1 = fr(t), fr(t + dur)
    for f in range(f0, f1 + 1):
        ob.scale = sc * max(0.001, ease((f - f0) / max(1, f1 - f0), "back")); ob.keyframe_insert("scale", frame=f)
    return ob


def show_at(ob, t_on=None, t_off=None):
    """hard on/off: hidden before t_on and after t_off"""
    for o in [ob] + list(ob.children_recursive):
        o.hide_render = t_on is not None; o.keyframe_insert("hide_render", frame=1)     # the state before anything happens
        if t_on is not None:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=fr(t_on))
        if t_off is not None:
            o.hide_render = True; o.keyframe_insert("hide_render", frame=fr(t_off))
        _constant(o)


def wobble(ob, t0, t1, axis=2, amp=0.05, hz=2.0, what="location"):
    """a sine shake/bounce on one axis between t0 and t1 (bridges, boats, nervous objects)"""
    f0, f1 = fr(t0), fr(t1)
    base = getattr(ob, what).copy()
    for f in range(f0, f1 + 1):
        t = (f - f0) / FPS
        env = min(1.0, (f - f0) / 8, (f1 - f) / 8)
        v = base.copy(); v[axis] = base[axis] + amp * env * math.sin(2 * math.pi * hz * t)
        setattr(ob, what, v); ob.keyframe_insert(what, frame=f)
    setattr(ob, what, base)


def bounce_value(t, t0, t1, amp, hz, grow=0.0, steps=False):
    """the shared shake curve of Char.bounce and prop_bounce (so people and floors move as one)"""
    if not (t0 <= t < t1): return 0.0
    env = min(1.0, (t - t0) / 0.25, (t1 - t) / 0.25)
    g = 1 + grow * (t - t0) / max(1e-3, t1 - t0)
    w = (2 * abs(math.sin(math.pi * hz * t)) - 1) if steps else math.sin(2 * math.pi * hz * (t - t0))
    return amp * env * g * w


def prop_bounce(ob, t0, t1, amp=0.05, hz=2.6, axis=2, grow=0.0, steps=False):
    """shake a prop (a bridge deck, a boat) with the same curve as Char.bounce: give both the same numbers"""
    base = ob.location.copy()
    for f in range(max(1, fr(t0) - 1), fr(t1) + 2):
        v = base.copy(); v[axis] += bounce_value((f - 1) / FPS, t0, t1, amp, hz, grow, steps)
        ob.location = v; ob.keyframe_insert("location", frame=f)
    ob.location = base


# ------------------------------------------------------------------ props (stylized, game-like)

PAL = {"wood": "#8a5a36", "dark_wood": "#5a3820", "stone": "#9a958c", "roof_red": "#a8442f", "roof_slate": "#4c5466",
       "leaf": "#4f8f3a", "leaf2": "#6aa84f", "trunk": "#6b4a2f", "grass": "#5e9a3e", "dirt": "#8a6a48", "water": "#1f5f8f",
       "brass": "#d4a23c", "iron": "#3a3d44", "cream": "#efe4cc", "brick": "#a6533b"}


def tree(at, kind="round", h=4.0, seed=None, leaf=None):
    """round (blob crown), pine (stacked cones) or palm"""
    rr = rnd(seed if seed is not None else int(abs(at[0] * 13 + at[1] * 7)))
    x, y, z = at
    parts = [cyl(h * 0.05, h * 0.55, (x, y, z), M(PAL["trunk"], "wood", scale=0.5), r2=h * 0.035, seg=10, name="trunk")]
    lc = leaf or rr.choice([PAL["leaf"], PAL["leaf2"], "#3f7f3a"])
    if kind == "pine":
        for i in range(3):
            parts.append(cone(h * (0.32 - i * 0.07), h * 0.42, (x, y, z + h * (0.3 + i * 0.2)), M(lc, "paint", var=0.25), seg=12, name="pine"))
    elif kind == "palm":
        for i in range(7):
            a = i / 7 * 6.28
            parts.append(ball(h * 0.22, (x + math.cos(a) * h * 0.18, y + math.sin(a) * h * 0.18, z + h * 0.58), M(lc, "paint", var=0.25), squash=(1.4, 0.5, 0.25), name="frond"))
    else:
        for i in range(5):
            dx, dy, dz = rr.uniform(-.25, .25) * h, rr.uniform(-.25, .25) * h, rr.uniform(0.55, 0.85) * h
            parts.append(ball(h * rr.uniform(0.22, 0.3), (x + dx * 0.6, y + dy * 0.6, z + dz), M(lc, "paint", var=0.25), noise=0.18, seg=14, seed=rr.randint(0, 999), name="leaves"))
    return group(parts, "tree")


def bush(at, r=0.6, seed=None, color=None):
    rr = rnd(seed if seed is not None else int(abs(at[0] * 31 + at[1] * 17)))
    parts = [ball(r * rr.uniform(0.7, 1.0), (at[0] + rr.uniform(-r, r) * 0.6, at[1] + rr.uniform(-r, r) * 0.6, at[2] + r * 0.5),
                  M(color or PAL["leaf"], "paint", var=0.3), noise=0.2, seg=12, seed=rr.randint(0, 999), name="bush") for _ in range(3)]
    return group(parts, "bush")


def rock(at, size=1.0, seed=1, color="#8b8478"):
    return rock_shape(size, at, M(color, "rock", scale=1.2), seed=seed)


def lamp_post(at, h=3.2, lit=True, color="#2b2d33"):
    x, y, z = at
    parts = [cyl(0.06, h, (x, y, z), M(color, "metal"), seg=12, name="post"),
             cyl(0.14, 0.12, (x, y, z), M(color, "metal"), seg=12, name="base"),
             box((0.28, 0.28, 0.36), (x, y, z + h), M(color, "metal"), bevel=0.02, name="lamp_cage"),
             box((0.2, 0.2, 0.28), (x, y, z + h + 0.04), M("#ffd27a", "glow", emit=6.0 if lit else 0.3), bevel=0.01, name="lamp_glass"),
             cone(0.24, 0.16, (x, y, z + h + 0.36), M(color, "metal"), seg=4, name="lamp_cap")]
    if lit:
        parts.append(light("POINT", (x, y, z + h + 0.15), energy=60, color=(1, 0.75, 0.45), radius=0.15, reach=12))
    return group(parts, "lamp")


def fence(a, b, h=0.9, color=PAL["wood"], gap=1.2):
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / gap) + 1)
    parts = []
    for i in range(n):
        p = a.lerp(b, i / (n - 1))
        parts.append(box((0.08, 0.08, h), p, M(color, "wood", scale=0.4), bevel=0.015, name="fence_post"))
    d = b - a; ang = math.degrees(math.atan2(d.y, d.x))
    for zz in (h * 0.4, h * 0.8):
        m = (a + b) / 2
        parts.append(box((d.length, 0.04, 0.09), (m.x, m.y, a.z + zz), M(color, "wood", scale=0.4), rot=(0, 0, ang), bevel=0.01, name="fence_rail"))
    return group(parts, "fence")


def bench(at, rot=0, color=PAL["wood"]):
    x, y, z = at
    p = [box((1.6, 0.45, 0.06), (0, 0, 0.45), M(color, "planks", scale=0.5), name="seat"),
         box((1.6, 0.06, 0.4), (0, 0.2, 0.55), M(color, "planks", scale=0.5), name="back")]
    for sx in (-0.7, 0.7):
        p.append(box((0.06, 0.45, 0.45), (sx, 0, 0), M(PAL["iron"], "metal"), name="leg"))
    g = group(p, "bench"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def barrel(at, r=0.32, h=0.85, color=PAL["wood"]):
    p = [cyl(r, h, at, M(color, "wood", scale=0.3), seg=20, name="barrel")]
    for zz in (0.12, h - 0.16):
        p.append(cyl(r * 1.03, 0.05, (at[0], at[1], at[2] + zz), M(PAL["iron"], "metal"), seg=20, name="hoop"))
    return group(p, "barrel")


def crate(at, s=0.7, color="#a8784a", rot=0):
    return box((s, s, s), at, M(color, "planks", scale=0.35), bevel=0.03, rot=(0, 0, rot), name="crate")


def cart(at, rot=0, color="#8a5a36"):
    p = [box((1.8, 1.0, 0.12), (0, 0, 0.55), M(color, "planks", scale=0.4), name="cart_bed")]
    for sy in (-0.52, 0.52):
        p.append(box((1.8, 0.06, 0.35), (0, sy, 0.62), M(color, "planks", scale=0.4), name="cart_side"))
        w = cyl(0.42, 0.08, (0.3, sy * 1.12, 0.42), M(PAL["dark_wood"], "wood"), axis="Y", seg=20, name="wheel")
        p.append(w)
    p.append(box((1.4, 0.06, 0.06), (1.5, 0, 0.6), M(color, "wood"), name="handle"))
    g = group(p, "cart"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def flag(at, h=3.0, color="#c0392b", color2=None, wave=True):
    x, y, z = at
    pole = cyl(0.04, h, at, M("#d8d2c4", "metal"), seg=10, name="pole")
    cloth = plane((1.0, 0.65), (x + 0.5, y, z + h - 0.38), M(color, "fabric") if not color2 else M(color, "stripes", color2=color2, scale=0.3), rot=(90, 0, 0), name="flag", subdiv=6)
    if wave:
        wv = cloth.modifiers.new("wave", "WAVE"); wv.height = 0.06; wv.width = 0.5; wv.speed = 0.08; wv.use_normal = False
        wv.use_x = True; wv.use_y = False
    return group([pole, cloth], "flag")


def window(at, w=0.9, h=1.2, rot=0, frame="#efe4cc", lit=False, shutters=None):
    """a window on a wall that faces -Y (rotate with rot degrees around Z)"""
    if not lit and OPTS.get("win_lit_frac", 0) > 0:
        lit = (abs(int(at[0] * 7.31 + at[1] * 13.7 + at[2] * 3.9)) * 2654435761 % 1000) / 1000.0 < OPTS["win_lit_frac"]
    p = [box((w + 0.16, 0.08, h + 0.16), (0, 0, -0.08), M(frame), bevel=0.02, name="win_frame"),
         box((w, 0.1, h), (0, -0.01, 0), M(OPTS.get("win_col", "#ffd98a"), "glow", emit=OPTS.get("win_glow", 3.0)) if lit else M("#2c3e57", "glass", rough=0.1), bevel=0.0, name="win_glass"),
         box((0.05, 0.12, h), (0, -0.02, 0), M(frame), bevel=0.0, name="win_bar"),
         box((w, 0.12, 0.05), (0, -0.02, h / 2 - 0.025), M(frame), bevel=0.0, name="win_bar2"),
         box((w + 0.3, 0.2, 0.07), (0, -0.06, -0.12), M(frame), bevel=0.02, name="sill")]
    if shutters:
        for s in (-1, 1):
            p.append(box((w * 0.45, 0.05, h + 0.1), (s * (w / 2 + w * 0.26), -0.03, -0.05), M(shutters, "planks", scale=0.25), bevel=0.01, name="shutter"))
    g = group(p, "window"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def door(at, w=1.0, h=2.1, rot=0, color="#6e3b23", frame="#efe4cc"):
    p = [box((w + 0.2, 0.1, h + 0.1), (0, 0.0, 0), M(frame), bevel=0.02, name="door_frame"),
         box((w, 0.12, h), (0, -0.02, 0), M(color, "planks", scale=0.3), bevel=0.02, name="door"),
         ball(0.05, (w * 0.35, -0.1, h * 0.48), M(PAL["brass"], "gold"), name="knob")]
    g = group(p, "door"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


SHUTTERS = [None, "#3f6e8f", "#5b7f3a", "#8e3b30", "#2f5d50", "#c28a2c", "#6a4c7a", "#2e3f6b", "#7a3b2a"]
AWNINGS = ["#b8432f", "#2f6b4f", "#2e4f86", "#c48a2a", "#7d3c62"]


def _flower_box(at, rr):
    x, y, z = at
    p = [box((0.82, 0.22, 0.2), (x, y, z), M("#5a3d26", "planks", scale=0.3), bevel=0.02, name="flower_box")]
    for i in range(5):
        p.append(ball(0.075, (x - 0.32 + i * 0.16, y + rr.uniform(-0.04, 0.04), z + 0.24), M(rr.choice(["#d9455f", "#f0c03a", "#e8e2f0", "#c2366b"]), "paint"),
                      seg=10, name="flower"))
        p.append(ball(0.09, (x - 0.32 + i * 0.16, y + 0.03, z + 0.18), M("#4d7f36", "paint"), squash=(1.2, 1, 0.8), seg=10, name="flower_leaf"))
    return p


def _house_extras(rr, w, d, h, H, floors, wall, roof, trim):
    """round 3 (house_extras): a fuller street front. Two roof shapes (front gable with a gable window, or eaves to the
    street with dormers), tiled roof slabs over a wall-coloured gable, corner pilasters and cornices in the trim colour,
    and on some houses a shop awning and a hanging sign. The roof tiles get their own courses (kind "tiles")."""
    p = []; WM = M(wall, "paint", var=0.1); RM = M(roof, "tiles", scale=0.9, color2=roof); TM = M(trim)
    style = rr.choice(["gable", "gable", "eave"])
    if style == "gable":
        a, rise = w / 2 + 0.35, w * 0.42 + 0.1
        zr = H - 0.1 + rise * (1 - (w / 2) / a)
        p.append(prism([(-w / 2, H - 0.05), (w / 2, H - 0.05), (w / 2, zr), (0, H - 0.1 + rise), (-w / 2, zr)], d, (0, 0, 0), WM, name="gable_wall"))
        ang = math.atan2(rise, a); L_ = math.hypot(a, rise) + 0.12
        for sgn in (-1, 1):
            nx, nz = sgn * math.sin(ang), math.cos(ang)
            c = (sgn * a / 2 + nx * 0.06, 0, H - 0.1 + rise / 2 + nz * 0.06)
            p.append(box((L_, d + 0.6, 0.12), c, RM, bevel=0.02, origin="center", rot=(0, math.degrees(sgn * ang), 0), name="roof"))
        gz = H + w * 0.13
        if rr.random() < 0.7:
            p.append(cyl(0.34, 0.1, (0, -d / 2 - 0.02, gz), TM, axis="Y", seg=20, name="gable_win_frame"))
            p.append(cyl(0.26, 0.12, (0, -d / 2 - 0.03, gz), M("#2c3e57", "glass", rough=0.1), axis="Y", seg=20, name="gable_win"))
        p.append(box((w + 0.9, 0.16, 0.14), (0, -d / 2 - 0.3, H - 0.18), TM, bevel=0.02, name="eave_trim"))
    else:
        a, rise = d / 2 + 0.35, d * 0.45 + 0.1
        zr = H - 0.1 + rise * (1 - (d / 2) / a)
        g = prism([(-d / 2, H - 0.05), (d / 2, H - 0.05), (d / 2, zr), (0, H - 0.1 + rise), (-d / 2, zr)], w, (0, 0, 0), WM, axis="X", name="gable_wall")
        p.append(g)
        ang = math.atan2(rise, a); L_ = math.hypot(a, rise) + 0.12
        for sgn in (-1, 1):
            ny, nz = sgn * math.sin(ang), math.cos(ang)
            c = (0, sgn * a / 2 + ny * 0.06, H - 0.1 + rise / 2 + nz * 0.06)
            p.append(box((L_, w + 0.6, 0.12), c, RM, bevel=0.02, origin="center", rot=(0, math.degrees(sgn * ang), 90), name="roof"))
        for i in range(rr.choice([1, 2, 2])):
            x = (-w / 4 + i * w / 2) if w > 4.5 else 0.0
            if i and w <= 4.5: break
            bz = H + rise * 0.15
            p.append(box((1.0, 1.1, 1.05), (x, -a * 0.42, bz), WM, bevel=0.02, name="dormer"))
            p.append(prism([(-0.68, bz + 1.0), (0.68, bz + 1.0), (0, bz + 1.55)], 1.35, (x, -a * 0.42 - 0.05, 0), RM, name="dormer_roof"))
            p.append(window((x, -a * 0.42 - 0.56, bz + 0.22), w=0.5, h=0.6, frame=trim))
        p.append(box((w + 0.9, 0.16, 0.14), (0, -d / 2 - 0.3, H - 0.18), TM, bevel=0.02, name="eave_trim"))
    for sx in (-1, 1):
        p.append(box((0.22, 0.2, H - 0.25), (sx * (w / 2 - 0.08), -d / 2 - 0.02, 0.25), TM, bevel=0.02, name="pilaster"))
    for f in range(1, floors):
        p.append(box((w + 0.1, 0.18, 0.14), (0, -d / 2 - 0.04, f * h - 0.1), TM, bevel=0.02, name="cornice"))
    for j in range(rr.choice([1, 2, 2, 3])):     # street clutter at the foot of the front: pots, crates, barrels, a bench
        x = rr.uniform(-w / 2 + 0.5, w / 2 - 0.5); y = -d / 2 - rr.uniform(0.35, 0.6); kd = rr.choice(["pot", "pot", "crate", "barrel", "bench"])
        if kd == "pot":
            p += [cyl(0.17, 0.34, (x, y, 0), M("#b5643c", "paint"), seg=14, r2=0.21, name="pot"),
                  ball(0.24, (x, y, 0.5), M(rr.choice(["#4d7f36", "#5d8f3a", "#3f6f34"]), "paint"), squash=(1, 1, 0.85), seg=12, noise=0.15, name="pot_plant")]
        elif kd == "crate":
            p.append(box((0.5, 0.5, 0.5), (x, y, 0), M("#a8784a", "planks", scale=0.25), bevel=0.02, rot=(0, 0, rr.uniform(-20, 20)), name="crate"))
        elif kd == "barrel":
            p.append(cyl(0.28, 0.8, (x, y, 0), M(PAL["wood"], "planks", scale=0.2), seg=16, name="barrel"))
        else:
            p += [box((1.3, 0.38, 0.06), (x, y, 0.42), M(PAL["wood"], "planks", scale=0.3), bevel=0.01, name="bench_seat"),
                  box((1.3, 0.06, 0.4), (x, y + 0.17, 0.48), M(PAL["wood"], "planks", scale=0.3), bevel=0.01, name="bench_back")]
            for sx in (-0.55, 0.55): p.append(box((0.06, 0.34, 0.42), (x + sx, y, 0), M(PAL["iron"], "metal"), bevel=0.005, name="bench_leg"))
    if rr.random() < 0.5:       # a shop: striped awning over the ground floor and a hanging sign
        col = rr.choice(AWNINGS)
        p.append(box((w * 0.72, 1.1, 0.05), (0, -d / 2 - 0.5, h * 0.92), M(col, "stripes", color2="#f1e8d6"), bevel=0.01, origin="center",
                     rot=(18, 0, 0), name="awning"))
        p.append(box((w * 0.72, 0.04, 0.22), (0, -d / 2 - 1.03, h * 0.92 - 0.28), M(col, "stripes", color2="#f1e8d6"), bevel=0.0, origin="center", name="awning_flap"))
        sx = rr.choice([-1, 1]) * (w / 2 - 0.55)
        p.append(box((0.04, 0.75, 0.04), (sx, -d / 2 - 0.38, h * 0.8 + 0.5), M("#2b2d33", "metal"), bevel=0.0, name="sign_arm"))
        p.append(box((0.06, 0.55, 0.45), (sx, -d / 2 - 0.5, h * 0.8 + 0.02), M(rr.choice(["#1f3d5c", "#6e2a22", "#2f4a2a", "#c7a24a"]), "planks", scale=0.3),
                     bevel=0.015, name="shop_sign"))
        p.append(cyl(0.13, 0.08, (sx, -d / 2 - 0.5, h * 0.8 + 0.245), M(PAL["brass"], "gold"), axis="X", seg=16, name="sign_emblem"))
    return p


def house(at, w=5.0, d=4.0, h=3.2, wall="#e9d8b8", roof=PAL["roof_red"], floors=1, rot=0, lit=False, trim="#efe4cc", door_color="#6e3b23", seed=None, chimney=True):
    """a stylized house whose front faces -Y: walls, gabled roof, windows, a door, a chimney"""
    rr = rnd(seed if seed is not None else int(abs(at[0] * 3 + at[1] * 5)))
    H = h * floors
    p = [box((w, d, H), (0, 0, 0), M(wall, "paint", var=0.1), bevel=0.04, name="walls"),
         box((w + 0.12, d + 0.12, 0.25), (0, 0, 0), M("#8d8478", "stone", scale=0.6), bevel=0.02, name="plinth")]
    if OPTS["house_extras"]:
        p += _house_extras(rr, w, d, h, H, floors, wall, roof, trim)
    else:
        rp = [(-w / 2 - 0.35, H - 0.1), (w / 2 + 0.35, H - 0.1), (0, H + w * 0.42)]
        p.append(prism(rp, d + 0.5, (0, 0, 0), M(roof, "brick", scale=0.5, color2=roof), name="roof"))
    if chimney:
        cx = rr.choice([-1, 1]) * w * 0.28
        p.append(box((0.5, 0.5, w * 0.42), (cx, 0.4, H + w * 0.12), M(PAL["brick"], "brick", scale=0.6), bevel=0.02, name="chimney"))
    ncol = max(1, int(w / 1.6))
    for f in range(floors):
        for i in range(ncol):
            x = -w / 2 + w * (i + 0.5) / ncol
            if f == 0 and i == ncol // 2:
                p.append(door((x, -d / 2 - 0.02, 0.25), rot=0, color=door_color, frame=trim)); continue
            shut = rr.choice(SHUTTERS if OPTS["house_extras"] else [None, "#3f6e8f", "#5b7f3a", "#8e3b30"])
            p.append(window((x, -d / 2 - 0.03, f * h + h * 0.55), w=0.8, h=1.0, frame=trim, lit=lit and rr.random() < 0.7, shutters=shut))
            if OPTS["house_extras"] and f > 0 and rr.random() < 0.4:
                p += _flower_box((x, -d / 2 - 0.16, f * h + h * 0.55 - 0.4), rr)
    g = group(p, "house"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def house_row(start, n=5, facing=0, spacing=0.3, seed=3, lit=False, floors=(1, 3)):
    """a street front of n houses, side by side along +X from `start`, fronts facing -Y (rotate with facing deg)"""
    rr = rnd(seed)
    walls = ["#e9d8b8", "#d9b38c", "#c98f6b", "#e6c88f", "#bfa38a", "#d7c7a8", "#b9c4c9", "#e3b9a0"]
    roofs = [PAL["roof_red"], PAL["roof_slate"], "#7a4a3a", "#5d6b4f", "#8c3b2e"]
    out, x = [], 0.0
    for i in range(n):
        w = rr.uniform(4.0, 6.0); fl = rr.randint(*floors)
        hs = house((x + w / 2, 0, 0), w=w, d=rr.uniform(4, 5), h=3.0, floors=fl, wall=rr.choice(walls), roof=rr.choice(roofs), lit=lit, seed=rr.randint(0, 999))
        out.append(hs); x += w + spacing
    g = group(out, "street"); g.location = start; g.rotation_euler = (0, 0, math.radians(facing)); return g


def table(at, w=1.6, d=0.9, h=0.78, color=PAL["wood"], rot=0):
    p = [box((w, d, 0.07), (0, 0, h - 0.07), M(color, "planks", scale=0.4), bevel=0.02, name="table_top")]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box((0.07, 0.07, h - 0.07), (sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0), M(color, "wood"), bevel=0.01, name="table_leg"))
    g = group(p, "table"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def chair(at, rot=0, color=PAL["wood"]):
    p = [box((0.5, 0.5, 0.06), (0, 0, 0.45), M(color, "wood"), bevel=0.01, name="seat"),
         box((0.5, 0.06, 0.55), (0, 0.22, 0.5), M(color, "wood"), bevel=0.01, name="back")]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box((0.05, 0.05, 0.45), (sx * 0.2, sy * 0.2, 0), M(color, "wood"), name="leg"))
    g = group(p, "chair"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def shelf(at, w=1.6, h=2.0, rot=0, color=PAL["dark_wood"], seed=4):
    rr = rnd(seed)
    p = [box((w, 0.4, h), (0, 0.2, 0), M(color, "wood"), bevel=0.02, name="shelf_back")]
    for k in range(4):
        z = 0.15 + k * (h - 0.2) / 4
        p.append(box((w, 0.42, 0.04), (0, 0.0, z), M(color, "wood"), name="shelf_board"))
        x = -w / 2 + 0.08
        while x < w / 2 - 0.1:
            bw = rr.uniform(0.04, 0.09); bh = rr.uniform(0.22, 0.34)
            p.append(box((bw, 0.25, bh), (x + bw / 2, -0.05, z + 0.04), M(rr.choice(["#8e3b30", "#2f5d7c", "#3f6e4f", "#c9a24b", "#5b4a7a"])), bevel=0.005, name="book"))
            x += bw + 0.005
    g = group(p, "shelf"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def candle(at, h=0.25, lit=True):
    p = [cyl(0.035, h, at, M("#f3ead2"), seg=12, name="candle"),
         ball(0.025, (at[0], at[1], at[2] + h + 0.03), M("#ffb347", "glow", emit=12.0), squash=(0.7, 0.7, 1.4), name="flame")]
    if lit:
        p.append(light("POINT", (at[0], at[1], at[2] + h + 0.12), energy=8, color=(1, 0.65, 0.35), radius=0.05, reach=6))
    return group(p, "candle")


def lantern(at, color="#2b2d33"):
    p = [box((0.22, 0.22, 0.3), at, M(color, "metal"), bevel=0.01, name="lantern"),
         box((0.16, 0.16, 0.22), (at[0], at[1], at[2] + 0.04), M("#ffcf6e", "glow", emit=8.0), name="lantern_glow"),
         light("POINT", (at[0], at[1], at[2] + 0.15), energy=25, color=(1, 0.7, 0.4), radius=0.1, reach=8)]
    return group(p, "lantern")


def sign(text, at, w=2.0, h=0.7, rot=0, board="#6b4423", ink="#f4ecd8", posts=True, size=None):
    """a wooden sign with words, facing -Y"""
    p = [box((w, 0.08, h), (0, 0, 0), M(board, "planks", scale=0.4), bevel=0.02, name="sign_board"),
         text3d(text, (0, -0.06, h / 2), size=size or h * 0.42, mat=M(ink), depth=0.01, name="sign_text")]
    if posts:
        for sx in (-w * 0.4, w * 0.4):
            p.append(box((0.08, 0.08, 1.2), (sx, 0.05, -1.2), M(board, "wood"), name="sign_post"))
    g = group(p, "sign"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot)); return g


def clouds(center, n=12, radius=70, height=(14, 26), seed=2, color="#ffffff"):
    """puffy 3D clouds in a ring around a set"""
    rr = rnd(seed); out = []
    for i in range(n):
        a = rr.uniform(0, 6.28); d = rr.uniform(radius * 0.6, radius)
        c = Vector(center) + Vector((math.cos(a) * d, math.sin(a) * d, rr.uniform(*height)))
        s = rr.uniform(2.5, 5.0)
        parts = [ball(s * rr.uniform(0.6, 1.0), c + Vector((rr.uniform(-1.5, 1.5) * s, rr.uniform(-0.4, 0.4) * s, rr.uniform(-0.2, 0.3) * s)),
                      M(color, "paint", var=0.04, rough=1.0, emit=0.6), squash=(1.3, 1.0, 0.7), seg=14, noise=0.1, seed=rr.randint(0, 999), name="cloud") for _ in range(4)]
        out.append(group(parts, "cloud"))
    return out


def skyline(center, n=28, dist=(65, 110), seed=11, color="#c9aaa2", spire=0.22, gap=None):
    """round 3: a ring of distant town silhouettes (house blocks with gables, a few towers and church spires) around a
    set, in one pale dusty colour so they read as far away; they cast no shadows. gap = (deg_from, deg_to) to leave open."""
    rr = rnd(seed); out = []
    m = M(color, "paint", var=0.02, rough=1.0, emit=0.25, key=f"skyline|{color}")
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / n
        if gap and gap[0] <= math.degrees(a) % 360 <= gap[1]: continue
        d = rr.uniform(*dist)
        pos = Vector(center) + Vector((math.cos(a) * d, math.sin(a) * d, 0))
        rot = a + math.pi / 2
        w, hh = rr.uniform(7, 15), rr.uniform(5, 12)
        parts = [box((w, w * 0.55, hh), (0, 0, 0), m, bevel=0, name="skyline_block"),
                 prism([(-w / 2, hh), (w / 2, hh), (0, hh + w * rr.uniform(0.25, 0.45))], w * 0.55, (0, 0, 0), m, name="skyline_roof")]
        if rr.random() < spire:
            tw, th = rr.uniform(2.2, 3.2), hh * rr.uniform(1.8, 2.6)
            ox = rr.uniform(-w / 3, w / 3)
            parts.append(box((tw, tw, th), (ox, 0, 0), m, bevel=0, name="skyline_tower"))
            parts.append(cone(tw * 0.78, th * 0.55, (ox, 0, th), m, seg=4, name="skyline_spire"))
        for o in parts: o.visible_shadow = False
        g = group(parts, "skyline"); g.location = pos; g.rotation_euler = (0, 0, rot); out.append(g)
    return out


INK_SKIP = ("pebble", "smoke", "shaft", "cloud", "blob", "flash", "puff", "glass", "water", "sky", "mountain", "contact", "glow",
            "bulb", "flame", "spark", "haze", "fog", "beam", "ray", "text", "caption", "leaf", "grass", "tuft", "flower", "confetti",
            "paper_bit", "dust", "sun_disc", "backdrop")
INK_SKIP_MATS = ("glow", "glass", "water", "contact_shadow", "smoke", "shaft", "ink_line")


def ink_outlines(width=0.009, k=0.002, max_w=0.03, color="#1a1411", skip=(), min_size=0.012, max_size=80.0):
    """round 3: thin dark line art on building and prop edges (the inverted-hull trick). Each mesh gets a Solidify
    modifier that grows it outward by width + k * its size (metres, capped at max_w) with flipped normals and a
    back-face-culled dark material, so only a rim around the silhouette shows: about 2-3 px at normal distances, fading
    with distance like a drawn line. Call it once at the end of the scene. Characters are flat cut-outs with their own
    drawn lines, so planes are skipped, as are glass, glow, smoke, clouds, mountains, skylines and the ground."""
    import numpy as np
    ink = bpy.data.materials.get("ink_line")
    if ink is None:
        ink = bpy.data.materials.new("ink_line"); ink.use_nodes = True
        N = ink.node_tree.nodes; L = ink.node_tree.links
        for nd in list(N): N.remove(nd)
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*_hex(color), 1); em.inputs["Strength"].default_value = 1.0
        out = N.new("ShaderNodeOutputMaterial"); L.new(em.outputs[0], out.inputs["Surface"])
        ink.use_backface_culling = True
        _try(ink, "use_backface_culling_shadow", True)
        _try(ink, "use_backface_culling_lightprobe_volume", True)
    bpy.context.view_layer.update()
    skip_all = INK_SKIP + tuple(skip)
    done, n, added = set(), 0, []
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH" or not ob.data.materials: continue
        nm = ob.name.lower()
        if any(s_ in nm for s_ in skip_all): continue
        if any(md.type == "SOLIDIFY" for md in ob.modifiers): continue
        me = ob.data; npol = len(me.polygons)
        if npol < 4 or npol > 60000: continue
        if any(mt is None or (mt != ink and (any(mt.name.lower().startswith(s_) for s_ in INK_SKIP_MATS) or mt.get("noink"))) for mt in me.materials): continue
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        sc = np.abs(np.array(ob.matrix_world.to_scale()))
        ext = (co.max(0) - co.min(0)) * sc
        if ext.min() < min_size or ext.max() > max_size: continue
        ev_ = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev_); ev_ = ev_.reshape(-1, 2)
        el = float(np.median(np.linalg.norm(co[ev_[:, 0]] - co[ev_[:, 1]], axis=1))) * float(sc.mean()) if len(ev_) else 1.0
        wdw = min(max_w, width + k * float(ext.max()), max(0.12 * el, 0.004), 0.3 * float(ext.min()))       # thin parts (poles, rods) get thin lines, never a black blob
        wd = wdw / max(1e-4, float(sc.mean()))
        if me.name not in done:
            me.materials.append(ink); done.add(me.name)
        idx = [i for i, mt in enumerate(me.materials) if mt == ink][0]
        sd = ob.modifiers.new("ink", "SOLIDIFY")
        sd.thickness = wd; sd.offset = 1.0; sd.use_flip_normals = True; sd.use_rim = False; sd.use_even_offset = False
        sd.material_offset = idx
        added.append((ob, sd, ext, wdw)); n += 1
    bpy.context.view_layer.update()       # a hull that blew up on bad geometry (a vertex shot far out) is taken off again
    bad = 0
    for ob, sd, ext, wdw in added:
        if any(dm > e + 6 * wdw + 0.02 for dm, e in zip(ob.dimensions, ext)):
            ob.modifiers.remove(sd); bad += 1
    print(f"ink_outlines: {n - bad} meshes outlined ({bad} skipped for bad geometry)")
    return n - bad


def mountains(center, n=9, dist=(110, 170), h=(22, 48), color="#a3bde0", seed=5, haze=0.55, snow=True):
    """a ring of distant stylized mountains for the horizon: wide jagged peaks, pale and hazy so they sit far away"""
    rr = rnd(seed); out = []
    m = M(color, "rock", scale=12, var=0.10, emit=haze)
    ms = M("#f4f7fb", "snow", emit=haze * 0.8)
    for i in range(n):
        a = rr.uniform(0, 6.28); d = rr.uniform(*dist)
        p = Vector(center) + Vector((math.cos(a) * d, math.sin(a) * d, -1))
        hh = rr.uniform(*h)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=11, radius1=hh * rr.uniform(1.5, 2.1), radius2=hh * 0.06, depth=hh)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > hh * 0.5], cuts=2)
        for v in bm.verts:
            v.co.z += hh / 2
            k = 1 - v.co.z / hh
            if 0.02 < v.co.z < hh * 0.98:
                v.co.x *= 1 + rr.uniform(-0.18, 0.18) * k; v.co.y *= 1 + rr.uniform(-0.18, 0.18) * k; v.co.z *= 1 + rr.uniform(-0.08, 0.06)
        me = bpy.data.meshes.new("mountain"); bm.to_mesh(me); bm.free()
        ob = _link(bpy.data.objects.new("mountain", me)); ob.location = p; ob.rotation_euler = (0, 0, rr.uniform(0, 6.28))
        me.materials.append(m)
        if snow:
            me.materials.append(ms)
            for poly in me.polygons:
                if poly.center.z > hh * 0.72: poly.material_index = 1
        out.append(ob)
    return out


def scatter(center, size=(30, 30), n=300, kinds=("tuft", "tuft", "flower"), seed=7, avoid=(), colors=None, grass="#4fae3c"):
    """small ground detail: grass tufts, flowers and pebbles spread over an area (cheap: they share meshes).
    avoid = list of (x0, y0, x1, y1) rectangles in world metres to keep clear (paths, roads, water)."""
    rr = rnd(seed); c = Vector(center)
    colors = colors or ["#f5d742", "#ffffff", "#e94f6b", "#9a6bff", "#ff9a3c"]
    meshes = {}

    def tuft_mesh():
        bm = bmesh.new()
        for k in range(5):
            ang = k / 5 * 6.28 + rr.uniform(0, 0.5); lean = rr.uniform(0.04, 0.09); hgt = rr.uniform(0.16, 0.28)
            base = Vector((math.cos(ang) * 0.03, math.sin(ang) * 0.03, 0))
            tip = Vector((math.cos(ang) * lean, math.sin(ang) * lean, hgt))
            side = Vector((-math.sin(ang), math.cos(ang), 0)) * 0.018
            bm.faces.new([bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)])
        me = bpy.data.meshes.new("tuft"); bm.to_mesh(me); bm.free(); me.materials.append(M(grass, "paint", var=0.08)); return me

    def flower_mesh(col):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.008, radius2=0.008, depth=0.2)
        for v in bm.verts: v.co.z += 0.1
        r = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=0.045)
        for v in r["verts"]: v.co.z = v.co.z * 0.5 + 0.21
        me = bpy.data.meshes.new("flower"); bm.to_mesh(me); bm.free()
        me.materials.append(M("#3f8f30")); me.materials.append(M(col, "paint", emit=0.15))
        for poly in me.polygons:
            if poly.center.z > 0.19: poly.material_index = 1
        return me

    def pebble_mesh():
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.07)
        for v in bm.verts: v.co.z *= 0.5; v.co *= 0.8 + 0.4 * rr.random()
        me = bpy.data.meshes.new("pebble"); bm.to_mesh(me); bm.free(); me.materials.append(M("#9a958c", "rock")); return me

    placed = 0; tries = 0
    while placed < n and tries < n * 6:
        tries += 1
        p = c + Vector((rr.uniform(-0.5, 0.5) * size[0], rr.uniform(-0.5, 0.5) * size[1], 0))
        if any(x0 <= p.x <= x1 and y0 <= p.y <= y1 for (x0, y0, x1, y1) in avoid): continue
        kind = rr.choice(kinds)
        key = kind if kind != "flower" else "flower" + str(rr.randrange(len(colors)))
        if key not in meshes:
            meshes[key] = tuft_mesh() if kind == "tuft" else pebble_mesh() if kind == "pebble" else flower_mesh(colors[int(key[6:])])
        ob = _link(bpy.data.objects.new(kind, meshes[key])); ob.location = p
        ob.rotation_euler = (0, 0, rr.uniform(0, 6.28)); sc_ = rr.uniform(0.8, 1.4); ob.scale = (sc_, sc_, sc_)
        placed += 1
    return placed


def litter(center, size=(30, 20), n=600, seed=31, avoid=(), weights=(("leaf", 45), ("straw", 18), ("pebble", 22), ("paper", 5), ("tuft", 10))):
    """round 3: lived-in ground for streets and squares: fallen leaves, straw, pebbles, paper scraps and grass tufts dropped
    onto whatever ground is below (a ray cast finds the cobbles, so it works on any set height). Only ground hits count:
    nothing lands on crates, tables or people. Cheap: every kind shares one mesh."""
    from mathutils.bvhtree import BVHTree
    rr = rnd(seed); c = Vector(center)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    # only big objects whose bottom is at ground level can be the ground (or block it, like a house): one BVH each
    x0_, x1_, y0_, y1_ = c.x - size[0] / 2, c.x + size[0] / 2, c.y - size[1] / 2, c.y + size[1] / 2
    trees = []
    for o in sc.objects:
        if o.type != "MESH" or o.hide_render: continue
        bb = [o.matrix_world @ Vector(b_) for b_ in o.bound_box]
        mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        if mn.z > c.z + 0.25 or mx.x - mn.x < 3.0 or mx.y - mn.y < 3.0: continue
        if mx.x < x0_ or mn.x > x1_ or mx.y < y0_ or mn.y > y1_: continue
        try: trees.append((BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()))
        except Exception: pass

    def cast(p):
        best = None
        for t_, mw, mi in trees:
            o_ = mi @ (p + Vector((0, 0, 4.0))); d_ = (mi.to_3x3() @ Vector((0, 0, -1))).normalized()
            loc_, nor_, _ix, _d = t_.ray_cast(o_, d_, 40.0)
            if loc_ is None: continue
            wl = mw @ loc_
            if best is None or wl.z > best[0].z: best = (wl, (mw.to_3x3() @ nor_).normalized())
        return best
    LEAF = ["#c9762e", "#e0a03a", "#9c5a2b", "#b8892f", "#d4893a", "#8a6a2c"]
    meshes = {}

    def flat(name, pts, col):
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M(col, "paint", var=0.05, key=f"litter|{col}")); return me

    def get(kind):
        if kind == "leaf":
            col = rr.choice(LEAF); key = "leaf" + col
            if key not in meshes:
                L, Wd = 0.14, 0.075
                meshes[key] = flat("leaf", [(0, -L / 2, 0.006), (Wd / 2, -L * 0.05, 0.012), (0, L / 2, 0.006), (-Wd / 2, -L * 0.05, 0.012)], col)
            return meshes[key], "leaf"
        if kind == "straw":
            if "straw" not in meshes: meshes["straw"] = flat("leaf_straw", [(-0.008, -0.09, 0.006), (0.008, -0.09, 0.006), (0.008, 0.09, 0.006), (-0.008, 0.09, 0.006)], "#dcb850")
            return meshes["straw"], "leaf_straw"
        if kind == "paper":
            if "paper" not in meshes: meshes["paper"] = flat("paper_bit", [(-0.06, -0.045, 0.006), (0.06, -0.04, 0.008), (0.055, 0.045, 0.006), (-0.06, 0.04, 0.007)], "#efe6d2")
            return meshes["paper"], "paper_bit"
        if kind == "pebble":
            if "pebble" not in meshes:
                bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.055)
                for v in bm.verts: v.co.z = v.co.z * 0.45 + 0.012
                me = bpy.data.meshes.new("pebble"); bm.to_mesh(me); bm.free(); me.materials.append(M("#8d8577", "paint", var=0.06, key="litter|pebble")); meshes["pebble"] = me
            return meshes["pebble"], "pebble"
        if "tuft" not in meshes:
            bm = bmesh.new()
            for k in range(6):
                ang = k / 6 * 6.28; lean = 0.07; hgt = 0.2 + 0.05 * (k % 2)
                base = Vector((math.cos(ang) * 0.03, math.sin(ang) * 0.03, 0)); tip = Vector((math.cos(ang) * lean, math.sin(ang) * lean, hgt))
                side = Vector((-math.sin(ang), math.cos(ang), 0)) * 0.02
                bm.faces.new([bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)])
            me = bpy.data.meshes.new("tuft"); bm.to_mesh(me); bm.free(); me.materials.append(M("#6aa33c", "paint", var=0.08, key="litter|tuft")); meshes["tuft"] = me
        return meshes["tuft"], "tuft"

    names = [k for k, w in weights for _ in range(w)]
    placed = 0; tries = 0
    while placed < n and tries < n * 4:
        tries += 1
        p = c + Vector((rr.uniform(-0.5, 0.5) * size[0], rr.uniform(-0.5, 0.5) * size[1], 0))
        if any(x0 <= p.x <= x1 and y0 <= p.y <= y1 for (x0, y0, x1, y1) in avoid): continue
        h_ = cast(p)
        if h_ is None: continue
        loc, nor = h_
        if loc.z > c.z + 0.25 or loc.z < c.z - 0.6 or abs(nor.z) < 0.9: continue
        me, nm = get(rr.choice(names))
        ob = _link(bpy.data.objects.new(nm, me)); ob.location = loc
        s_ = rr.uniform(0.8, 1.35); ob.scale = (s_, s_, s_)
        ob.rotation_euler = (rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12), rr.uniform(0, 6.28))
        ob.visible_shadow = False
        placed += 1
    return placed


def terrain(center, size=(80, 80), color=PAL["grass"], kind="grass", hills=0.6, seed=1, scale=3.0):
    """a ground plane with soft bumps (the floor of an outdoor set)"""
    sx, sy = size
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=60, size=0.5)
    rr = rnd(seed); ph = [rr.uniform(0, 6.28) for _ in range(4)]
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy
        r = math.hypot(v.co.x, v.co.y) / (max(sx, sy) * 0.5)
        h = hills * (math.sin(v.co.x * 0.13 + ph[0]) * math.cos(v.co.y * 0.11 + ph[1]) + 0.5 * math.sin(v.co.x * 0.31 + ph[2]) * math.sin(v.co.y * 0.27 + ph[3]))
        v.co.z = h * min(1.0, max(0.0, (r - 0.15) / 0.35))
    me = bpy.data.meshes.new("terrain"); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new("terrain", me)); ob.location = center
    return _finish(ob, M(color, kind, scale=scale), 0)


def water(center, size=(40, 20), color=PAL["water"], z=0.0):
    sx, sy = size
    ob = plane((sx, sy), (center[0], center[1], center[2] + z), M(color, "water"), name="water", subdiv=0)
    return ob


def road(a, b, w=4.0, color="#8a8378", kind="cobble"):
    a, b = Vector(a), Vector(b); d = b - a
    ob = box((d.length, w, 0.06), ((a + b) / 2), M(color, kind, scale=1.0), bevel=0.02, rot=(0, 0, math.degrees(math.atan2(d.y, d.x))), name="road")
    return ob


def rails(a, b, gauge=1.435, sleeper="#6b4a2f", rail="#5a5d66", pbr=False, near=None, ballast="#b49a86", pebble_colors=None, n_pebbles=5000,
          pebble_r=(0.028, 0.068)):
    """a railway from a to b: sleepers, two rails, a ballast bed.
    v2 pbr=True: a raised ballast berm with real stone relief, cracked-timber sleepers sunk into it, steel rails with a
    polished head and rusty sides, tie plates, and thousands of real 3D pebbles near `near` (the camera end).
    pebble_r = (min, max) stone radius in metres; the reference gravel bed is about (0.018, 0.04) with 30,000 stones."""
    if pbr:
        return _rails_pbr(Vector(a), Vector(b), gauge, sleeper, rail, near, ballast, pebble_colors, n_pebbles, pebble_r)
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; ang = math.degrees(math.atan2(d.y, d.x))
    u = d.normalized(); nrm = Vector((-u.y, u.x, 0))
    p = []
    n = int(L / 0.65)
    for i in range(n):
        c = a + u * (i + 0.5) * L / n
        p.append(box((0.24, gauge + 0.9, 0.14), c, M(sleeper, "wood", scale=0.4), bevel=0.02, rot=(0, 0, ang), name="sleeper"))
    for s in (-1, 1):
        c = (a + b) / 2 + nrm * s * gauge / 2
        p.append(box((L, 0.08, 0.12), c + Vector((0, 0, 0.14)), M(rail, "metal"), bevel=0.01, rot=(0, 0, ang), name="rail"))
    p.append(box((L, gauge + 1.6, 0.1), (a + b) / 2 - Vector((0, 0, 0.02)), M("#8c8378", "cobble", scale=0.35), bevel=0.05, rot=(0, 0, ang), name="ballast"))
    return group(p, "rails")


# ------------------------------------------------------------------ v2 sets: real relief, real textures

PEBBLES = ["#b5603f", "#d98d6c", "#cfc7bf", "#efe9e0", "#c9a27a", "#7b736e", "#8f3f2c", "#e0b08e"]
CANYON = ["#b8322c", "#c8463a", "#a32a36", "#c84a50", "#9c2830", "#c33c3a", "#d8605a", "#8f2228"]
RAIL_PROFILE = [(-0.07, 0.0), (0.07, 0.0), (0.07, 0.012), (0.015, 0.03), (0.015, 0.11), (0.036, 0.118), (0.036, 0.152),
                (-0.036, 0.152), (-0.036, 0.118), (-0.015, 0.11), (-0.015, 0.03), (-0.07, 0.012)]


def _sweep(profile, a, b, step=0.5, name="sweep"):
    """a surface swept from a to b; profile = [(s, z), ...] across the line, s growing to the left of a -> b (faces up/out)"""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; u = d.normalized(); nrm = Vector((-u.y, u.x, 0))
    n = max(1, int(L / step))
    bm = bmesh.new(); rows = []
    for i in range(n + 1):
        c = a + u * (L * i / n)
        rows.append([bm.verts.new(c + nrm * s + Vector((0, 0, z))) for s, z in profile])
    for i in range(n):
        for j in range(len(profile) - 1):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return _link(bpy.data.objects.new(name, me))


_PEBMAT = None


def _pebble_mat():
    global _PEBMAT
    if _PEBMAT is not None: return _PEBMAT
    m = bpy.data.materials.new("pebbles3d"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.55; _try(b.inputs["Specular IOR Level"], "default_value", 0.4)
    ca = N.new("ShaderNodeVertexColor"); ca.layer_name = "Col"
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 60; n.inputs["Detail"].default_value = 4
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    ms = {s.identifier: s for s in mx.inputs}; ms["Factor_Float"].default_value = 0.25
    L.new(ca.outputs["Color"], ms["A_Color"]); L.new(n.outputs["Color"], ms["B_Color"])
    L.new(next(s for s in mx.outputs if s.identifier == "Result_Color"), b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25
    L.new(n.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    _PEBMAT = m
    return m


_ICO = {}


def _ico(sub):
    """unit icosphere (vertices, triangles) as numpy arrays, built once per subdivision level"""
    import numpy as np
    if sub not in _ICO:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        bm.verts.index_update()
        v = np.array([x.co[:] for x in bm.verts], np.float32)
        f = np.array([[x.index for x in fc.verts] for fc in bm.faces], np.int32)
        bm.free(); _ICO[sub] = (v, f)
    return _ICO[sub]


def _pebble_mesh(pts, colors=None, seed=1, rmin=0.028, rmax=0.068, name="pebbles", near=None, near_r=4.0):
    """real 3D pebbles: pts = [(ground point, extra z), ...]; one merged mesh with a colour per stone (cheap to render).
    Stones within near_r metres of `near` (the camera) get a rounder mesh, so the closest ones don't look faceted;
    stones beyond 3 x near_r get a 20-triangle one (too small on screen to tell).
    Built as numpy instances of one unit sphere (9,000 stones in about a second)."""
    import numpy as np
    rr = rnd(seed)
    cols = [_hex(c) for c in (colors or PEBBLES)]
    nv = Vector(near) if near is not None else None
    groups = {0: [], 1: [], 2: []}
    for p, z in pts:
        r = rr.uniform(rmin, rmax) * (1.45 if rr.random() < 0.12 else 1.0)
        sx, sy, sz = r * rr.uniform(0.95, 1.3), r * rr.uniform(0.75, 1.0), r * rr.uniform(0.5, 0.72)
        R = Matrix.Rotation(rr.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rr.uniform(-0.35, 0.35), 3, "X") @ Matrix.Diagonal((sx, sy, sz))
        dist = (p - nv).length if nv is not None else near_r * 2
        sub = 2 if dist < near_r else (0 if dist > near_r * 3 else 1)
        c = rr.choice(cols); k = rr.uniform(0.82, 1.12)
        groups[sub].append(([list(row) for row in R], (p.x, p.y, p.z + z + sz * 0.3),
                            (min(1.0, c[0] * k), min(1.0, c[1] * k), min(1.0, c[2] * k), 1.0)))
    V, F, C, off = [], [], [], 0
    for sub, items in groups.items():
        if not items: continue
        uv, uf = _ico(sub); n, m = len(items), len(uv)
        Ms = np.array([i[0] for i in items], np.float32)
        Ts = np.array([i[1] for i in items], np.float32)
        V.append((np.einsum("nij,vj->nvi", Ms, uv) + Ts[:, None, :]).reshape(-1, 3))
        F.append((uf[None] + (off + np.arange(n, dtype=np.int32) * m)[:, None, None]).reshape(-1, 3))
        C.append(np.repeat(np.array([i[2] for i in items], np.float32), m, axis=0))
        off += n * m
    me = bpy.data.meshes.new(name)
    if V:
        V, F, C = np.concatenate(V), np.concatenate(F), np.concatenate(C)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32))
        me.update(calc_edges=True)
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", C.ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.materials.append(_pebble_mat())
    return _link(bpy.data.objects.new(name, me))


def pebbles(center, size=(4, 4), n=1500, colors=None, seed=4, rot=0.0, z=0.0, r=(0.028, 0.068)):
    """real 3D pebbles scattered over a rectangle (size in metres, turned rot degrees) at height z above `center`"""
    rr = rnd(seed); c = Vector(center); a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    pts = []
    for _ in range(n):
        x, y = rr.uniform(-0.5, 0.5) * size[0], rr.uniform(-0.5, 0.5) * size[1]
        pts.append((c + Vector((x * ca - y * sa, x * sa + y * ca, 0)), z))
    return _pebble_mesh(pts, colors, seed, r[0], r[1])


def _rails_pbr(a, b, gauge, sleeper, rail, near, ballast, pebble_colors, n_pebbles, pebble_r=(0.028, 0.068)):
    d = b - a; L = d.length; u = d.normalized(); nrm = Vector((-u.y, u.x, 0)); ang = math.degrees(math.atan2(d.y, d.x))
    hb, tw = 0.30, gauge / 2 + 0.95
    bw = tw + 0.75
    parts = []
    berm = _sweep([(-bw - 0.7, -0.06), (-bw, 0.0), (-tw, hb), (tw, hb), (bw, 0.0), (bw + 0.7, -0.06)], a, b, step=1.0, name="ballast")
    gk = max(0.45, min(1.0, pebble_r[1] / 0.068))     # finer gravel: a finer, flatter bed under the stones
    _finish(berm, PBR("pebbles", tint=ballast, tint_k=0.8, sat=1.2 - 0.3 * (1 - gk), disp=0.07 * gk, scale=1.4 * gk,
                      soft=0.8 * gk, normal=0.5, contrast=0.0, ao=0.3), 0)
    if near is not None:
        relief(berm, res=0.045, near=near, near_r=4.0, max_faces=240000)
    parts.append(berm)
    rr = rnd(int(abs(a.x * 7 + a.y * 3)) + 5)
    n = int(L / 0.62)
    sl_len, sl_w, sl_h = gauge + 1.15, 0.25, 0.13
    z_sl = hb - 0.06
    bm = bmesh.new(); centres = []
    for i in range(n):
        c = a + u * ((i + 0.5) * L / n + rr.uniform(-0.03, 0.03)) + nrm * rr.uniform(-0.04, 0.04)
        centres.append(c)
        mt = (Matrix.Translation(c + Vector((0, 0, z_sl + sl_h / 2 + rr.uniform(-0.012, 0.012))))
              @ Matrix.Rotation(math.radians(ang + 90 + rr.uniform(-1.8, 1.8)), 4, "Z")
              @ Matrix.Rotation(math.radians(rr.uniform(-1.2, 1.2)), 4, "X") @ Matrix.Diagonal((sl_len, sl_w, sl_h, 1)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=mt)
    me = bpy.data.meshes.new("sleepers"); bm.to_mesh(me); bm.free()
    so = _link(bpy.data.objects.new("sleepers", me))
    _finish(so, PBR("rough_wood", tint=sleeper, tint_k=0.8, sat=1.1, scale=1.3, soft=0.5, normal=0.45, contrast=0.0), 0.02)
    parts.append(so)
    z_r = z_sl + sl_h
    steel = M("#eef1f5", "metal", rough=0.14)
    rust = PBR("rust", tint=rail if rail != "#5a5d66" else "#5a4038", tint_k=0.8, sat=0.9, scale=0.9, soft=0.6, normal=0.4)
    for s in (-1, 1):
        c = (a + b) / 2 + nrm * s * gauge / 2 + Vector((0, 0, z_r))
        ro = prism(RAIL_PROFILE, L, c, rust, name="rail"); ro.rotation_euler = (0, 0, math.radians(ang - 90))
        ro.data.materials.append(steel)
        for p in ro.data.polygons:
            if p.normal.z > 0.7 and p.center.z > 0.14: p.material_index = 1
        parts.append(ro)
    bm = bmesh.new()       # tie plates and spike heads where rails cross sleepers
    for c in centres:
        for s in (-1, 1):
            q = c + nrm * s * gauge / 2
            rz = Matrix.Rotation(math.radians(ang + 90), 4, "Z")
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(q + Vector((0, 0, z_r + 0.008))) @ rz @ Matrix.Diagonal((0.36, 0.2, 0.016, 1)))
            for o in (-0.11, 0.11):
                bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(q + nrm * o + Vector((0, 0, z_r + 0.025))) @ rz @ Matrix.Diagonal((0.035, 0.035, 0.03, 1)))
    me = bpy.data.meshes.new("tie_plates"); bm.to_mesh(me); bm.free()
    tp = _link(bpy.data.objects.new("tie_plates", me)); _finish(tp, M("#3a3230", "metal", rough=0.6), 0.004)
    parts.append(tp)
    if near is not None and n_pebbles:
        nv = Vector(near); tn = max(0.0, min(L, (nv - a).dot(u)))
        fwd = 1 if (b - nv).length > (a - nv).length else -1        # the track runs away from the camera this way
        pts = []
        for i in range(n_pebbles):
            t = tn + fwd * (-3 + 40 * rr.random() ** 1.8)
            if not (0 <= t <= L): continue
            sv = rr.uniform(-bw - 0.4, bw + 0.4); asv = abs(sv)
            zz = hb if asv <= tw else max(-0.03, hb * (bw - asv) / (bw - tw))
            pts.append((a + u * t + nrm * sv, zz - 0.012))
        parts.append(_pebble_mesh(pts, pebble_colors, seed=rr.randint(0, 999), rmin=pebble_r[0], rmax=pebble_r[1],
                                  name="track_pebbles", near=nv, near_r=4.5))
    return group(parts, "rails")


BANDS = ["#f39a3a", "#ec7428", "#e2512a", "#f08a34", "#d63e2a", "#ee6a26", "#c9322a", "#f4a548"]
BANDS_TOP = "#9a2228"
_PAINTMAT = {}


def _painted_rock_mat(streaks=0.12, bump=0.3, var=0.18, val=0.62, sat=0.9):
    """the sculpted, hand-painted rock look of the reference canyon: the mesh's colour bands (attribute "Col"),
    big soft colour variation, faint vertical water streaks and a gentle bump; no photo texture."""
    k = (streaks, bump, var, val, sat)
    if k in _PAINTMAT: return _PAINTMAT[k]
    m = bpy.data.materials.new("painted_rock"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8; _try(b.inputs["Specular IOR Level"], "default_value", 0.25)
    tc = N.new("ShaderNodeTexCoord")
    ca = N.new("ShaderNodeVertexColor"); ca.layer_name = "Col"
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.09; n1.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], n1.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - var; mr.inputs["To Max"].default_value = 1 + var
    L.new(n1.outputs["Fac"], mr.inputs["Value"])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; _try(wv, "bands_direction", "X")
    wv.inputs["Scale"].default_value = 0.35; wv.inputs["Distortion"].default_value = 9.0; wv.inputs["Detail"].default_value = 2.0
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    ws = N.new("ShaderNodeMapRange"); ws.inputs["From Min"].default_value = 0.75; ws.inputs["To Min"].default_value = 1.0
    ws.inputs["To Max"].default_value = 1.0 + streaks; L.new(wv.outputs["Fac"], ws.inputs["Value"])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(mr.outputs["Result"], m1.inputs[0]); L.new(ws.outputs["Result"], m1.inputs[1])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    ms = {sk.identifier: sk for sk in mx.inputs}; ms["Factor_Float"].default_value = 1.0
    L.new(ca.outputs["Color"], ms["A_Color"])
    cc = N.new("ShaderNodeCombineColor"); [L.new(m1.outputs[0], cc.inputs[i]) for i in range(3)]
    L.new(cc.outputs[0], ms["B_Color"])
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
    L.new(next(sk for sk in mx.outputs if sk.identifier == "Result_Color"), hs.inputs["Color"])
    L.new(hs.outputs["Color"], b.inputs["Base Color"])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 0.8; n2.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.3
    L.new(n2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    _PAINTMAT[k] = m
    return m


def _vn2_table(rr, n=128):
    return [[rr.random() for _ in range(n)] for _ in range(n)]


def _vn2(t, x, y):
    n = len(t); i, j = math.floor(x), math.floor(y); fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = t[i % n][j % n], t[(i + 1) % n][j % n]; c, d = t[i % n][(j + 1) % n], t[(i + 1) % n][(j + 1) % n]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def canyon_wall(a, b, h=26.0, seed=1, side=1, palette=None, res=0.16, near=None, near_r=12.0, top_depth=10.0, tile=3.5,
                tint_k=0.88, bulge=1.0, style="painted", overhang=2.6, folds=1.0, top_color=None, name="canyon_wall"):
    """a towering canyon wall standing on the line a -> b (stand at a, look at b: side=1 faces left, side=-1 right).
    style="painted" (default, the format's look): smooth sculpted vertical folds, broad colour bands (palette, from
    orange to deep red; default BANDS), soft ledges where the bands meet, the top band leaning out as a dark overhang
    (overhang metres, top_color), strong dark in the creases; a hand-painted material, no photo texture.
    style="strata": hard and soft rock layers with undercuts and the Poly Haven cliff texture (more realistic).
    res = vertex spacing at `near` in metres (spacing grows with distance); bulge scales the big bays and buttresses."""
    if style == "painted":
        return _canyon_painted(Vector(a), Vector(b), h, seed, side, palette, res, near, near_r, top_depth, bulge, overhang,
                               folds, top_color, name)
    """a towering layered canyon wall (red sandstone strata, like the railroad reference) standing on the line a -> b.
    side=1: the rock face looks to the left of a -> b (stand at a, look at b), side=-1: to the right.
    Real geometry: hard layers bulge with an undercut below, soft layers sit back, erosion runnels cut down, the foot
    flares into scree, the top is a mesa. The strata are coloured in bands (palette, '#rrggbb' list) and the Poly Haven
    cliff texture adds the fine detail. res = vertex spacing at `near` (metres); spacing grows with distance.
    bulge scales the big bays and buttresses (up to +-3 m at 1.0); the foot's scree reaches about 1.8 m out from the line."""
    a, b = Vector(a), Vector(b); d = b - a; Lw = d.length; u = d.normalized()
    nrm = Vector((-u.y, u.x, 0)) * side
    rr = rnd(seed)
    pal = [_hex(c) for c in (palette or CANYON)]
    tabs = [[rr.random() for _ in range(1024)] for _ in range(7)]

    def vn(x, k):
        i = math.floor(x); f = x - i; t = tabs[k]; f = f * f * (3 - 2 * f)
        return t[i & 1023] * (1 - f) + t[(i + 1) & 1023] * f

    layers = []; z = -1.0; last = -1
    while z < h + 6:
        th = rr.uniform(0.5, 2.4) * (0.6 if rr.random() < 0.3 else 1.0)
        hard = rr.random() < 0.55
        ci = rr.randrange(len(pal))
        while ci == last: ci = rr.randrange(len(pal))
        last = ci
        layers.append((z, z + th, rr.uniform(0.0, 0.45) if hard else rr.uniform(0.45, 1.1), hard, rr.uniform(0, 300), ci))
        z += th

    def layer(zz):
        for ly in layers:
            if zz < ly[1]: return ly
        return layers[-1]

    def surf(x, zz):
        """offset toward the open side, and a cavity value (1 = open rock, lower = in a groove / under a ledge)"""
        z0, z1, ins, hard, ph, ci = layer(zz)
        t = (zz - z0) / (z1 - z0)
        ins = ins * (0.55 + 0.9 * vn(x * 0.07 + ph, 0))
        if hard:
            under = 0.24 * math.exp(-t * 9)
            prof = -ins + 0.3 * math.sin(math.pi * t) ** 0.5 - under
        else:
            under = 0.0
            prof = -ins - 0.12 * math.sin(math.pi * t)
        g = max(0.0, math.cos(x * 0.8 + 2.2 * vn(zz * 0.12, 1) + ph)) ** 14 * (0.4 + 0.8 * vn(x * 0.05, 6))
        big = bulge * (4.4 * (vn(x * 0.035, 2) - 0.5) + 1.8 * (vn(x * 0.11, 3) - 0.5))
        talus = 0.55 * max(0.0, 1.8 - zz) ** 2
        jit = 0.06 * (vn(x * 1.9 + zz * 3.3, 4) - 0.5)
        cav = max(0.45, 1.0 - 1.1 * g - 2.2 * under - (0.18 if not hard else 0.0))
        return prof - 0.6 * g + big + talus + jit, cav, ci, t

    xn = max(0.0, min(Lw, (Vector(near) - a).dot(u))) if near is not None else Lw * 0.5
    xs = [0.0]
    while xs[-1] < Lw - 1e-6:
        xs.append(min(Lw, xs[-1] + min(2.5, res * max(1.0, abs(xs[-1] - xn) / near_r))))
    nz = int((h + 0.8) / (res * 1.1)) + 1
    bm = bmesh.new(); grid = []; cols = []
    for x in xs:
        top = h + 5.0 * (vn(x * 0.045, 5) - 0.5)
        colv = []; col = []
        for j in range(nz + 1):
            zz = -0.8 + (top + 0.8) * j / nz
            off, cav, ci, t = surf(x, zz)
            p = a + u * x + nrm * off + Vector((0, 0, zz))
            colv.append(bm.verts.new(p))
            c = pal[ci]
            if t > 0.88:                                             # blend into the next band at the boundary
                c2 = pal[layer(zz + 0.3)[5]]; w = (t - 0.88) / 0.12 * 0.5; c = tuple(c[i] * (1 - w) + c2[i] * w for i in range(3))
            k = cav * (0.92 + 0.16 * min(1.0, zz / max(1.0, h)))
            col.append((c[0] * k, c[1] * k, c[2] * k, 1.0))
        for k_ in range(1, 4):                                       # the mesa top, going back from the rim
            q = colv[-1].co - nrm * (top_depth * k_ / 3) + Vector((0, 0, 0.6 * (vn(x * 0.2 + k_, 6) - 0.3)))
            colv.append(bm.verts.new(q)); col.append(tuple(v * 0.95 for v in pal[layers[-1][5]]) + (1.0,))
        grid.append(colv); cols.append(col)
    rows = len(grid[0])
    for i in range(len(xs) - 1):
        for j in range(rows - 1):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bm.normal_update(); bm.faces.ensure_lookup_table()
    f0 = bm.faces[len(bm.faces) // 2]
    if f0.normal.dot(nrm) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    import numpy as np
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.array([c for col in cols for c in col], np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = _link(bpy.data.objects.new(name, me))
    _finish(ob, PBR("canyon", tint_attr="Col", tint_k=tint_k, scale=tile, sat=1.1, contrast=0.04, ao=0.5), 0, smooth=False)
    return ob


def _canyon_painted(a, b, h, seed, side, palette, res, near, near_r, top_depth, bulge, overhang, folds, top_color, name):
    import numpy as np
    d = b - a; Lw = d.length; u = d.normalized(); nrm = Vector((-u.y, u.x, 0)) * side
    rr = rnd(seed)
    pal = [_hex(c) for c in (palette or BANDS)]
    topc = _hex(top_color or BANDS_TOP)
    tabs = [[rr.random() for _ in range(1024)] for _ in range(8)]
    t2 = _vn2_table(rr)

    def vn(x, k):
        i = math.floor(x); f = x - i; t = tabs[k]; f = f * f * (3 - 2 * f)
        return t[i & 1023] * (1 - f) + t[(i + 1) & 1023] * f

    # colour bands from the foot up; the top 22 % is the dark overhang band
    bands = []; z = -1.0; last = -1
    while z < h * 0.78:
        th = rr.uniform(1.4, 4.2); ci = rr.randrange(len(pal))
        while ci == last: ci = rr.randrange(len(pal))
        last = ci; bands.append((z, z + th, pal[ci], rr.uniform(-0.22, 0.22))); z += th
    bands.append((z, h + 20, topc, 0.25))
    ph = [rr.uniform(0, 100) for _ in range(6)]

    def band_at(zz):
        for i, bd in enumerate(bands):
            if zz < bd[1]: return i
        return len(bands) - 1

    def surf(x, zz, top):
        t = max(0.0, zz) / top
        w = 1.8 * vn(zz * 0.16 + x * 0.015 + ph[0], 1)
        f1 = math.sin(x * 1.15 + w * 2.2 + ph[1]); f2 = math.sin(x * 2.6 + w * 3.4 + ph[2])
        fold = folds * (0.34 * f1 + 0.16 * f2) * (0.55 + 0.9 * vn(x * 0.06 + zz * 0.04 + ph[3], 4))
        bumps = 0.45 * (_vn2(t2, x * 0.45, zz * 0.45) - 0.5) + 0.18 * (_vn2(t2, x * 1.3 + 50, zz * 1.3) - 0.5)
        big = bulge * (2.4 * (vn(x * 0.03, 2) - 0.5) + 1.0 * (vn(x * 0.09, 3) - 0.5))
        step = 0.0
        for z0, z1, c, st in bands[1:]:
            q = (zz - z0) / 0.45
            step += st * (0.0 if q <= 0 else 1.0 if q >= 1 else q * q * (3 - 2 * q))
        ov = overhang * max(0.0, (t - 0.6) / 0.4) ** 1.6
        foot = 0.6 * max(0.0, 1.0 - zz / 1.4) ** 2
        off = big + fold + bumps + step + ov + foot
        cav = 0.80 + 0.20 * max(-1.0, min(1.0, (fold + bumps) / 0.42))         # creases dark, crests light
        cav *= 0.80 + 0.20 * min(1.0, max(0.0, zz + 0.8) / 2.5)                # contact darkening at the foot
        i = band_at(zz); c = bands[i][2]
        if i + 1 < len(bands) and bands[i][1] - zz < 0.35:                      # soft blend into the next band
            wgt = (0.35 - (bands[i][1] - zz)) / 0.7; c2 = bands[i + 1][2]; c = tuple(c[j] * (1 - wgt) + c2[j] * wgt for j in range(3))
        if i + 1 < len(bands) and zz - bands[i][0] < 0.5 and i > 0:            # just under a ledge: a little shade
            cav *= 0.86 + 0.14 * (zz - bands[i][0]) / 0.5
        return off, cav, c

    xn = max(0.0, min(Lw, (Vector(near) - a).dot(u))) if near is not None else Lw * 0.5
    xs = [0.0]
    while xs[-1] < Lw - 1e-6:
        xs.append(min(Lw, xs[-1] + min(2.5, res * max(1.0, abs(xs[-1] - xn) / near_r))))
    nz = int((h + 0.8) / (res * 1.1)) + 1
    bm = bmesh.new(); grid = []; cols = []
    for x in xs:
        top = h + 4.0 * (vn(x * 0.045, 5) - 0.5)
        colv = []; col = []
        for j in range(nz + 1):
            zz = -0.8 + (top + 0.8) * j / nz
            off, cav, c = surf(x, zz, top)
            colv.append(bm.verts.new(a + u * x + nrm * off + Vector((0, 0, zz))))
            col.append((c[0] * cav, c[1] * cav, c[2] * cav, 1.0))
        for k_ in range(1, 4):
            q = colv[-1].co - nrm * (top_depth * k_ / 3) + Vector((0, 0, 0.5 * (vn(x * 0.2 + k_, 6) - 0.3)))
            colv.append(bm.verts.new(q)); col.append(tuple(v * 0.9 for v in topc) + (1.0,))
        grid.append(colv); cols.append(col)
    rows = len(grid[0])
    for i in range(len(xs) - 1):
        for j in range(rows - 1):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bm.normal_update(); bm.faces.ensure_lookup_table()
    if bm.faces[len(bm.faces) // 2].normal.dot(nrm) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.array([c for col in cols for c in col], np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = _link(bpy.data.objects.new(name, me))
    me.materials.append(_painted_rock_mat())
    return ob


def cactus(at, h=1.1, seed=None, color="#3f7f8c", fruit="#e0608a", rot=None):
    """a stylized prickly-pear cactus: flat round pads growing out of each other, pink fruit on the top edges"""
    rr = rnd(seed if seed is not None else int(abs(at[0] * 17 + at[1] * 29)))
    mat = M(color, "paint", var=0.22, bump=0.3); fm = M(fruit, "paint", var=0.1)
    parts = []

    def pad(c, tilt, s, depth):
        p = ball(0.25 * s * h, c, mat, squash=(1.0, 0.3, 1.3), seg=18, name="pad")
        p.rotation_euler = (0, math.radians(tilt), 0); parts.append(p)
        if depth < 2:
            for _ in range(rr.randint(1, 2) if depth else rr.randint(2, 3)):
                tt = tilt + rr.uniform(-55, 55)
                dirv = Vector((math.sin(math.radians(tt)), 0, math.cos(math.radians(tt))))
                pad(c + dirv * 0.36 * s * h + Vector((0, rr.uniform(-0.05, 0.05), 0)), tt, s * rr.uniform(0.72, 0.9), depth + 1)
        elif rr.random() < 0.8:
            for _ in range(rr.randint(1, 3)):
                tt = tilt + rr.uniform(-40, 40)
                dirv = Vector((math.sin(math.radians(tt)), 0, math.cos(math.radians(tt))))
                parts.append(ball(0.045 * h, c + dirv * 0.3 * s * h, fm, squash=(0.8, 0.8, 1.1), seg=10, name="fruit"))
    pad(Vector((0, 0, 0.28 * h)), rr.uniform(-10, 10), 1.0, 0)
    g = group(parts, "cactus"); g.location = at
    g.rotation_euler = (0, 0, math.radians(rot if rot is not None else rr.uniform(0, 360)))
    return g


def telegraph_line(a, b, spacing=14.0, h=6.2, seed=3):
    """wooden telegraph poles with cross bars, glass insulators and sagging wires from a to b"""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; u = d.normalized(); nrm = Vector((-u.y, u.x, 0))
    ang = math.degrees(math.atan2(u.y, u.x))
    wood = PBR("rough_wood", tint="#6b4a30", tint_k=0.5, scale=1.2)
    glass = M("#5fae8f", "glass", rough=0.1)
    n = max(1, int(L / spacing)); tips = []; parts = []
    for i in range(n + 1):
        p = a + u * (L * i / n)
        parts.append(cyl(0.11, h, p, wood, seg=12, r2=0.085, name="tele_pole"))
        parts.append(box((0.1, 1.7, 0.11), p + Vector((0, 0, h - 0.45)), wood, rot=(0, 0, ang), bevel=0.01, name="tele_bar"))
        row = []
        for o in (-0.7, -0.25, 0.25, 0.7):
            q = p + nrm * o + Vector((0, 0, h - 0.34))
            parts.append(cyl(0.035, 0.09, q, glass, seg=10, name="insulator")); row.append(q + Vector((0, 0, 0.09)))
        tips.append(row)
    for r0, r1 in zip(tips, tips[1:]):
        for p0, p1 in zip(r0, r1):
            parts.append(tube([p0.lerp(p1, s / 8) - Vector((0, 0, 0.5 * 4 * (s / 8) * (1 - s / 8))) for s in range(9)], 0.01, M("#202020"), name="wire"))
    return group(parts, "telegraph")


def tunnel_portal(at, rot=0.0, w=4.4, h=3.4, depth=4.0, lamp=True, stone="#c9a27a"):
    """a stone tunnel mouth (front faces -Y before rot): piers, an arch of wedge stones with a keystone, a dark bore,
    and (lamp=True) a train headlight glowing inside it, which blooms"""
    st = PBR("castle_stone", tint=stone, tint_k=0.5, scale=2.2)
    R = w / 2; parts = []
    for sx in (-1, 1):
        parts.append(box((0.9, 1.0, h), (sx * (R + 0.45), 0, 0), st, bevel=0.04, name="pier"))
    nb = 13
    for i in range(nb):
        a0 = math.pi * (i + 0.5) / nb
        c = Vector((math.cos(a0) * (R + 0.45), 0, h + math.sin(a0) * (R + 0.45)))
        big = 1.25 if i == nb // 2 else 1.0
        bx = box((math.pi * (R + 0.45) / nb * 0.94, 1.06, 0.9 * big), c, st, bevel=0.035, origin="center",
                 rot=(0, -math.degrees(a0) + 90, 0), name="voussoir")
        parts.append(bx)
    parts.append(box((w + 2.6, 1.2, 0.35), (0, 0, h + R + 1.0), st, bevel=0.04, name="cornice"))
    prof = [(-R, 0), (R, 0), (R, h)] + [(math.cos(math.pi * k / 16) * R, h + math.sin(math.pi * k / 16) * R) for k in range(1, 16)] + [(-R, h)]
    bore = prism(prof, depth, (0, depth / 2 + 0.2, 0), M("#060504", rough=1.0), name="tunnel_bore")
    parts.append(bore)
    if lamp:
        parts.append(cyl(0.22, 0.05, (0, 0.12, 1.6), M("#ffd27a", "glow", emit=40.0), axis="Y", seg=24, origin="center", name="headlight"))
        parts.append(light("SPOT", (0, 0.0, 1.6), energy=600, color=(1, 0.82, 0.5), radius=0.2, reach=60, rot=(90, 0, 180), name="headlight_beam"))
    g = group(parts, "tunnel"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def curtain(at, w=1.6, h=3.0, color="#a01c28", folds=7, rot=0.0, trim="#d9ac3c", depth=0.07):
    """a velvet curtain hanging from `at` (its top centre), front facing -Y before rot, with deep folds and a gold trim"""
    bm = bmesh.new(); nx, nzr = max(24, folds * 10), 16; grid = []
    for i in range(nx + 1):
        x = -w / 2 + w * i / nx; col = []
        for j in range(nzr + 1):
            z = -h * j / nzr
            amp = depth * (0.7 + 0.5 * j / nzr)
            col.append(bm.verts.new((x, amp * math.sin(2 * math.pi * folds * (i / nx)), z)))
        grid.append(col)
    for i in range(nx):
        for j in range(nzr):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    me = bpy.data.meshes.new("curtain"); bm.to_mesh(me); bm.free()
    cu = _link(bpy.data.objects.new("curtain", me))
    _finish(cu, PBR("velvet", tint=color, tint_k=0.85, sat=1.2, scale=0.5, normal=0.6), 0)
    gold = M(trim, "gold")
    parts = [cu, box((w + 0.1, 0.16, 0.22), (0, 0, -0.08), PBR("velvet", tint=color, tint_k=0.85, scale=0.5), bevel=0.03, name="valance"),
             box((w + 0.12, 0.17, 0.04), (0, -0.005, -0.2), gold, bevel=0.01, name="trim")]
    g = group(parts, "curtain"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def carpet(at, size=(3.0, 2.0), color="#2a3f8f", border="#b8322a", trim="#d9ac3c", rot=0.0, pattern=None):
    """a patterned carpet: velvet field, a red border, gold lines and a gold diamond in the middle (the throne-room look).
    pattern = a texture alias for the field (e.g. "brocade": a woven quatrefoil rug in `color`, no diamond)"""
    sx, sy = size
    vel = lambda c: PBR("velvet", tint=c, tint_k=0.95, sat=1.1, scale=0.6, normal=0.5)
    field = PBR(pattern, tint=color, tint_k=0.7, sat=1.1, scale=0.55, soft=0.15, normal=0.4) if pattern else vel(color)
    parts = [box((sx, sy, 0.012), (0, 0, 0), field, bevel=0.004, name="carpet")]
    bw = min(sx, sy) * 0.1
    for (w_, d_, x, y) in ((sx, bw, 0, sy / 2 - bw / 2), (sx, bw, 0, -sy / 2 + bw / 2), (bw, sy, sx / 2 - bw / 2, 0), (bw, sy, -sx / 2 + bw / 2, 0)):
        parts.append(box((w_, d_, 0.004), (x, y, 0.012), vel(border), bevel=0, name="carpet_border"))
    g_ = M(trim, "paint", var=0.08, rough=0.4)
    for (w_, d_, x, y) in ((sx - 2.4 * bw, 0.035, 0, sy / 2 - 1.2 * bw), (sx - 2.4 * bw, 0.035, 0, -sy / 2 + 1.2 * bw),
                           (0.035, sy - 2.4 * bw, sx / 2 - 1.2 * bw, 0), (0.035, sy - 2.4 * bw, -sx / 2 + 1.2 * bw, 0)):
        parts.append(box((w_, d_, 0.003), (x, y, 0.016), g_, bevel=0, name="carpet_line"))
    if not pattern:
        s = min(sx, sy) * 0.12
        dm = prism([(0, -s), (s * 1.4, 0), (0, s), (-s * 1.4, 0)], 0.004, (0, 0, 0.016), g_, name="carpet_diamond")
        dm.rotation_euler = (math.radians(90), 0, 0); parts.append(dm)
    g = group(parts, "carpet"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def panelling(a, b, h=1.1, color="#5a3a22", panel=0.9, z=0.0):
    """wooden wainscot along a wall from a to b (the panels face left of a -> b): skirting, rails, stiles, raised panels"""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; u = d.normalized(); nrm = Vector((-u.y, u.x, 0))
    ang = math.degrees(math.atan2(u.y, u.x))
    wood = PBR("wood_floor", tint=color, tint_k=0.6, sat=1.15, scale=1.2)
    dark = PBR("wood_floor", tint=color, tint_k=0.75, val=0.75, sat=1.1, scale=1.2)
    parts = []
    mid = (a + b) / 2
    parts.append(box((L, 0.03, h), mid + nrm * 0.015 + Vector((0, 0, z)), dark, rot=(0, 0, ang), bevel=0, name="wainscot_back"))
    for zz, hh, dd in ((0.0, 0.16, 0.05), (h - 0.08, 0.08, 0.06), (h - 0.02, 0.05, 0.08)):
        parts.append(box((L, dd, hh), mid + nrm * dd / 2 + Vector((0, 0, z + zz)), wood, rot=(0, 0, ang), bevel=0.01, name="wainscot_rail"))
    n = max(1, int(L / panel))
    for i in range(n + 1):
        p = a + u * (L * i / n)
        parts.append(box((0.07, 0.045, h - 0.2), p + nrm * 0.0225 + Vector((0, 0, z + 0.14)), wood, rot=(0, 0, ang), bevel=0.008, name="stile"))
        if i < n:
            q = a + u * (L * (i + 0.5) / n)
            parts.append(box((L / n - 0.2, 0.03, h - 0.42), q + nrm * 0.03 + Vector((0, 0, z + 0.24)), wood, rot=(0, 0, ang), bevel=0.02, name="panel"))
    return group(parts, "panelling")


_PROPSRC = {}


def _saturate_mat(m, sat=1.25, val=1.0):
    """push an imported model's base colour toward the kit's painterly saturation (once per material)"""
    if m is None or m.get("v2_sat") or not m.use_nodes: return
    N = m.node_tree.nodes; L = m.node_tree.links
    b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or not b.inputs["Base Color"].is_linked: return
    src = b.inputs["Base Color"].links[0].from_socket
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val
    L.new(src, hs.inputs["Color"]); L.new(hs.outputs["Color"], b.inputs["Base Color"])
    m["v2_sat"] = 1


def _import_once(key, path, sat=1.3, val=1.0):
    """import a glTF / GLB file once into the hidden "_prop_sources" collection; returns its objects"""
    src = _PROPSRC.get(key)
    if src is not None: return src
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    src = [o for o in bpy.data.objects if o not in before]
    hold = bpy.data.collections.get("_prop_sources") or bpy.data.collections.new("_prop_sources")
    if hold.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(hold)
    hold.hide_render = True; hold.hide_viewport = True
    for o in src:
        for c in list(o.users_collection): c.objects.unlink(o)
        hold.objects.link(o)
        if o.type == "MESH":
            for sl in o.data.materials: _saturate_mat(sl, sat, val)
    _PROPSRC[key] = src
    return src


def _place_copy(src, name, at, scale, rot):
    root = bpy.data.objects.new(name, None); _link(root)
    root.location = at; root.rotation_euler = (0, 0, math.radians(rot))
    root.scale = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    mp = {}
    for o in src:
        c = o.copy(); _link(c); mp[o] = c
    for o, c in mp.items():
        if o.parent in mp:
            c.parent = mp[o.parent]; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        else:
            c.parent = root; c.matrix_parent_inverse = Matrix.Identity(4)
    return root


def _src_bounds(src):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in src if o.type == "MESH" for c in o.bound_box]
    if not pts: return Vector((0, 0, 0)), Vector((1, 1, 1))
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def prop_model(name, at, scale=1.0, rot=0.0, sat=1.3, val=1.0):
    """a small Poly Haven glTF model (kit/assets.py: crate barrels bucket stool boulder lantern_model candlestick, or any
    id fetched with `assets.py add`). Imported once; every further call is a light copy sharing the same mesh."""
    rec = asset(name)
    if rec is None or "gltf" not in rec["files"]:
        print(f"prop_model: '{name}' is not cached (python kit/assets.py fetch)"); return None
    src = _import_once(rec["id"], os.path.join(ASSETS, rec["files"]["gltf"]), sat, val)
    return _place_copy(src, rec.get("alias") or name, at, scale, rot)


KENNEY = os.path.join(os.path.dirname(ASSETS), "kenney")
_KPACKS = None


def kit_model(name, at, rot=0.0, height=None, length=None, scale=None, sat=1.15, val=1.0, pack=None):
    """a stylized CC0 game-art model from a Kenney kit (kit/assets.py kenney: train-kit, nature-kit, furniture-kit,
    castle-kit): chunky, bevelled, flat-coloured, the look of the format's props. name = the model's file name without
    .glb ("train-locomotive-a", "cactus_tall", "bookcaseOpen"), optionally "pack/name".
    Size: height= or length= in metres (the model is scaled to it, standing on `at`), else scale= (Kenney units).
    rot = degrees around Z. Imported once per model; later calls are light copies."""
    global _KPACKS
    if _KPACKS is None:
        p = os.path.join(KENNEY, "packs.json")
        _KPACKS = json.load(open(p, encoding="utf-8"))["packs"] if os.path.exists(p) else {}
    if "/" in name: pack, name = name.split("/", 1)
    rel = None
    for slug, rec in _KPACKS.items():
        if (pack is None or slug == pack) and name in rec.get("glb", {}):
            rel = rec["glb"][name]; break
    if rel is None:
        print(f"kit_model: '{name}' is not cached (python kit/assets.py kenney)"); return None
    src = _import_once("kenney|" + rel, os.path.join(KENNEY, rel), sat, val)
    lo, hi = _src_bounds(src)
    k = scale or 1.0
    if height: k = height / max(1e-6, hi.z - lo.z)
    elif length: k = length / max(1e-6, max(hi.x - lo.x, hi.y - lo.y))
    root = _place_copy(src, name, at, k, rot)
    for c in root.children_recursive:
        c.location.z -= lo.z if c.parent == root else 0.0
    return root


def chain(a, b, sag=0.3, link=0.12, mat=None):
    """an iron chain hanging between two points (built from torus-like links)"""
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / link))
    out = []
    mat = mat or M(PAL["iron"], "metal")
    for i in range(n):
        s = (i + 0.5) / n
        p = a.lerp(b, s) - Vector((0, 0, sag * 4 * s * (1 - s)))
        bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=10, radius=link * 0.45)
        me = bpy.data.meshes.new("link"); bm.to_mesh(me); bm.free()
        ob = _link(bpy.data.objects.new("link", me)); ob.location = p
        sk = ob.modifiers.new("skin", "SKIN")
        for v in me.skin_vertices[0].data: v.radius = (link * 0.09, link * 0.09)
        d = b - a
        ob.rotation_euler = (math.radians(90) if i % 2 else 0, 0, math.atan2(d.y, d.x))
        ob.data.materials.append(mat)
        out.append(ob)
    return group(out, "chain")


def arrow(at, length=1.5, color="#ffffff", rot=(0, 0, 0), name="arrow"):
    """a fat white arrow (forces, flows) pointing along +X before rotation"""
    L = length; w = L * 0.18
    prof = [(0, -w / 2), (L * 0.62, -w / 2), (L * 0.62, -w), (L, 0), (L * 0.62, w), (L * 0.62, w / 2), (0, w / 2)]
    ob = prism([(x, z) for x, z in prof], w * 0.5, at, M(color, emit=0.6), name=name)
    ob.rotation_euler = [math.radians(a) for a in rot]
    return ob


def crowd_spots(center, n, spread=(4, 3), seed=1, min_gap=0.7):
    """n ground spots around center for crowd characters, never closer than min_gap"""
    rr = rnd(seed); pts = []
    tries = 0
    while len(pts) < n and tries < n * 200:
        tries += 1
        p = Vector(center) + Vector((rr.uniform(-1, 1) * spread[0], rr.uniform(-1, 1) * spread[1], 0))
        if all((p - q).length >= min_gap for q in pts): pts.append(p)
    return pts


def splash(at, t, size=1.0, n=14, seed=None, color="#e8f4ff"):
    """water splash at time t: droplets fly up and fall back, plus a ring that spreads and fades"""
    rr = rnd(seed if seed is not None else int(t * 100))
    at = Vector(at)
    m = M(color, "paint", var=0.05, rough=0.15, emit=0.4)
    for i in range(n):
        a = rr.uniform(0, 6.28); sp = rr.uniform(0.4, 1.0) * size
        d = ball(rr.uniform(0.05, 0.11) * size, at, m, seg=10, name="drop")
        vx, vy, vz = math.cos(a) * sp * 1.2, math.sin(a) * sp * 1.2, rr.uniform(2.2, 3.6) * size
        f0 = fr(t)
        d.scale = (0.001,) * 3; d.keyframe_insert("scale", frame=max(1, f0 - 1))
        for f in range(f0, f0 + 26):
            tt = (f - f0) / FPS
            z = vz * tt - 4.9 * tt * tt
            d.location = at + Vector((vx * tt, vy * tt, max(-0.3, z)))
            d.scale = (1, 1, 1) if z > -0.05 else (0.001,) * 3
            d.keyframe_insert("location", frame=f); d.keyframe_insert("scale", frame=f)
    ring = cyl(0.3 * size, 0.04, at + Vector((0, 0, 0.02)), M("#ffffff", "paint", emit=0.6, alpha=0.8), seg=32, name="ring")
    ring.scale = (0.001,) * 3; ring.keyframe_insert("scale", frame=max(1, fr(t) - 1))
    key_move(ring, t, t + 0.9, scale=(4, 4, 1), frm=None, kind="out")
    ring.scale = (0.001,) * 3; ring.keyframe_insert("scale", frame=fr(t + 0.95))
    return ring


# ------------------------------------------------------------------ fast keyframes

# ------------------------------------------------------------------ v2 interiors (the format's room look)
# Masonry with single stones, plaster walls with mouldings, columns, arches, arched and rose windows with light shafts,
# gathered drapes with pelmets and tassels, bookcases, fireplaces with live fire, chandeliers, sconces, portraits, tiled
# floors, beamed ceilings, banners and a hero strongbox. Small parts are merged into one mesh per builder (each part
# keeps its own colour in a "col" attribute), so a room with thousands of stones and books stays a few dozen objects.
INTERIOR = {"stone": "#a39889", "stone_dark": "#7d7468", "mortar": "#4e463f", "plaster": "#d9c8a8", "trim": "#efe2c6",
            "wood": "#6a4328", "wood_dark": "#46291a", "velvet": "#8e1f26", "gold": "#d4a63a", "iron": "#2f3236",
            "floor_a": "#9a8c76", "floor_b": "#6f6352", "glass": "#fff0d0"}
BOOKS = ["#7a2a22", "#2f4a3a", "#28385a", "#6a4a24", "#8a6a2a", "#5a2a3a", "#3a3a2a", "#9a7a4a", "#4a2418", "#2a4a52"]
_ATTR_MATS = {}


def _attr_mat(rough=0.8, bump=0.2, noise=0.12, metal=0.0, scale=3.0, emit=0.0):
    """a material that takes each part's colour from the mesh's 'col' attribute, with soft mottling and a little bump"""
    key = (rough, bump, noise, metal, scale, emit)
    if key in _ATTR_MATS: return _ATTR_MATS[key]
    m = bpy.data.materials.new("attr_col"); m.use_nodes = True; _ATTR_MATS[key] = m
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    _try(b.inputs["Specular IOR Level"], "default_value", 0.3)
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "col"; _try(at, "attribute_type", "GEOMETRY")
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 1 - noise; rr.inputs["To Max"].default_value = 1 + noise * 0.6
    L.new(nz.outputs["Fac"], rr.inputs["Value"])
    mul = N.new("ShaderNodeVectorMath"); mul.operation = "SCALE"
    L.new(at.outputs["Color"], mul.inputs[0]); L.new(rr.outputs["Result"], mul.inputs["Scale"])
    L.new(mul.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    if emit:
        L.new(at.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m


def _rgb(c):
    return tuple(_hex(c)) if isinstance(c, str) else tuple(c[:3])


def _jit(c, var, rng, hue=0.02):
    """a colour varied in value (and a touch in warmth) for one stone / book / tile"""
    r, g, b = _rgb(c); k = 1 + rng.uniform(-var, var); w = rng.uniform(-hue, hue)
    return (max(0, r * k * (1 + w)), max(0, g * k), max(0, b * k * (1 - w)))


class MeshBuilder:
    """many small coloured parts merged into one object. Coordinates are local; place the result with at= / rot=."""

    def __init__(self, name):
        self.bm = bmesh.new(); self.col = self.bm.loops.layers.float_color.new("col"); self.name = name

    def _paint(self, verts, color):
        c = (*_rgb(color), 1.0)
        for fc in {f for v in verts for f in v.link_faces}:
            for lp in fc.loops: lp[self.col] = c

    def box(self, center, size, color, rz=0.0, rx=0.0, ry=0.0):
        r = bmesh.ops.create_cube(self.bm, size=1.0); vs = r["verts"]
        Rm = Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix()
        for v in vs:
            v.co = Rm @ Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(center)
        self._paint(vs, color); return vs

    def cyl(self, center, r, h, color, seg=16, r2=None, axis="Z"):
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
        vs = res["verts"]
        Rm = {"Z": Matrix.Identity(3), "X": Matrix.Rotation(math.radians(90), 3, "Y"), "Y": Matrix.Rotation(math.radians(90), 3, "X")}[axis]
        for v in vs: v.co = Rm @ v.co + Vector(center)
        self._paint(vs, color); return vs

    def ball(self, center, r, color, sub=1, squash=(1, 1, 1)):
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r); vs = res["verts"]
        for v in vs: v.co = Vector((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) + Vector(center)
        self._paint(vs, color); return vs

    def prism(self, pts, y0, y1, color, Rm=None, off=(0, 0, 0)):
        """a flat shape drawn in the x/z plane (pts = [(x, z), ...]) extruded from y0 to y1"""
        Rm = Rm or Matrix.Identity(3); off = Vector(off)
        a = [self.bm.verts.new(Rm @ Vector((x, y0, z)) + off) for x, z in pts]
        b = [self.bm.verts.new(Rm @ Vector((x, y1, z)) + off) for x, z in pts]
        n = len(pts)
        try:
            self.bm.faces.new(a[::-1]); self.bm.faces.new(b)
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            self.bm.faces.new((a[i], a[j], b[j], b[i]))
        self._paint(a + b, color); return a + b

    def done(self, mat=None, bevel=0.0, segs=1, at=(0, 0, 0), rot=0.0, smooth=False):
        bmesh.ops.recalc_face_normals(self.bm, faces=list(self.bm.faces))
        if bevel > 0:
            bmesh.ops.bevel(self.bm, geom=list(self.bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True, profile=0.5)
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        ob = _link(bpy.data.objects.new(self.name, me))
        ob.data.materials.append(mat or _attr_mat())
        if smooth:
            for p in me.polygons: p.use_smooth = True
            try: me.set_sharp_from_angle(angle=math.radians(40))
            except Exception: pass
        ob.location = at; ob.rotation_euler = (0, 0, math.radians(rot))
        return ob


def _wall_frame(a, b):
    a, b = Vector(a), Vector(b); d = b - a; d.z = 0; L = d.length; u = d.normalized()
    nrm = Vector((-u.y, u.x, 0))          # the room side: left of a -> b
    return a, u, nrm, L, math.degrees(math.atan2(u.y, u.x))


def _in_hole(s, zz, holes, pad=0.0):
    for hs in holes:
        s0, z0, s1, z1 = hs[:4]; arch = len(hs) > 4 and hs[4]
        if s0 - pad <= s <= s1 + pad and z0 - pad <= zz <= z1 + pad:
            if not arch: return True
            r = (s1 - s0) / 2; zc = z1 - r
            if zz <= zc or (s - (s0 + r)) ** 2 + (zz - zc) ** 2 <= (r + pad) ** 2: return True
    return False


def _slab_cells(L, H, holes):
    """rectangles covering 0..L x 0..H minus the holes' bounding boxes (for a backing slab with openings)"""
    xs = sorted({0.0, L} | {min(L, max(0.0, h[i])) for h in holes for i in (0, 2)})
    zs = sorted({0.0, H} | {min(H, max(0.0, h[i])) for h in holes for i in (1, 3)})
    out = []
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if not any(h[0] < cx < h[2] and h[1] < cz < h[3] for h in holes):
                out.append((xs[i], zs[j], xs[i + 1], zs[j + 1]))
    return out


def masonry(a, b, h=4.0, z=0.0, stone=(0.62, 0.34), color=None, var=0.11, mortar=None, depth=0.05, seed=1, holes=(),
            back=0.3, rough=0.85, gap=0.022):
    """a stone wall from a to b (the room is on the left of a -> b): a mortar backing slab and one bevelled block per stone,
    each a slightly different shade. holes = [(s0, z0, s1, z1, arch?), ...] in metres along the wall / up from z
    (arch=True rounds the top). Leaves the stones' backing open there for windows and doors."""
    a, u, nrm, L, ang = _wall_frame(a, b)
    rng = random.Random(seed); color = color or INTERIOR["stone"]; mortar = mortar or INTERIOR["mortar"]
    mb = MeshBuilder("masonry")
    sw, sh = stone; zz = 0.0; row = 0
    while zz < h - 0.02:
        hh = min(sh * rng.uniform(0.85, 1.15), h - zz)
        s = -sw * (0.5 if row % 2 else 0.0) - rng.uniform(0, 0.15)
        while s < L:
            w = sw * rng.uniform(0.75, 1.3)
            s0, s1 = max(0.0, s), min(L, s + w)
            if s1 - s0 > 0.08:
                cs, cz = (s0 + s1) / 2, zz + hh / 2
                if not _in_hole(cs, cz, holes, pad=0.02):
                    dpt = depth * rng.uniform(0.55, 1.0)
                    mb.box(Vector((cs, dpt / 2, z + cz)), (s1 - s0 - gap, dpt, hh - gap), _jit(color, var, rng))
            s += w
        zz += hh; row += 1
    ob = mb.done(_attr_mat(rough=rough, bump=0.25, noise=0.14, scale=2.5), bevel=min(0.02, gap), segs=2)
    _place_wall(ob, a, u, nrm, ang)
    parts = [ob]
    if back:
        bk = MeshBuilder("masonry_back")
        for (x0, z0, x1, z1) in _slab_cells(L, h, holes):
            bk.box(Vector(((x0 + x1) / 2, -back / 2, z + (z0 + z1) / 2)), (x1 - x0, back, z1 - z0), mortar)
        for hs in holes:          # fill the corners above an arch so no light leaks round it
            if len(hs) > 4 and hs[4]:
                s0, z0, s1, z1 = hs[:4]; r = (s1 - s0) / 2; zc = z1 - r
                for side in (-1, 1):
                    pts = [(s0 + r + side * r, zc)] + [(s0 + r + side * r * math.cos(t), zc + r * math.sin(t)) for t in [k * math.pi / 2 / 8 for k in range(1, 9)]] + [(s0 + r + side * r, z1)]
                    bk.prism([(x, z + zz_) for x, zz_ in pts], -back, 0.0, mortar)
        ob2 = bk.done(_attr_mat(rough=0.95, bump=0.1, noise=0.1))
        _place_wall(ob2, a, u, nrm, ang); parts.append(ob2)
    return group(parts, "masonry_wall")


def _place_wall(ob, a, u, nrm, ang):
    # local x = along the wall, local y = out into the room
    ob.matrix_world = Matrix(((u.x, nrm.x, 0, a.x), (u.y, nrm.y, 0, a.y), (0, 0, 1, a.z), (0, 0, 0, 1)))


def plaster(a, b, h=3.4, z=0.0, color=None, holes=(), thick=0.2, var=0.07):
    """a smooth plaster wall from a to b (room on the left), soft mottled colour, with holes for windows and doors:
    (s0, z0, s1, z1) is a rectangle, (s0, z0, s1, z1, True) an arched opening (match it to arch_window's width and height)"""
    a, u, nrm, L, ang = _wall_frame(a, b)
    color = color or INTERIOR["plaster"]
    mb = MeshBuilder("plaster")
    for (x0, z0, x1, z1) in _slab_cells(L, h, holes):
        mb.box(Vector(((x0 + x1) / 2, -thick / 2, z + (z0 + z1) / 2)), (x1 - x0, thick, z1 - z0), color)
    for hs in holes:          # (s0, z0, s1, z1, True) = an arched opening: fill the two corners above the arch
        if len(hs) > 4 and hs[4]:
            s0, z0, s1, z1 = hs[:4]; r = (s1 - s0) / 2; zc = z1 - r
            for side in (-1, 1):
                pts = [(s0 + r + side * r, zc)] + [(s0 + r + side * r * math.cos(t), zc + r * math.sin(t)) for t in [k * math.pi / 2 / 8 for k in range(1, 9)]] + [(s0 + r + side * r, z1)]
                mb.prism([(x, z + zz_) for x, zz_ in pts], -thick, 0.0, color)
    ob = mb.done(_attr_mat(rough=0.9, bump=0.06, noise=var, scale=1.2))
    _place_wall(ob, a, u, nrm, ang)
    return ob


MOULDINGS = {
    "base":    [(0.0, 0.0), (0.03, 0.0), (0.03, 0.12), (0.02, 0.14), (0.02, 0.17), (0.0, 0.18)],
    "chair":   [(0.0, -0.03), (0.015, -0.03), (0.03, -0.01), (0.035, 0.01), (0.02, 0.03), (0.0, 0.035)],
    "crown":   [(0.0, -0.22), (0.02, -0.22), (0.03, -0.19), (0.07, -0.15), (0.10, -0.08), (0.14, -0.04), (0.16, 0.0), (0.0, 0.0)],
    "cornice": [(0.0, -0.32), (0.03, -0.32), (0.05, -0.28), (0.05, -0.2), (0.1, -0.16), (0.12, -0.1), (0.2, -0.06), (0.22, 0.0), (0.0, 0.0)],
}


def moulding(a, b, z, kind="crown", color=None, scale=1.0):
    """a moulding swept along a wall at height z (base / chair / crown / cornice); it sticks out into the room"""
    prof = [(s * scale, z + zz * scale) for s, zz in MOULDINGS[kind]]
    ob = _sweep(prof + [prof[0]], a, b, step=max(0.5, (Vector(b) - Vector(a)).length), name="moulding_" + kind)
    _finish(ob, M(color or INTERIOR["trim"], "paint", var=0.05, rough=0.55), 0, smooth=True)
    return ob


def column(at, h=4.2, r=0.26, color=None, fluted=True, seed=1, gold_ring=None):
    """a classical column: square plinth, round base mouldings, a fluted shaft with a slight taper, a flared capital
    and a square abacus. gold_ring = a colour for a thin band under the capital."""
    color = color or "#cfc3ae"; rng = random.Random(seed)
    mb = MeshBuilder("column"); dark = _jit(color, 0.0, rng); c2 = tuple(x * 0.92 for x in _rgb(color))
    mb.box((0, 0, 0.11), (2.5 * r, 2.5 * r, 0.22), c2)
    mb.cyl((0, 0, 0.27), r * 1.2, 0.1, color, seg=32)
    mb.cyl((0, 0, 0.35), r * 1.08, 0.07, c2, seg=32)
    hs = h - 0.95
    seg, rings = 48, 10
    rows = []
    for j in range(rings + 1):
        zz = 0.39 + hs * j / rings; tap = 1 - 0.1 * (j / rings) ** 1.5
        row = []
        for i in range(seg):
            t = 2 * math.pi * i / seg
            rr = r * tap * (1 - (0.045 * (0.5 + 0.5 * math.cos(t * 24)) if fluted else 0))
            row.append(mb.bm.verts.new((rr * math.cos(t), rr * math.sin(t), zz)))
        rows.append(row)
    vs = []
    for j in range(rings):
        for i in range(seg):
            k = (i + 1) % seg
            mb.bm.faces.new((rows[j][i], rows[j][k], rows[j + 1][k], rows[j + 1][i]))
    for row in rows: vs += row
    mb._paint(vs, color)
    zt = 0.39 + hs
    if gold_ring: mb.cyl((0, 0, zt + 0.03), r * 0.95, 0.06, gold_ring, seg=32)
    mb.cyl((0, 0, zt + 0.16), r * 0.92, 0.22, c2, seg=32, r2=r * 1.32)
    mb.box((0, 0, zt + 0.33), (2.9 * r, 2.9 * r, 0.12), color)
    mb.box((0, 0, zt + 0.45), (2.7 * r, 2.7 * r, 0.12), c2)
    ob = mb.done(_attr_mat(rough=0.7, bump=0.08, noise=0.06, scale=1.5), bevel=0.012)
    for p in ob.data.polygons: p.use_smooth = True
    try: ob.data.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    ob.location = at
    return ob


def arch(at, w=1.8, h=3.2, rot=0.0, depth=0.5, color=None, ring=0.32, n=13, keystone=None, jambs=True, seed=2):
    """a stone arch framing an opening: wedge stones round a half circle, a bigger keystone, and block jambs.
    at = bottom centre of the opening, front faces -Y before rot (like the other props)."""
    rng = random.Random(seed); color = color or INTERIOR["stone"]
    mb = MeshBuilder("arch"); r = w / 2; zc = h - r
    for i in range(n):
        t0, t1 = math.pi * i / n, math.pi * (i + 1) / n
        gap = 0.012 / max(r, 0.2)
        t0 += gap; t1 -= gap
        big = (i == n // 2)
        ro = r + ring * (1.25 if big else 1.0)
        pts = [(r * math.cos(t0), zc + r * math.sin(t0)), (ro * math.cos(t0), zc + ro * math.sin(t0)),
               (ro * math.cos(t1), zc + ro * math.sin(t1)), (r * math.cos(t1), zc + r * math.sin(t1))]
        pts = [(-x, z) for x, z in pts]
        y0 = -depth / 2 - (0.05 if big else rng.uniform(0.0, 0.02))
        mb.prism(pts, y0, depth / 2, keystone if (big and keystone) else _jit(color, 0.1, rng))
    if jambs:
        zz = 0.0
        while zz < zc - 0.05:
            hh = min(rng.uniform(0.32, 0.45), zc - zz)
            wd = ring * (1.0 if int(zz / 0.4) % 2 else 1.35)
            for s in (-1, 1):
                mb.box((s * (r + wd / 2), 0, zz + hh / 2), (wd - 0.02, depth + 0.04, hh - 0.02), _jit(color, 0.1, rng))
            zz += hh
    ob = mb.done(_attr_mat(rough=0.85, bump=0.25, noise=0.12, scale=2.5), bevel=0.015, segs=2)
    ob.location = at; ob.rotation_euler = (0, 0, math.radians(rot))
    return ob


def _glow_mat(color, strength):
    k = ("glow2", color, strength)
    if k in _MATS: return _MATS[k]
    m = bpy.data.materials.new("glass_glow"); m.use_nodes = True; _MATS[k] = m
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*_rgb(color), 1); b.inputs["Emission Color"].default_value = (*_rgb(color), 1)
    b.inputs["Emission Strength"].default_value = strength; b.inputs["Roughness"].default_value = 0.2
    return m


def arch_window(at, w=1.3, h=2.4, rot=0.0, frame=None, glass=None, bars=(2, 5), glow=4.0, depth=0.12, rose=False):
    """an arched window seen from inside: bright glass (it lights nothing by itself: add light_shaft() and a light),
    a lead grid and a thick frame. at = bottom centre, front faces -Y before rot."""
    frame = frame or "#2a2420"; glass = glass or INTERIOR["glass"]
    r = w / 2; zc = h - r
    outline = [(-r, 0.0), (r, 0.0)] + [(r * math.cos(k * math.pi / 16), zc + r * math.sin(k * math.pi / 16)) for k in range(17)]
    gl = MeshBuilder("window_glass"); gl.prism(outline, 0.0, 0.01, glass)
    g_ob = gl.done(_glow_mat(glass, glow))
    g_ob.visible_shadow = False
    fb = MeshBuilder("window_bars"); fc = frame
    nx, nz = bars
    for i in range(1, nx + 1):
        x = -r + w * i / (nx + 1)
        top = zc + math.sqrt(max(0.0, r * r - x * x))
        fb.box((x, -0.01, top / 2), (0.035, 0.03, top), fc)
    for j in range(1, nz + 1):
        zz = (zc + r * 0.6) * j / (nz + 1)
        half = r if zz <= zc else math.sqrt(max(0.0, r * r - (zz - zc) ** 2))
        fb.box((0, -0.01, zz), (2 * half, 0.03, 0.035), fc)
    for k in range(16):
        t0, t1 = k * math.pi / 16, (k + 1) * math.pi / 16
        p0 = Vector((r * math.cos(t0), 0, zc + r * math.sin(t0))); p1 = Vector((r * math.cos(t1), 0, zc + r * math.sin(t1)))
        mid = (p0 + p1) / 2; ln = (p1 - p0).length
        fb.box((mid.x, -0.02, mid.z), (ln + 0.02, depth, 0.09), fc, ry=-math.degrees(math.atan2(p1.z - p0.z, p1.x - p0.x)))
    for s in (-1, 1):
        fb.box((s * r, -0.02, zc / 2), (0.09, depth, zc), fc)
    fb.box((0, -0.06, -0.04), (w + 0.25, 0.22, 0.09), "#8a7f70")
    if rose:
        for k in range(8):
            t = k * math.pi / 8
            fb.box((0, -0.012, zc + 0.02), (r * 1.7, 0.03, 0.03), fc, ry=math.degrees(t))
    f_ob = fb.done(_attr_mat(rough=0.6, bump=0.05, noise=0.05), bevel=0.006)
    g = group([g_ob, f_ob], "arch_window"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def rose_window(at, r=1.0, rot=0.0, colors=("#e8b04a", "#c0392b", "#2c5aa0", "#3f8f5a"), glow=3.5, ring="#8f8574"):
    """a round stained-glass rose window: coloured petals of light, a stone ring and tracery. at = centre."""
    gl = MeshBuilder("rose_glass"); n = 12
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        for (r0, r1, ci) in ((0.18 * r, 0.55 * r, k % 2), (0.55 * r, r, 2 + k % 2)):
            pts = [(r0 * math.cos(t0), r0 * math.sin(t0)), (r1 * math.cos(t0), r1 * math.sin(t0)),
                   (r1 * math.cos((t0 + t1) / 2), r1 * math.sin((t0 + t1) / 2)), (r1 * math.cos(t1), r1 * math.sin(t1)), (r0 * math.cos(t1), r0 * math.sin(t1))]
            gl.prism(pts, 0.0, 0.01, colors[ci % len(colors)])
    gl.prism([(0.18 * r * math.cos(2 * math.pi * k / 16), 0.18 * r * math.sin(2 * math.pi * k / 16)) for k in range(16)], -0.005, 0.012, colors[0])
    g_ob = gl.done(_attr_mat(rough=0.3, bump=0, noise=0.05, emit=glow)); g_ob.visible_shadow = False
    tr = MeshBuilder("rose_tracery")
    for k in range(n):
        t = 2 * math.pi * k / n
        c = Vector((math.cos(t), 0, math.sin(t))) * (0.59 * r)
        tr.box((c.x, -0.02, c.z), (0.82 * r, 0.05, 0.035), ring, ry=-math.degrees(t))
    for (rr, wd) in ((0.18 * r, 0.04), (0.55 * r, 0.045), (r, 0.16)):
        for k in range(32):
            t0, t1 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
            p0 = Vector((rr * math.cos(t0), 0, rr * math.sin(t0))); p1 = Vector((rr * math.cos(t1), 0, rr * math.sin(t1)))
            mid = (p0 + p1) / 2
            tr.box((mid.x, -0.03, mid.z), ((p1 - p0).length + 0.01, 0.08 if wd > 0.1 else 0.05, wd), ring, ry=-math.degrees(math.atan2(p1.z - p0.z, p1.x - p0.x)))
    t_ob = tr.done(_attr_mat(rough=0.8, bump=0.15, noise=0.1), bevel=0.008)
    g = group([g_ob, t_ob], "rose_window"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def light_shaft(start, end, w=1.0, w2=None, color=(1.0, 0.86, 0.62), strength=0.35, thick=None):
    """a soft beam of window light from `start` (the window) to `end` (the floor patch). Painted, not simulated: an
    additive glow that fades along the beam and at its edges, so it costs nothing to render. Add a real light too."""
    a, b = Vector(start), Vector(end); w2 = w2 or w * 1.25; th = thick or w * 0.9
    ax = (b - a); L = ax.length; f = ax.normalized()
    side = f.cross(Vector((0, 0, 1)))
    if side.length < 1e-3: side = Vector((1, 0, 0))
    side.normalize(); up = side.cross(f).normalized()
    bm = bmesh.new(); uv = None
    rings = []
    for (p, ww, tt) in ((a, w, th), (b, w2, th * 1.25)):
        rings.append([bm.verts.new(p + side * sx * ww / 2 + up * sz * tt / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    me = bpy.data.meshes.new("light_shaft"); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new("light_shaft", me))
    m = bpy.data.materials.new("shaft"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Ln = nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial"); add = N.new("ShaderNodeAddShader")
    tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    fac = N.new("ShaderNodeMath"); fac.operation = "POWER"; fac.inputs[1].default_value = 2.0
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    Ln.new(lw.outputs["Facing"], inv.inputs[1]); Ln.new(inv.outputs[0], fac.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    # fade along the beam: object coordinates projected on the beam axis
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = tuple(f / L)
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = tuple(a)
    Ln.new(tc.outputs["Object"], sub.inputs[0]); Ln.new(sub.outputs[0], dot.inputs[0])
    along = N.new("ShaderNodeMapRange"); along.inputs["From Min"].default_value = 0.0; along.inputs["From Max"].default_value = 1.0
    along.inputs["To Min"].default_value = 1.0; along.inputs["To Max"].default_value = 0.15
    Ln.new(dot.outputs["Value"], along.inputs["Value"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.0; Ln.new(tc.outputs["Object"], nz.inputs["Vector"])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; Ln.new(fac.outputs[0], m1.inputs[0]); Ln.new(along.outputs["Result"], m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; Ln.new(m1.outputs[0], m2.inputs[0]); Ln.new(nz.outputs["Fac"], m2.inputs[1])
    m3 = N.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = strength * 2.2; Ln.new(m2.outputs[0], m3.inputs[0])
    Ln.new(m3.outputs[0], em.inputs["Strength"])
    Ln.new(tr.outputs[0], add.inputs[0]); Ln.new(em.outputs[0], add.inputs[1]); Ln.new(add.outputs[0], out.inputs["Surface"])
    _try(m, "surface_render_method", "BLENDED"); _try(m, "use_transparency_overlap", True)
    ob.data.materials.append(m)
    ob.visible_shadow = False
    _try(ob, "visible_diffuse", False); _try(ob, "visible_glossy", False)
    return ob


def _gather_panel(w, h, folds, depth, gather_z, gather_k, side, color, mb, rng):
    """one curtain panel hanging from z = 0 down to -h, gathered toward its outer edge at gather_z"""
    nx, nz = max(20, folds * 8), 28
    grid = []
    for i in range(nx + 1):
        u = i / nx; col = []
        for j in range(nz + 1):
            zz = -h * j / nz
            g = math.exp(-((zz - gather_z) / (h * 0.28)) ** 2)        # 1 at the tie-back
            k = 1 - (1 - gather_k) * g * (1 if gather_z > -h + 0.05 else 0)
            x = side * (w * (1 - u * k))                               # outer edge at side*w, inner edge pulled out
            amp = depth * (0.6 + 0.4 * (j / nz)) * (1 + 1.2 * g)
            y = amp * math.sin(2 * math.pi * folds * u + 0.3 * side)
            col.append(mb.bm.verts.new((x, y, zz)))
        grid.append(col)
    vs = []
    for i in range(nx):
        for j in range(nz):
            mb.bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    for c in grid: vs += c
    mb._paint(vs, color)
    return grid


def drapes(at, w=2.2, h=3.4, rot=0.0, color=None, trim=None, tieback=0.58, pelmet=True, tassels=True, folds=5, open_k=0.3):
    """a pair of gathered velvet drapes (at = top centre, front faces -Y before rot): each panel pulled to the side by a
    gold tie-back with a tassel, a shaped pelmet with a gold fringe on top. tieback = height of the tie-back as a share
    of h from the top; open_k = how narrow each panel gets there."""
    color = color or INTERIOR["velvet"]; trim = trim or INTERIOR["gold"]; rng = random.Random(3)
    vel = PBR("velvet", tint=color, tint_k=0.85, sat=1.15, scale=0.5, normal=0.6)
    gz = -h * tieback
    mb_obs = []
    for side in (-1, 1):
        sub = MeshBuilder("drape_panel")
        _gather_panel(w / 2, h, folds, 0.07, gz, open_k, side, color, sub, rng)
        mb_obs.append(sub.done(vel, smooth=True))
    gold = MeshBuilder("drape_gold")
    for side in (-1, 1):
        xc = side * (w / 2) * (1 - (1 - open_k) / 2) * 0.98
        # tie-back rope (a squashed ring of small balls) and the tassel
        for k in range(14):
            t = 2 * math.pi * k / 14
            gold.ball((xc + math.cos(t) * w / 2 * open_k * 0.55, 0.11 * math.sin(t) + 0.02, gz), 0.03, trim, sub=1)
        if tassels:
            tx = xc + side * w / 2 * open_k * 0.5
            gold.ball((tx, -0.1, gz - 0.06), 0.05, trim, sub=1)
            gold.cyl((tx, -0.1, gz - 0.22), 0.07, 0.22, trim, seg=12, r2=0.025)
            gold.cyl((tx, -0.1, gz - 0.34), 0.075, 0.03, "#b8862a", seg=12)
    if pelmet:
        pw = w + 0.3
        pel = MeshBuilder("pelmet")
        pel.box((0, -0.06, -0.16), (pw, 0.18, 0.36), color)
        n = 7
        for k in range(n):
            x = -pw / 2 + pw * (k + 0.5) / n
            pts = [(x - pw / n / 2 + 0.01, 0.0)] + [(x + pw / n / 2 * math.cos(t), -0.17 * math.sin(t)) for t in [math.pi - i * math.pi / 8 for i in range(9)]]
            pel.prism([(px, -0.34 + pz) for px, pz in pts], -0.16, 0.02, color)
        p_ob = pel.done(vel)
        for k in range(n):
            x = -pw / 2 + pw * (k + 0.5) / n
            for i in range(9):
                t = math.pi - i * math.pi / 8
                gold.box((x + pw / n / 2 * math.cos(t), -0.17, -0.34 - 0.17 * math.sin(t) - 0.03), (0.06, 0.02, 0.07), trim)
            gold.ball((x, -0.17, -0.34 - 0.24), 0.035, trim, sub=1)
        gold.box((0, -0.16, -0.02), (pw + 0.02, 0.03, 0.05), trim)
        gold.box((0, -0.16, -0.27), (pw + 0.02, 0.03, 0.025), trim)
        mb_obs.append(p_ob)
    g_ob = gold.done(M(trim, "gold"))
    g = group(mb_obs + [g_ob], "drapes"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def bookcase(at, w=1.8, h=2.4, rot=0.0, depth=0.42, color=None, seed=5, shelves=None, fill=0.9, top=True):
    """a full bookcase: carcass, shelves, crown, and hundreds of books in muted colours (some leaning, some lying in
    stacks, a few gaps with small objects). One mesh for the books. at = bottom centre, front faces -Y before rot."""
    rng = random.Random(seed); color = color or INTERIOR["wood_dark"]
    wood = M(color, "wood", rough=0.6)
    car = MeshBuilder("bookcase")
    car.box((0, depth / 2 - 0.01, h / 2), (w, 0.02, h), tuple(x * 0.6 for x in _rgb(color)))
    for s in (-1, 1): car.box((s * (w / 2 - 0.025), depth / 2 * 0.5, h / 2), (0.05, depth, h), color)
    n = shelves or max(3, int((h - 0.2) / 0.38))
    zs = [0.1 + (h - 0.25) * i / n for i in range(n + 1)]
    for zz in zs: car.box((0, depth / 2 * 0.5, zz), (w - 0.06, depth, 0.035), color)
    car.box((0, depth / 2 * 0.5 - 0.02, 0.05), (w, depth + 0.02, 0.1), color)
    if top:
        car.box((0, depth / 2 * 0.5 - 0.03, h + 0.04), (w + 0.1, depth + 0.08, 0.08), color)
        car.box((0, depth / 2 * 0.5 - 0.05, h + 0.1), (w + 0.16, depth + 0.12, 0.05), color)
    c_ob = car.done(wood, bevel=0.008)
    bk = MeshBuilder("books")
    for i in range(n):
        z0, z1 = zs[i] + 0.0175, zs[i + 1] - 0.0175
        x = -w / 2 + 0.06
        while x < w / 2 - 0.08:
            r = rng.random()
            if r > fill:
                if rng.random() < 0.5:     # a small object in the gap
                    bk.ball((x + 0.06, 0.0, z0 + 0.07), 0.06, rng.choice(["#b89a5a", "#7a8a8a", "#a05a3a"]), sub=1, squash=(1, 1, 1.2))
                x += rng.uniform(0.1, 0.18); continue
            if r < 0.06:                    # a lying stack
                for k in range(rng.randint(2, 4)):
                    bk.box((x + 0.11, 0.0, z0 + 0.02 + 0.04 * k), (0.22 - 0.02 * k, 0.17, 0.035), _jit(rng.choice(BOOKS), 0.12, rng))
                x += 0.25; continue
            bw = rng.uniform(0.025, 0.06); bh = min(z1 - z0 - 0.02, rng.uniform(0.2, 0.32)); bd = rng.uniform(0.15, 0.24)
            lean = rng.uniform(8, 18) if rng.random() < 0.06 else 0.0
            col = _jit(rng.choice(BOOKS), 0.12, rng)
            bk.box((x + bw / 2 + (bh * math.sin(math.radians(lean)) / 2), -0.01 + (0.24 - bd) / 2, z0 + bh / 2 * math.cos(math.radians(lean))), (bw, bd, bh), col, ry=lean)
            if rng.random() < 0.4:
                bk.box((x + bw / 2, -0.01 + (0.24 - bd) / 2 - bd / 2 - 0.001, z0 + bh * 0.8), (bw * 0.9, 0.003, 0.012), "#c8a24a")
            x += bw + rng.uniform(0.0, 0.006) + (bh * 0.3 if lean else 0)
    b_ob = bk.done(_attr_mat(rough=0.75, bump=0.05, noise=0.08, scale=8), bevel=0.003)
    b_ob.location = (0, -0.03, 0); b_ob.parent = None
    g = group([c_ob, b_ob], "bookcase"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def _flame_mesh(name, r=0.04, h=0.12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0)
    for v in bm.verts:
        z = (v.co.z + 1) / 2
        k = r * (1 - z ** 1.6) * (0.4 + 0.6 * math.sin(math.pi * min(1, z * 1.6)) ** 0.5)
        v.co = Vector((v.co.x * k, v.co.y * k, z * h))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


def flame(at, r=0.04, h=0.12, color=(1.0, 0.62, 0.18), strength=12.0, seed=0, flicker=True):
    """a small emissive flame (candles, sconces, braziers) that flickers"""
    ob = _link(bpy.data.objects.new("flame", _flame_mesh("flame", r, h)))
    ob.data.materials.append(M(color, "glow", emit=strength)); ob.location = at; ob.visible_shadow = False
    if flicker:
        rng = random.Random(seed)
        ph = rng.uniform(0, 6)
        for f in range(1, bpy.context.scene.frame_end + 2, 2):
            t = f / FPS
            k = 1 + 0.12 * math.sin(t * 17 + ph) + 0.08 * math.sin(t * 29 + ph * 2)
            KEYS.vec(ob, "scale", f, (1 / k ** 0.5, 1 / k ** 0.5, k))
    return ob


def flicker_light(ob, base=None, amount=0.18, seed=0, step=2):
    """make a light breathe like fire (energy keyed every `step` frames)"""
    base = base if base is not None else ob.data.energy; rng = random.Random(seed); ph = rng.uniform(0, 6)
    for f in range(1, bpy.context.scene.frame_end + 2, step):
        t = f / FPS
        KEYS.val(ob.data, "energy", f, base * (1 + amount * (0.6 * math.sin(t * 11 + ph) + 0.4 * math.sin(t * 23 + ph * 1.7))))
    return ob


def fire(at, w=0.6, n=7, seed=3, energy=120, color=(1.0, 0.55, 0.2)):
    """a log fire: logs, a cluster of flickering flames and a warm flickering light"""
    rng = random.Random(seed); at = Vector(at); parts = []
    lg = MeshBuilder("logs")
    for k in range(3):
        lg.cyl((rng.uniform(-0.05, 0.05), 0, 0.06 + 0.05 * k), 0.06, w * 0.9, _jit("#4a2c1a", 0.15, rng), seg=10, axis="X")
    lo = lg.done(M("#4a2c1a", "wood")); lo.location = at; lo.rotation_euler = (0, 0, math.radians(rng.uniform(-10, 10))); parts.append(lo)
    for k in range(n):
        x = (k / max(1, n - 1) - 0.5) * w * 0.8
        hh = rng.uniform(0.18, 0.38) * (1 - abs(x) / w)
        parts.append(flame(at + Vector((x, rng.uniform(-0.05, 0.05), 0.1)), r=rng.uniform(0.05, 0.08), h=hh, color=color, strength=10, seed=seed * 10 + k))
    L_ = light("POINT", at + Vector((0, -0.25, 0.35)), energy=energy, color=(1.0, 0.6, 0.3), radius=0.25, reach=10, name="fire_light")
    flicker_light(L_, amount=0.22, seed=seed); parts.append(L_)
    return group(parts, "fire")


def fireplace(at, rot=0.0, w=1.7, h=1.5, color=None, lit=True, seed=4):
    """a stone fireplace: hearth, firebox, jambs, a carved mantel shelf, and a live fire. at = bottom centre on the wall"""
    color = color or "#b8ab96"; rng = random.Random(seed)
    mb = MeshBuilder("fireplace")
    mb.box((0, -0.25, 0.06), (w + 0.5, 0.7, 0.12), _jit(color, 0.05, rng))
    for s in (-1, 1):
        mb.box((s * (w / 2 - 0.15), -0.12, h / 2), (0.3, 0.32, h), _jit(color, 0.05, rng))
        mb.box((s * (w / 2 - 0.15), -0.15, 0.2), (0.38, 0.36, 0.4), _jit(color, 0.05, rng))
    mb.box((0, -0.12, h - 0.15), (w, 0.32, 0.3), _jit(color, 0.05, rng))
    mb.box((0, -0.2, h + 0.05), (w + 0.35, 0.45, 0.1), _jit(color, 0.05, rng))
    mb.box((0, -0.17, h - 0.03), (w + 0.2, 0.38, 0.08), _jit(color, 0.05, rng))
    mb.box((0, 0.12, h / 2 - 0.1), (w - 0.3, 0.1, h - 0.3), "#1c1714")
    ob = mb.done(_attr_mat(rough=0.8, bump=0.15, noise=0.08, scale=2), bevel=0.015, segs=2)
    parts = [ob]
    if lit:
        f = fire((0, 0.0, 0.12), w=w * 0.45, seed=seed); parts.append(f)
    g = group(parts, "fireplace"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def chandelier(at, r=0.75, arms=8, color=None, drop=1.2, energy=180, seed=2):
    """a gold chandelier hanging `drop` metres below `at` (the ceiling point): ring, arms, candles, flames, a warm light"""
    color = color or INTERIOR["gold"]; at = Vector(at)
    mb = MeshBuilder("chandelier"); c = Vector((0, 0, -drop))
    for k in range(int(drop / 0.09)):
        mb.box((0, 0, -0.05 - 0.09 * k), (0.02, 0.05, 0.08) if k % 2 else (0.05, 0.02, 0.08), color)
    mb.cyl(c + Vector((0, 0, 0.0)), 0.07, 0.4, color, seg=16)
    mb.ball(c + Vector((0, 0, -0.25)), 0.1, color)
    for k in range(32):
        t0, t1 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
        p0 = Vector((r * math.cos(t0), r * math.sin(t0), 0)); p1 = Vector((r * math.cos(t1), r * math.sin(t1), 0))
        mid = c + (p0 + p1) / 2
        mb.box(mid, ((p1 - p0).length + 0.01, 0.035, 0.035), color, rz=math.degrees((t0 + t1) / 2) + 90)
    parts = []
    for k in range(arms):
        t = 2 * math.pi * k / arms
        p = c + Vector((r * math.cos(t), r * math.sin(t), 0))
        mb.box(c + Vector((r / 2 * math.cos(t), r / 2 * math.sin(t), -0.05)), (r, 0.025, 0.025), color, rz=math.degrees(t))
        mb.cyl(p + Vector((0, 0, 0.03)), 0.045, 0.04, color, seg=10)
        mb.cyl(p + Vector((0, 0, 0.12)), 0.022, 0.14, "#f2ead8", seg=8)
        parts.append(flame(at + p + Vector((0, 0, 0.19)), r=0.022, h=0.07, seed=seed * 10 + k))
    ob = mb.done(M(color, "gold"), bevel=0.004); ob.location = at
    L_ = light("POINT", at + c + Vector((0, 0, 0.1)), energy=energy, color=(1.0, 0.75, 0.45), radius=r * 0.8, reach=14, name="chandelier_light")
    flicker_light(L_, amount=0.06, seed=seed)
    return group([ob, L_] + parts, "chandelier")


def sconce(at, rot=0.0, color=None, energy=25, seed=1):
    """a wall candle sconce (at = the wall point, it sticks out toward -Y before rot) with a flame and a small light"""
    color = color or INTERIOR["gold"]
    mb = MeshBuilder("sconce")
    mb.box((0, -0.01, 0), (0.1, 0.02, 0.22), color)
    mb.box((0, -0.1, -0.04), (0.025, 0.18, 0.025), color)
    mb.cyl((0, -0.18, -0.02), 0.05, 0.03, color, seg=12)
    mb.cyl((0, -0.18, 0.06), 0.02, 0.14, "#f2ead8", seg=8)
    ob = mb.done(M(color, "gold"), bevel=0.004)
    fl = flame((0, -0.18, 0.13), r=0.02, h=0.065, seed=seed)
    L_ = light("POINT", (0, -0.25, 0.18), energy=energy, color=(1.0, 0.7, 0.4), radius=0.05, reach=5, name="sconce_light")
    flicker_light(L_, amount=0.1, seed=seed)
    g = group([ob, fl, L_], "sconce"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def portrait(at, w=0.9, h=1.15, rot=0.0, frame=None, bg="#3c4a3e", coat="#1e2430", face="#e8d2b8", seed=1, sash=None):
    """a framed oil portrait of a stern man (painted shapes, no image file): moulded gold frame, dark background,
    head, moustache, coat, optional sash. at = centre of the picture on the wall, front faces -Y before rot."""
    frame = frame or INTERIOR["gold"]
    fm = MeshBuilder("portrait_frame")
    for (cx, cz, sx, sz) in ((0, h / 2, w + 0.16, 0.1), (0, -h / 2, w + 0.16, 0.1), (w / 2, 0, 0.1, h + 0.16), (-w / 2, 0, 0.1, h + 0.16)):
        fm.box((cx, -0.03, cz), (sx, 0.06, sz), frame)
        fm.box((cx * 0.97, -0.05, cz * 0.97), (sx * 0.9 if sx > sz else 0.04, 0.03, 0.04 if sx > sz else sz * 0.92), tuple(x * 0.8 for x in _rgb(frame)))
    f_ob = fm.done(M(frame, "gold"), bevel=0.008)
    cv = MeshBuilder("portrait_paint")
    cv.box((0, 0, 0), (w, 0.02, h), bg)
    cv.prism([(-w * 0.42, -h / 2), (w * 0.42, -h / 2), (w * 0.32, -h * 0.05), (0.12 * w, h * 0.02), (-0.12 * w, h * 0.02), (-w * 0.32, -h * 0.05)], -0.013, -0.011, coat)
    cv.prism([(math.cos(t) * w * 0.17, h * 0.2 + math.sin(t) * h * 0.17) for t in [k * math.pi / 10 for k in range(20)]], -0.016, -0.012, face)
    cv.prism([(-0.13 * w, h * 0.12), (0.13 * w, h * 0.12), (0.05 * w, h * 0.14), (-0.05 * w, h * 0.14)], -0.018, -0.016, "#2a1e16")
    cv.prism([(math.cos(t) * w * 0.18, h * 0.27 + abs(math.sin(t)) * h * 0.12) for t in [k * math.pi / 10 for k in range(11)]], -0.018, -0.016, "#3a2a1c")
    if sash:
        cv.prism([(-w * 0.3, -h * 0.08), (-w * 0.2, -h * 0.02), (w * 0.35, -h * 0.45), (w * 0.25, -h * 0.5)], -0.02, -0.018, sash)
    c_ob = cv.done(_attr_mat(rough=0.55, bump=0.15, noise=0.12, scale=12))
    g = group([f_ob, c_ob], "portrait"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def tile_floor(center, size=(10, 10), tile=0.6, a=None, b=None, grout="#3e3830", seed=6, var=0.07, z=0.0, rot=0.0):
    """a stone floor of single bevelled tiles in a checker (grout lines with real depth). center = middle of the floor"""
    a = a or INTERIOR["floor_a"]; b = b or INTERIOR["floor_b"]; rng = random.Random(seed)
    mb = MeshBuilder("tile_floor")
    sx, sy = size; nx, ny = int(sx / tile) + 1, int(sy / tile) + 1
    for i in range(nx):
        for j in range(ny):
            x = -sx / 2 + (i + 0.5) * tile; y = -sy / 2 + (j + 0.5) * tile
            mb.box((x, y, -0.02 + rng.uniform(-0.003, 0.003)), (tile - 0.015, tile - 0.015, 0.04), _jit(a if (i + j) % 2 else b, var, rng))
    ob = mb.done(_attr_mat(rough=0.5, bump=0.12, noise=0.12, scale=1.5), bevel=0.006)
    base = box((sx, sy, 0.05), Vector(center) + Vector((0, 0, z - 0.07)), M(grout, "paint"), bevel=0)
    ob.location = Vector(center) + Vector((0, 0, z)); ob.rotation_euler = (0, 0, math.radians(rot))
    return group([ob, base], "tile_floor")


def beam_ceiling(center, size=(10, 10), z=4.2, color=None, beam=0.22, spacing=1.4, plaster_col=None, axis="X"):
    """a flat ceiling with heavy wooden beams (and two cross beams)"""
    color = color or INTERIOR["wood_dark"]; sx, sy = size; c = Vector(center)
    parts = [box((sx, sy, 0.1), c + Vector((0, 0, z)), M(plaster_col or INTERIOR["plaster"], "paint", var=0.06), bevel=0)]
    mb = MeshBuilder("beams")
    if axis == "X":
        n = int(sy / spacing)
        for k in range(n + 1):
            mb.box((0, -sy / 2 + sy * k / max(1, n), z - beam / 2), (sx, beam, beam), color)
    else:
        n = int(sx / spacing)
        for k in range(n + 1):
            mb.box((-sx / 2 + sx * k / max(1, n), 0, z - beam / 2), (beam, sy, beam), color)
    ob = mb.done(M(color, "wood"), bevel=0.012); ob.location = c
    parts.append(ob)
    return group(parts, "ceiling")


def banner(at, w=0.8, h=2.2, rot=0.0, color="#7a1c22", trim=None, emblem="#1c1c1c", rod=True):
    """a hanging cloth banner with a pointed tail, a gold border and fringe, and a simple eagle-like emblem.
    at = top centre, front faces -Y before rot"""
    trim = trim or INTERIOR["gold"]
    mb = MeshBuilder("banner")
    pts = [(-w / 2, 0), (w / 2, 0), (w / 2, -h + 0.3), (0, -h), (-w / 2, -h + 0.3)]
    mb.prism(pts, 0.0, 0.015, color)
    g = MeshBuilder("banner_gold")
    for (p0, p1) in zip(pts, pts[1:] + pts[:1]):
        a, b = Vector((p0[0], 0, p0[1])), Vector((p1[0], 0, p1[1])); mid = (a + b) / 2
        g.box((mid.x, -0.006, mid.z), ((b - a).length * 0.98, 0.012, 0.04), trim, ry=-math.degrees(math.atan2(b.z - a.z, b.x - a.x)))
    if rod:
        g.cyl((0, -0.01, 0.03), 0.025, w + 0.25, trim, seg=10, axis="X")
        for s in (-1, 1): g.ball((s * (w / 2 + 0.14), -0.01, 0.03), 0.045, trim)
    em = MeshBuilder("banner_emblem")
    ey = -h * 0.42
    em.prism([(0, ey + 0.2), (0.06, ey + 0.08), (0.28, ey + 0.16), (0.12, ey - 0.02), (0.18, ey - 0.22), (0, ey - 0.12),
              (-0.18, ey - 0.22), (-0.12, ey - 0.02), (-0.28, ey + 0.16), (-0.06, ey + 0.08)], -0.004, 0.0, emblem)
    obs = [mb.done(PBR("velvet", tint=color, tint_k=0.85, scale=0.5, normal=0.5)), g.done(M(trim, "gold")), em.done(_attr_mat(rough=0.6, bump=0))]
    gr = group(obs, "banner"); gr.location = at; gr.rotation_euler = (0, 0, math.radians(rot))
    return gr


def papers(at, n=6, rot=0.0, seed=1, spread=0.25, color="#efe8d8"):
    """loose sheets on a desk, each a little turned, with faint lines of writing"""
    rng = random.Random(seed); mb = MeshBuilder("papers")
    for k in range(n):
        x, y = rng.uniform(-spread, spread), rng.uniform(-spread, spread) * 0.6
        rz = rng.uniform(-25, 25)
        mb.box((x, y, 0.002 + 0.0012 * k), (0.21, 0.29, 0.001), _jit(color, 0.04, rng), rz=rz)
        for l in range(6):
            Rm = Matrix.Rotation(math.radians(rz), 3, "Z")
            p = Vector((x, y, 0.0028 + 0.0012 * k)) + Rm @ Vector((-0.02, 0.1 - 0.035 * l, 0))
            mb.box(p, (0.14 if l % 3 else 0.09, 0.006, 0.0004), "#4a4a5a", rz=rz)
    ob = mb.done(_attr_mat(rough=0.8, bump=0, noise=0.03)); ob.location = at; ob.rotation_euler = (0, 0, math.radians(rot))
    return ob


def desk_set(at, rot=0.0, seed=2):
    """inkwell, quill, a stamp, a candlestick with a flame, a stack of books, a letter tray: a lived-in desk top"""
    rng = random.Random(seed); mb = MeshBuilder("desk_set"); parts = []
    mb.cyl((0.25, 0.1, 0.03), 0.04, 0.06, "#1a2030", seg=14); mb.cyl((0.25, 0.1, 0.07), 0.018, 0.02, "#b08a3a", seg=10)
    mb.box((0.25, 0.04, 0.1), (0.008, 0.008, 0.18), "#f4f0e6", ry=25)
    mb.prism([(0, 0), (0.025, 0.06), (0.02, 0.16), (0, 0.18), (-0.01, 0.1)], -0.002, 0.002, "#f4f0e6",
             Rm=Matrix.Rotation(math.radians(-25), 3, "Y"), off=(0.27, 0.04, 0.05))
    mb.cyl((-0.3, 0.12, 0.04), 0.035, 0.08, "#5a3020", seg=12); mb.cyl((-0.3, 0.12, 0.1), 0.012, 0.05, "#6a4028", seg=8)
    for k in range(3):
        mb.box((-0.05, 0.18, 0.025 + 0.045 * k), (0.26 - 0.02 * k, 0.19, 0.042), _jit(rng.choice(BOOKS), 0.1, rng), rz=rng.uniform(-8, 8))
    mb.box((0.05, -0.12, 0.02), (0.26, 0.2, 0.04), "#5a3a22")
    mb.box((0.05, -0.12, 0.045), (0.24, 0.18, 0.01), "#efe8d8")
    mb.cyl((-0.35, -0.1, 0.01), 0.06, 0.02, "#b08a3a", seg=16); mb.cyl((-0.35, -0.1, 0.09), 0.012, 0.16, "#b08a3a", seg=10)
    mb.cyl((-0.35, -0.1, 0.2), 0.02, 0.1, "#f2ead8", seg=10)
    ob = mb.done(_attr_mat(rough=0.55, bump=0.05, noise=0.06), bevel=0.003)
    parts.append(ob)
    parts.append(flame((-0.35, -0.1, 0.25), r=0.02, h=0.06, seed=seed))
    g = group(parts, "desk_set"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    return g


def strongbox(at, rot=0.0, s=1.0, open_t=None, open_dur=0.7, coins=60, notes=10, seed=7, body="#2c3a34", iron="#1d2124",
              gold=None, lining="#7a1820"):
    """THE hero prop: an iron-bound cash box with riveted bands, corner brackets, a gold lock plate with keyhole, ring
    handles, a red lining, bundles of banknotes and a heap of gold coins. open_t = time the lid swings open.
    at = bottom centre, front faces -Y before rot; s = size (1.0 = 0.62 m wide)."""
    gold = gold or INTERIOR["gold"]; rng = random.Random(seed)
    W_, D_, H_ = 0.62 * s, 0.42 * s, 0.30 * s; LH = 0.12 * s
    mb = MeshBuilder("strongbox_body")
    mb.box((0, 0, H_ / 2), (W_, D_, H_), body)
    mb.box((0, 0, H_ - 0.004), (W_ - 0.05 * s, D_ - 0.05 * s, 0.01), lining)
    for x in (-W_ * 0.3, W_ * 0.3):
        mb.box((x, 0, H_ / 2), (0.05 * s, D_ + 0.012, H_ + 0.004), iron)
    for z in (0.04 * s, H_ - 0.04 * s):
        mb.box((0, 0, z), (W_ + 0.012, D_ + 0.012, 0.035 * s), iron)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box((sx * (W_ / 2 - 0.035 * s), sy * (D_ / 2 + 0.004), H_ / 2), (0.08 * s, 0.012, H_ + 0.008), iron)
            mb.box((sx * (W_ / 2 + 0.004), sy * (D_ / 2 - 0.035 * s), H_ / 2), (0.012, 0.08 * s, H_ + 0.008), iron)
    rv = MeshBuilder("strongbox_rivets")
    for x in (-W_ * 0.3, W_ * 0.3):
        for k in range(5):
            z = 0.03 * s + (H_ - 0.06 * s) * k / 4
            rv.ball((x, -D_ / 2 - 0.009, z), 0.009 * s, "#9a9890", sub=1)
    for k in range(13):
        x = -W_ / 2 + 0.03 * s + (W_ - 0.06 * s) * k / 12
        for z in (0.04 * s, H_ - 0.04 * s):
            rv.ball((x, -D_ / 2 - 0.01, z), 0.008 * s, "#9a9890", sub=1)
    lp = MeshBuilder("strongbox_lock")
    lp.box((0, -D_ / 2 - 0.008, H_ * 0.62), (0.13 * s, 0.012, 0.15 * s), gold)
    lp.box((0, -D_ / 2 - 0.014, H_ * 0.62), (0.1 * s, 0.006, 0.12 * s), tuple(x * 0.85 for x in _rgb(gold)))
    lp.cyl((0, -D_ / 2 - 0.018, H_ * 0.65), 0.012 * s, 0.006, "#0a0a0a", seg=12, axis="Y")
    lp.box((0, -D_ / 2 - 0.018, H_ * 0.6), (0.01 * s, 0.006, 0.03 * s), "#0a0a0a")
    for sx in (-1, 1):
        for k in range(16):
            t = 2 * math.pi * k / 16
            lp.box((sx * (W_ / 2 + 0.03 * s), 0.0 + math.cos(t) * 0.045 * s, H_ * 0.6 + math.sin(t) * 0.045 * s), (0.012 * s, 0.02 * s, 0.02 * s), gold, rx=math.degrees(t))
        lp.box((sx * (W_ / 2 + 0.012), 0, H_ * 0.6 + 0.05 * s), (0.02, 0.05 * s, 0.03 * s), gold)
    # contents
    ct = MeshBuilder("strongbox_notes")
    for k in range(notes):
        x = -W_ * 0.3 + (k % 5) * W_ * 0.15; y = -D_ * 0.18 + (k // 5) * D_ * 0.32
        hh = rng.uniform(0.04, 0.07) * s
        ct.box((x, y, H_ - 0.09 * s + hh / 2), (0.13 * s, 0.07 * s, hh), _jit("#b8c4a0", 0.06, rng), rz=rng.uniform(-6, 6))
        ct.box((x, y, H_ - 0.09 * s + hh / 2), (0.03 * s, 0.072 * s, hh + 0.002), "#e8dcc0", rz=0)
    n_ob = ct.done(_attr_mat(rough=0.85, bump=0.05, noise=0.06, scale=20), bevel=0.002)
    cn = MeshBuilder("strongbox_coins")
    for k in range(coins):
        a_ = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0, 1) ** 0.5
        x = W_ * 0.28 * rr * math.cos(a_); y = D_ * 0.22 * rr * math.sin(a_)
        z = H_ - 0.03 * s + (1 - rr) * 0.07 * s + rng.uniform(0, 0.015)
        gc = _jit(gold, 0.08, rng)      # round 3: bigger modelled coins, a disc with a raised face
        bm_last = list(cn.cyl((x, y, z), 0.024 * s, 0.006 * s, gc, seg=18)) + list(cn.cyl((x, y, z + 0.0016 * s), 0.017 * s, 0.006 * s, gc, seg=18))
        Rm = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0)).to_matrix()
        c0 = Vector((x, y, z))
        for v in bm_last: v.co = Rm @ (v.co - c0) + c0
    c_ob = cn.done(_attr_mat(rough=0.28, bump=0.05, noise=0.05, metal=1.0, scale=40), bevel=0.0015)
    b_ob = mb.done(_attr_mat(rough=0.45, bump=0.18, noise=0.12, metal=0.6, scale=6), bevel=0.006, segs=2)
    r_ob = rv.done(M("#9a9890", "metal"))
    l_ob = lp.done(M(gold, "gold"), bevel=0.002)
    # lid on a hinge at the back top edge
    lid = MeshBuilder("strongbox_lid")
    arc = [(D_ / 2 * math.cos(t), LH * math.sin(t)) for t in [k * math.pi / 12 for k in range(13)]]
    pts = [(y_, z_) for y_, z_ in arc]
    for (x0, x1, col) in ((-W_ / 2, W_ / 2, body),):
        a_ = [lid.bm.verts.new((x0, -y_ - D_ / 2, z_)) for y_, z_ in pts]
        b_ = [lid.bm.verts.new((x1, -y_ - D_ / 2, z_)) for y_, z_ in pts]
        for i in range(len(pts) - 1):
            lid.bm.faces.new((a_[i], a_[i + 1], b_[i + 1], b_[i]))
        lid.bm.faces.new(a_[::-1]); lid.bm.faces.new(b_)
        lid._paint(a_ + b_, col)
    for x in (-W_ * 0.3, W_ * 0.3, -W_ / 2 + 0.02 * s, W_ / 2 - 0.02 * s):
        for i in range(12):
            t0, t1 = i * math.pi / 12, (i + 1) * math.pi / 12
            p0 = Vector((x, -D_ / 2 * math.cos(t0) - D_ / 2, LH * math.sin(t0))); p1 = Vector((x, -D_ / 2 * math.cos(t1) - D_ / 2, LH * math.sin(t1)))
            mid = (p0 + p1) / 2
            lid.box(mid * 1.0 + Vector((0, 0, 0.006)), (0.05 * s, (p1 - p0).length + 0.004, 0.012), iron, rx=math.degrees(math.atan2(p1.z - p0.z, p1.y - p0.y)))
    lo = lid.done(_attr_mat(rough=0.45, bump=0.18, noise=0.12, metal=0.6, scale=6), bevel=0.004)
    hinge = bpy.data.objects.new("strongbox_hinge", None); _link(hinge)
    hinge.location = (0, D_ / 2, H_)
    lo.parent = hinge; lo.location = (0, 0, 0)
    parts = [b_ob, r_ob, l_ob, n_ob, c_ob, hinge]
    g = group(parts, "strongbox"); g.location = at; g.rotation_euler = (0, 0, math.radians(rot))
    if open_t is not None:
        f0, f1 = fr(open_t), fr(open_t + open_dur)
        for f in range(max(1, f0 - 1), f1 + 8):
            u = (f - f0) / max(1, f1 - f0)
            ang = 0.0 if u <= 0 else -112 * (ease(min(1, u), "out") + (0.04 * math.sin((u - 1) * 18) * math.exp(-(u - 1) * 4) if u > 1 else 0))
            KEYS.vec(hinge, "rotation_euler", f, (math.radians(ang), 0, 0))
    return g


def interior_props(center, kinds, seed=1, ring=(1.5, 4.0), avoid=()):
    """sprinkle Kenney furniture-kit props around a room centre (bins, plants, side tables, coat stands, lamps ...)
    at random spots in a ring, skipping spots near `avoid` points. Returns the placed objects."""
    rng = random.Random(seed); out = []; center = Vector(center)
    for k in kinds:
        for _ in range(30):
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(*ring)
            p = center + Vector((math.cos(a) * r, math.sin(a) * r, 0))
            if all((p - Vector(q)).length > 1.0 for q in avoid): break
        o = kit_model(k, p, rot=rng.uniform(0, 360))
        if o: out.append(o)
        avoid = list(avoid) + [p]
    return out


class _Keys:
    """collects per-frame values and writes whole F-curves at once (much faster than keyframe_insert per frame)"""

    def __init__(self):
        self.d = {}

    def _put(self, idb, path, index, f, v, interp):
        k = (idb.as_pointer(), path, index)
        if k not in self.d: self.d[k] = (idb, path, index, {}, interp)
        self.d[k][3][f] = v

    def vec(self, idb, path, f, v, interp=1):
        for i, x in enumerate(v): self._put(idb, path, i, f, float(x), interp)

    def val(self, idb, path, f, v, interp=1):
        self._put(idb, path, -1, f, float(v), interp)

    def const(self, idb, path, f, v):
        self._put(idb, path, -1, f, float(v), 0)

    def flush(self):
        for (idb, path, index, fv, interp) in self.d.values():
            if idb.animation_data is None: idb.animation_data_create()
            if idb.animation_data.action is None:
                idb.animation_data.action = bpy.data.actions.new(idb.name + "_act")
            act = idb.animation_data.action
            idx = max(0, index)
            try:
                fc = act.fcurve_ensure_for_datablock(idb, path, index=idx)
            except AttributeError:
                fc = act.fcurves.find(path, index=idx) or act.fcurves.new(path, index=idx)
            items = sorted(fv.items())
            old = [(int(k.co[0]), k.co[1]) for k in fc.keyframe_points]
            if old:
                merged = dict(old); merged.update(items); items = sorted(merged.items())
                fc.keyframe_points.clear()
            n = len(items)
            fc.keyframe_points.add(n)
            co = [x for f, v in items for x in (f, v)]
            fc.keyframe_points.foreach_set("co", co)
            cuts = self.cuts.get(idb.as_pointer(), set()) if hasattr(self, "cuts") else set()
            fc.keyframe_points.foreach_set("interpolation", [0 if (interp == 0 or f in cuts) else 1 for f, v in items])
            fc.update()
        self.d = {}


KEYS = _Keys()
KEYS.cuts = {}

# ------------------------------------------------------------------ characters (flat 2D cut-outs in 3D)

_CAST = None


def _cast():
    global _CAST
    if _CAST is None:
        _CAST = json.load(open(os.path.join(STORY, "cast", "meta.json"), encoding="utf-8"))
    return _CAST


def _img(path):
    if path not in _IMGS:
        im = bpy.data.images.load(path, check_existing=True); im.alpha_mode = "STRAIGHT"; _IMGS[path] = im
    return _IMGS[path]


def _box_blur(x, r, axis):
    import numpy as np
    x = np.swapaxes(x, 0, axis)
    p = np.concatenate([np.repeat(x[:1], r + 1, 0), x, np.repeat(x[-1:], r, 0)], 0)
    c = np.cumsum(p, 0)
    return np.swapaxes((c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1), 0, axis)


def _blur(x, r):
    for axis in (0, 1):
        x = _box_blur(_box_blur(x, r, axis), r, axis)
    return x


def _shaded_img(path, part):
    """v2: the flat cut-out with the reference's subtle 3D shading painted in (numpy, once per part):
    a soft inner shadow along the edges, light from the upper left (a highlight band on hats, a pillowy bean body),
    a slightly darker bottom and a thin light rim on the far edge. Black ink and the white face stay untouched."""
    key = "shade|" + path
    if key in _IMGS: return _IMGS[key]
    import numpy as np
    src = _img(path)
    w, h = src.size
    a = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    rgb, al = a[..., :3], a[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    mask = (al > 0.5) & (mx > 0.11)                     # not transparent, not the black ink
    if part == "head":
        mask &= ~((mn > 0.78) & (mx - mn < 0.1))        # the white head stays flat white, like the reference
    if mask.sum() < 64:
        _IMGS[key] = src; return src
    Mf = mask.astype(np.float32)
    r = max(2, int(min(w, h) * 0.05))
    B = _blur(Mf, r)
    s = max(1, r // 2)
    Ba = np.roll(B, (-s, s), axis=(0, 1)); Bb = np.roll(B, (s, -s), axis=(0, 1))     # rows run bottom to top
    emb = np.clip((Bb - Ba) * 1.6, -1, 1)               # > 0 on edges facing the light (upper left), < 0 on the far side
    ys = np.where(mask.any(1))[0]; y0, y1 = ys.min(), ys.max()
    g = np.clip((np.arange(h, dtype=np.float32)[:, None] - y0) / max(1, y1 - y0), 0, 1)
    k = (0.86 + 0.16 * g) * (1 - 0.30 * (1 - B)) * (1 + 0.40 * np.minimum(emb, 0))
    rt = max(1, r // 4); Bt = _blur(Mf, rt)
    rim = np.clip((0.8 - Bt) * 3, 0, 1) * np.clip((np.roll(Bt, (-rt, rt), axis=(0, 1)) - np.roll(Bt, (rt, -rt), axis=(0, 1))) * 4, 0, 1)
    hi = np.clip(np.maximum(emb, 0) * 0.5 + rim * 0.3, 0, 0.8)
    out = 1 - (1 - rgb * k[..., None]) * (1 - hi[..., None])
    rgb2 = np.where(mask[..., None], np.clip(out, 0, 1), rgb)
    im = bpy.data.images.new("shaded_" + os.path.basename(os.path.dirname(path)) + "_" + os.path.basename(path), w, h, alpha=True)
    im.pixels.foreach_set(np.concatenate([rgb2, al[..., None]], -1).astype(np.float32).ravel())
    im.alpha_mode = "STRAIGHT"
    try: im.pack()
    except Exception: pass
    _IMGS[key] = im
    return im


def _toon_img(path, part):
    """round 3: matte two-band toon shading for the cut-outs (the format's bodies): the flat colour, plus one shadow band
    along the silhouette edge away from the light (lower right), tinted violet. No highlight, no rim, no gradient, so
    nothing reads glossy. Black ink and the white face stay untouched."""
    key = "toon|" + path
    if key in _IMGS: return _IMGS[key]
    import numpy as np
    src = _img(path)
    w, h = src.size
    a = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    rgb, al = a[..., :3], a[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sil = al > 0.5
    mask = sil & (mx > 0.11)
    if part == "head":
        mask &= ~((mn > 0.78) & (mx - mn < 0.1))
    if mask.sum() < 64:
        _IMGS[key] = src; return src
    s = max(2, int(min(w, h) * 0.13))
    lr = np.roll(sil.astype(np.float32), (s, -s), axis=(0, 1))      # rows run bottom to top: the pixel s lower and s to the right
    band = (mask & (lr < 0.5)).astype(np.float32)
    band = np.clip(_blur(band, 1) * 1.15, 0, 1)
    tint = np.array([0.74, 0.71, 0.88], np.float32)
    out = rgb * (1 - band[..., None] * (1 - tint))
    lum = (out @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]     # push 3: costumes 25% less saturated, a touch darker
    out = (lum + (out - lum) * 0.75) * 0.95
    rgb2 = np.where(mask[..., None], np.clip(out, 0, 1), rgb)
    im = bpy.data.images.new("toon_" + os.path.basename(os.path.dirname(path)) + "_" + os.path.basename(path), w, h, alpha=True)
    im.pixels.foreach_set(np.concatenate([rgb2, al[..., None]], -1).astype(np.float32).ravel())
    im.alpha_mode = "STRAIGHT"
    try: im.pack()
    except Exception: pass
    _IMGS[key] = im
    return im


_BLOB = None


def _blob_mat():
    """a soft dark ellipse under each character's feet (the contact shadow the reference has even when the sun is high)"""
    global _BLOB
    if _BLOB is not None: return _BLOB
    m = bpy.data.materials.new("contact_shadow"); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.02, 0.014, 0.01, 1); b.inputs["Roughness"].default_value = 1.0
    _try(b.inputs["Specular IOR Level"], "default_value", 0.0)
    uv = N.new("ShaderNodeUVMap")
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0)
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    L.new(uv.outputs["UV"], sub.inputs[0]); L.new(sub.outputs[0], ln.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.5
    mr.inputs["To Min"].default_value = 0.62; mr.inputs["To Max"].default_value = 0.0
    L.new(ln.outputs["Value"], mr.inputs["Value"]); L.new(mr.outputs["Result"], b.inputs["Alpha"])
    _try(m, "surface_render_method", "DITHERED"); m.use_backface_culling = False
    _BLOB = m
    return m


def _blob(name, k):
    bm = bmesh.new()
    vs = [bm.verts.new((x * 0.34, y * 0.2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs); uvl = bm.loops.layers.uv.new("UVMap")
    for loop, co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): loop[uvl].uv = co
    me = bpy.data.meshes.new(name + "_contact"); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name + "_contact", me)); ob.data.materials.append(_blob_mat())
    ob.visible_shadow = False
    return ob


def _cutout_mat(path, flat=0.8):
    key = "cut|" + path
    if key in _MATS: return _MATS[key]
    m = bpy.data.materials.new(os.path.basename(path)); _MATS[key] = m
    m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]
    part = os.path.basename(path)[:-4]
    t = N.new("ShaderNodeTexImage"); t.interpolation = "Linear"; t.extension = "CLIP"
    t.image = ((_toon_img if OPTS["toon"] else _shaded_img)(path, part)) if (OPTS["shade"] and part in ("body", "head")) else _img(path)
    L.new(t.outputs["Color"], b.inputs["Base Color"]); L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    L.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = flat
    b.inputs["Roughness"].default_value = 1.0; _try(b.inputs["Specular IOR Level"], "default_value", 0.0)
    _try(m, "surface_render_method", "DITHERED"); _try(m, "use_transparent_shadow", True)
    _try(m, "blend_method", "CLIP"); _try(m, "shadow_method", "CLIP")
    m.use_backface_culling = False
    return m


def _cutout(path, wh, pivot, name):
    """a vertical plane (XZ, facing -Y) showing a PNG; wh and pivot in metres, pivot measured from the image's top-left"""
    w, h = wh; px, py = pivot
    bm = bmesh.new()
    vs = [bm.verts.new((-px, 0, py - h)), bm.verts.new((w - px, 0, py - h)), bm.verts.new((w - px, 0, py)), bm.verts.new((-px, 0, py))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): loop[uv].uv = co
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _link(bpy.data.objects.new(name, me))
    ob.data.materials.append(_cutout_mat(path))
    ob.visible_shadow = True
    return ob


class Char:
    """one flat character standing in the 3D set, always turned to the camera.
    at = ground point, face = 1 (looks right on screen) or -1 (left), scale = overall size (1.0 = 1.6 m tall)."""

    def __init__(self, name, at, face=1, scale=1.0, expr="neutral", shadow=True):
        meta = _cast()
        if name not in meta["chars"]:
            raise KeyError(f"no character '{name}' in story/cast.json (have: {sorted(meta['chars'])[:12]})")
        cm = meta["chars"][name]; self.name = name
        d = os.path.join(STORY, "cast", name)
        k = scale * cm.get("height", 1.0); self.k = k
        self.root = bpy.data.objects.new(f"char_{name}", None); _link(self.root)
        self.root.location = at; self.root.scale = (k, k, k)
        self.face0 = face
        # LOCKED_TRACK drops a negative scale on the root, so the mirror (face=-1) lives on a child empty no constraint touches
        self.flip = bpy.data.objects.new(f"flip_{name}", None); _link(self.flip)
        self.flip.parent = self.root; self.flip.scale = (face, 1, 1)
        con = self.root.constraints.new("LOCKED_TRACK"); con.target = bpy.context.scene.camera
        con.track_axis = "TRACK_NEGATIVE_Y"; con.lock_axis = "LOCK_Z"
        LEG, ARM = meta["leg"], meta["arm"]; BW, BH = meta["body"]; HD = meta["head_d"]
        self.hip = LEG
        self.body_z = LEG - 0.04
        self.shoulder_z = self.body_z + BH - 0.15
        self.head_z = self.body_z + BH - 0.03 + HD * 0.42
        P = lambda part, img: _cutout(os.path.join(d, img), (cm[part]["w"], cm[part]["h"]), cm[part]["pivot"], f"{name}_{img[:-4]}")
        self.leg_l = P("leg_l", "leg_l.png"); self.leg_r = P("leg_r", "leg_r.png")
        self.body = P("body", "body.png")
        self.arm_l = P("arm", "arm.png"); self.arm_r = P("arm", "arm.png")
        self.head = P("head", "head.png")
        self.faces = {}
        for fn in sorted(os.listdir(d)):
            if fn.startswith("face_"):
                _, e, mo = fn[:-4].split("_")
                self.faces[(e, int(mo))] = P("head", fn)
        self.parts = [self.leg_l, self.leg_r, self.body, self.arm_l, self.arm_r, self.head] + list(self.faces.values())
        for o in self.parts: o.parent = self.flip
        for f in self.faces.values():
            f.parent = self.head; f.location = (0, -0.006, 0)
        self.blob = None
        if shadow:              # v2: a soft contact shadow on the ground under the feet
            self.blob = _blob(f"char_{name}", k); self.blob.parent = self.root; self.blob.location = (0, 0.02, 0.045 / k)
        # base positions (root space; -y is toward the camera)
        self.base = {self.leg_l: Vector((-0.07, 0.006, LEG)), self.leg_r: Vector((0.07, 0.004, LEG)),
                     self.body: Vector((0, 0.0, self.body_z)),
                     self.arm_l: Vector((-(BW / 2 - 0.035), -0.004, self.shoulder_z)), self.arm_r: Vector((BW / 2 - 0.035, -0.006, self.shoulder_z)),
                     self.head: Vector((0, -0.010, self.head_z))}
        self.moves = []        # (t0, t1, a, b, walk, kind)
        self.facing = [(0.0, face)]
        self.exprs = [(0.0, expr)]
        self.talks = []        # (t0, t1)
        self.gestures = []     # (t0, t1, kind)
        self.tilts = []        # (t0, t1, deg)
        self.vis = []          # (t, visible)
        self.gags = []
        self.marches = []
        self.bounces = []
        self.phase = (shash(name) % 628) / 100.0
        self.hz = 1.3
        self.pos0 = Vector(at)
        self.seed = shash(name) & 0xff
        _CHARS.append(self)

    # --- verbs (all times in seconds) ---
    def walk(self, t0, t1, to, face=None, phase=None, hz=1.3):
        """walk to a ground point between t0 and t1 (legs and arms swing). A walk covers about 1.2 m a second.
        phase: give marching soldiers the same phase (0) so they step together; leave None for a natural random step."""
        if face is not None: self.facing.append((t0, face))
        self.moves.append((t0, t1, None, Vector(to), True, "linear", hz, phase)); return self

    def march(self, t0, t1, phase=0.0, hz=1.3):
        """step on the spot (legs swing, no travel): marching in place, stomping, waiting impatiently"""
        self.marches.append((t0, t1, phase, hz)); return self

    def bounce(self, t0, t1, amp=0.08, hz=2.6, axis=2, grow=0.0, steps=False):
        """an extra shake added to the position (axis 2 = up/down, 0 = sideways): standing on a bouncing bridge, a boat, a shaking floor.
        grow > 0 makes it get bigger over time (amp * (1 + grow * s)). steps=True dips on every footfall of an in-step walk
        (walk/march phase 0): use the same numbers in prop_bounce() on the floor so feet and floor move together."""
        self.bounces.append((t0, t1, amp, hz, axis, grow, steps)); return self

    def move(self, t0, t1, to, kind="inout"):
        """slide to a point without walking (carried, falling, floating, sitting down)"""
        self.moves.append((t0, t1, None, Vector(to), False, kind, None, None)); return self

    def turn(self, t, face):
        self.facing.append((t, face)); return self

    def expr(self, t, name):
        """swap the face at time t: neutral happy grin smug angry shocked worried sad laugh sleep determined"""
        self.exprs.append((t, name)); return self

    def say(self, t0, t1):
        """mouth flaps on the spoken words between t0 and t1 (use T.line(i) for a quoted line)"""
        self.talks.append((t0, t1)); return self

    def gesture(self, t0, t1, kind):
        """arm pose between t0 and t1: point, raise, wave, shrug, hips, hold, scratch, fist, facepalm, reach, salute, cover"""
        self.gestures.append((t0, t1, kind)); return self

    def tilt(self, t0, t1, deg):
        """lean the whole body (deg > 0 leans back, < 0 forward) between t0 and t1"""
        self.tilts.append((t0, t1, deg)); return self

    def hide(self, t):
        self.vis.append((t, False)); return self

    def show(self, t):
        self.vis.append((t, True)); return self

    def gag(self, t0, t1, kind):
        """a cartoon effect by the head: steam, sweat, question, exclaim, zzz, stars, sparkle, heart, notes (music), cross (anger mark)"""
        self.gags.append((t0, t1, kind)); return self

    # --- evaluation ---
    def _pos(self, t):
        """position at time t, whether walking, and the step rhythm (hz, phase) of the walk in progress"""
        p = self.pos0.copy(); walking = False; rhythm = (self.hz, self.phase)
        for (t0, t1, a, b, wk, kind, hz, ph) in sorted(self.moves, key=lambda m: m[0]):
            if t < t0: break
            start = p.copy()
            if t >= t1: p = b.copy(); continue
            s = (t - t0) / max(1e-3, t1 - t0)
            p = start.lerp(b, ease(s, "linear" if wk else kind)); walking = wk
            if wk: rhythm = (hz or self.hz, self.phase if ph is None else ph)
            break
        return p, walking, rhythm

    def _at(self, lst, t, default):
        v = default
        for tt, x in sorted(lst, key=lambda e: e[0]):
            if tt <= t + 1e-6: v = x
        return v

    def _arms(self, t, idle):
        """returns (left, right) arm angles in degrees: 0 = hanging down, 90 = straight out to the side, 180 = up"""
        aL, aR = 8 + idle * 4, 8 - idle * 4
        for (t0, t1, kind) in self.gestures:
            if t0 - 0.2 <= t <= t1 + 0.2:
                w = min(1.0, (t - (t0 - 0.2)) / 0.2, ((t1 + 0.2) - t) / 0.2)
                w = ease(w)
                ph = (t - t0)
                gL, gR = {
                    "point": (10, 95), "raise": (155, 155), "wave": (10, 150 + 20 * math.sin(ph * 12)), "shrug": (60, 60),
                    "hips": (150 - 120, 30), "hold": (40, 55), "scratch": (10, 165), "fist": (10, 140 + 12 * math.sin(ph * 14)),
                    "facepalm": (10, 170), "reach": (10, 75), "salute": (10, 150), "cover": (165, 165)}.get(kind, (aL, aR))
                aL, aR = aL + (gL - aL) * w, aR + (gR - aR) * w
        return aL, aR

    def _visible(self, t):
        ev = sorted(self.vis)
        v = not (ev and ev[0][1] is True and ev[0][0] > 0)
        for tt, x in ev:
            if tt <= t + 1e-6: v = x
        return v

    def _active_frames(self):
        """frames where a shot looks at this character's set (characters elsewhere are not baked: faster)"""
        fs = set()
        end = bpy.context.scene.frame_end
        for sh in _SHOTS:       # v2: +-8 frames so the dissolve handles (rendered from both shots) have the character too
            if min((tg - self.pos0).length for tg in sh.targets()) < 90:
                fs.update(range(max(1, fr(sh.t0) - 8), min(end + 2, fr(sh.t1) + 9)))
        return sorted(fs)

    def bake(self):
        face_now = "unset"
        K = KEYS
        frames = self._active_frames()
        for f in frames:
            t = (f - 1) / FPS
            p, walking, (whz, wph) = self._pos(t)
            face = self._at(self.facing, t, self.face0)
            k = self.k
            ph = t * whz * 2 * math.pi + wph
            for (m0, m1, mph, mhz) in self.marches:
                if m0 <= t < m1:
                    walking = True; ph = t * mhz * 2 * math.pi + mph
            idle = math.sin(t * 1.7 + self.seed)
            extra = Vector((0, 0, 0))
            for (b0, b1, amp, bhz, axis, grow, steps) in self.bounces:
                extra[axis] += bounce_value(t, b0, b1, amp, bhz, grow, steps)
            bob = 0.035 * abs(math.sin(ph)) if walking else 0.008 * math.sin(t * 2.2 + self.seed)
            loc = p + Vector((0, 0, bob * k)) + extra
            K.vec(self.root, "location", f, loc)
            K.vec(self.root, "scale", f, (k, k, k)); K.vec(self.flip, "scale", f, (face, 1, 1))
            tilt = 0.0
            for (t0, t1, deg) in self.tilts:
                if t0 - 0.2 <= t <= t1 + 0.2:
                    tilt = deg * ease(min(1.0, (t - (t0 - 0.2)) / 0.25, ((t1 + 0.2) - t) / 0.25))
            sway = (3.0 * math.sin(ph) if walking else 1.2 * idle)
            sw = 26 * math.sin(ph) if walking else 0.0
            rot = math.radians(-tilt + sway * 0.4)
            c, sn = math.cos(rot), math.sin(rot)

            def around_hip(v):
                dz = v.z - self.hip
                return Vector((v.x * c + dz * sn, v.y, self.hip + (-v.x * sn + dz * c)))
            K.vec(self.leg_l, "location", f, self.base[self.leg_l]); K.vec(self.leg_l, "rotation_euler", f, (0, math.radians(sw), 0))
            K.vec(self.leg_r, "location", f, self.base[self.leg_r]); K.vec(self.leg_r, "rotation_euler", f, (0, math.radians(-sw), 0))
            K.vec(self.body, "location", f, around_hip(self.base[self.body])); K.vec(self.body, "rotation_euler", f, (0, rot, 0))
            aL, aR = self._arms(t, idle)
            if walking and not any(g0 - 0.2 <= t <= g1 + 0.2 for (g0, g1, _) in self.gestures):
                aL, aR = 12 + 22 * math.sin(ph), 12 - 22 * math.sin(ph)
            K.vec(self.arm_l, "location", f, around_hip(self.base[self.arm_l])); K.vec(self.arm_l, "rotation_euler", f, (0, math.radians(aL) + rot, 0))
            K.vec(self.arm_r, "location", f, around_hip(self.base[self.arm_r])); K.vec(self.arm_r, "rotation_euler", f, (0, -math.radians(aR) + rot, 0))
            hb = self.base[self.head].copy(); hb.z += 0.006 * math.sin(t * 2.2 + self.seed + 1)
            hrot = rot + math.radians(2.5 * math.sin(t * 1.3 + self.seed))
            K.vec(self.head, "location", f, around_hip(hb)); K.vec(self.head, "rotation_euler", f, (0, hrot, 0))
            # face: expression + mouth (sparse visibility keys)
            e = self._at(self.exprs, t, "neutral")
            mo = 0
            for (t0, t1) in self.talks:
                if t0 <= t < t1:
                    for w in T.words_in(t0 - 0.01, t1):
                        if w["s"] <= t < w["e"]:
                            mo = 1 if int((t - w["s"]) * 9) % 2 == 0 else 0
            if (e, mo) not in self.faces: mo = 0
            if (e, 0) not in self.faces: e = "neutral"
            cur = (e, mo) if self._visible(t) else None
            if cur != face_now:
                for key, ob in self.faces.items():
                    K.const(ob, "hide_render", f, key != cur)
                face_now = cur
        if not frames:
            for key, ob in self.faces.items():
                K.const(ob, "hide_render", 1, key != (self._at(self.exprs, 0, "neutral"), 0))
        # hide/show the whole character
        body = [self.leg_l, self.leg_r, self.body, self.arm_l, self.arm_r, self.head] + ([self.blob] if self.blob else [])
        ev = sorted(self.vis)
        if ev:
            for o in body: K.const(o, "hide_render", 1, not self._visible(0.0))   # the first key sets the state before it too
            for (t, v) in ev:
                for o in body: K.const(o, "hide_render", fr(t), not v)
        self._bake_gags()

    def _bake_gags(self):
        meta = _cast()
        for i, (t0, t1, kind) in enumerate(self.gags):
            g = meta["gags"].get(kind)
            if not g: print("unknown gag", kind); continue
            path = os.path.join(STORY, "cast", "gags", kind + ".png")
            pos = {"steam": (0.32, -0.03, self.head_z + 0.18), "sweat": (0.3, -0.03, self.head_z + 0.12), "question": (0.0, -0.03, self.head_z + 0.62),
                   "exclaim": (0.05, -0.03, self.head_z + 0.62), "zzz": (0.25, -0.03, self.head_z + 0.35), "stars": (0.0, -0.03, self.head_z + 0.4),
                   "sparkle": (0.35, -0.03, self.head_z + 0.3), "heart": (0.3, -0.03, self.head_z + 0.45),
                   "notes": (0.38, -0.03, self.head_z + 0.3), "cross": (0.3, -0.03, self.head_z + 0.4)}[kind]
            obs = []
            sides = (1, -1) if kind == "steam" else (1,)
            for s in sides:
                ob = _cutout(path, (g["w"], g["h"]), (g["w"] / 2 if kind != "steam" else 0.05, g["h"] / 2), f"{self.name}_gag_{kind}_{i}")
                ob.parent = self.flip; ob.location = (pos[0] * s, pos[1] - 0.01, pos[2]); ob.scale = (s, 1, 1)
                obs.append(ob)
            for ob in obs:
                KEYS.const(ob, "hide_render", 1, True); KEYS.const(ob, "hide_render", fr(t0), False); KEYS.const(ob, "hide_render", fr(t1), True)
                base = ob.location.copy(); bs = ob.scale.copy()
                for f in range(fr(t0), fr(t1) + 1):
                    tt = (f - fr(t0)) / FPS
                    pul = 1 + 0.12 * math.sin(tt * 14) if kind in ("steam", "exclaim", "stars", "cross") else 1.0
                    KEYS.vec(ob, "location", f, base + Vector((0, 0, 0.03 * math.sin(tt * 6))))
                    KEYS.vec(ob, "scale", f, (bs.x * pul, bs.y, bs.z * pul))


def char(name, at, face=1, scale=1.0, expr="neutral", shadow=True):
    return Char(name, at, face, scale, expr, shadow)


# ------------------------------------------------------------------ camera
# Two ways to write a shot:
#   shot(...)  the v1 call (start/end pairs, eased). Still works exactly as before; its edits are hard cuts.
#   Cam(...)   the v2 camera measured on three top Shorts in the format: a framing preset
#              plus beats (push, pull, arc, orbit, crane, track, whip, follow ...) with bell-curve speeds, an always-on
#              creep, thin-lens depth of field from a wanted background blur, and 8-frame dissolves into the next shot.
# Every default below is a named constant with the study's number next to it, so a scene can override any of them.

SENSOR_MM = 24.0          # vertical sensor (sensor_fit VERTICAL)
PX_PER_MM = 1920 / SENSOR_MM   # 80 px per mm of sensor at 1080x1920
LENS = 14                 # study: 14 mm is the most used lens; stay under LENS_MAX, constant inside a shot (pushes are dollies)
LENS_MAX = 20
LENS_FOR = {"macro": 18, "cu": 17, "mcu": 16, "medium": 15, "full": 14, "wide": 14, "set": 12, "top": 12}
#           study: CUs and exterior eye-level wides 16-18 mm, mediums 14-16, interiors and top-downs 11-13
DIST_FOR = {"macro": 0.45, "cu": 0.9, "mcu": 1.3, "medium": 2.0, "full": 2.6, "wide": 4.2, "set": 12.0}
#           study: CU 0.6-1.2 m, full-body medium 1.6-2.5 m, wide on a character 3.5-5 m, set wides 8-30 m
BLUR_FOR = {"macro": 46, "cu": 36, "mcu": 28, "medium": 17, "full": 12, "wide": 7, "set": 0, "top": 0}
#           background blur in px (1920 tall) a few metres behind the subject: the format blurs close shots hard, wides barely
BLUR_BY_DIST = [(0.45, 46), (0.9, 36), (1.3, 28), (2.0, 17), (2.6, 12), (4.2, 7), (8.0, 3), (12.0, 0)]
#           the same numbers by camera distance: blur=None follows the distance frame by frame (a push gets blurrier)
HEIGHT_FOR = {"low": (0.55, -15.0), "chest": (0.80, -7.0), "eye": (0.80, 3.0), "high": (0.50, 28.0), "top": (0.30, 72.0)}
#           (aim height as a share of the character's height, camera pitch in degrees, + = above looking down)
#           study for a 1.7 m character: low 0.3-0.6 m looking up 10-20 deg (20% of shots), chest 0.9-1.1 m looking up
#           5-10 (15%), eye 1.25-1.45 m level to 5 down (25%), high 2-3 m looking down 20-35 (25%), top-down 60-90 (15%)
SCREEN = (0.5, 0.45)      # where the aim point sits in frame (x, y from top-left); study: character x 0.4-0.6, head 0.35-0.50
SHOT_LEN = 3.0            # median shot 3.0 s (2.2-4.3), plus one 7-11 s oner per video
BEAT = 1.4                # median beat 1.4 s (0.9-1.9); 1-3 beats a shot (mean 2), 5-6 in the oner
BEAT_OVERLAP = 0.85       # the next beat starts when 85% of the last has passed: valleys stay ~0.17x the peak, never parks
BELL_SIGMA = 0.31         # bell-curve speed; at a beat's ends the speed is ~0.27x its peak (study 0.25-0.30)
PUSH = 0.45               # push beat: distance / 1.45, peak ~40%/s on a 1.4 s beat (study: gentle push 25-50%/s)
PULL = 0.40               # pull beat: distance x 1.40 (study 25-65%/s, typical 33)
ORBIT_DEG = 11            # orbit beat, peak ~10 deg/s (study 8-16); big orbit 90-180 deg over 5-8 s once a video
ARC_DEG = 16              # arc / pan beat, peak ~15 deg/s (study 7-24)
CRANE_DEG = 13            # crane / tilt beat, peak ~12 deg/s (study 6-21; reveal swings 35-95 deg)
CREEP = 0.07              # always-on creep, 7%/s push unless the shot says otherwise (study 5-12%/s)
HOOK_PUSH = 1.3           # hook push: distance / 2.3 in the first 0.7 s (study 150-350%/s over 0.5-0.8 s)
HOOK_DUR = 0.7
WHIP_DEG = 90             # whip pan (study: 3-6 frames above 100 deg/s); the hidden cut sits in its middle
WHIP_FRAMES = 12          # whole whip; 6 frames before the cut, 6 after
WHIP_TAIL = 0.4           # the next shot lands with a 0.3-0.5 s whip tail
DISSOLVE = 8              # cross-dissolve frames (study: 8; 10-12 on calm moments), both shots keep moving
DISSOLVE_CALM = 11
SHAKE_DEG = 2.5           # impact shake only on hits: +-1.5-4 deg, alternating every frame (study)
SHAKE_FRAMES = 20         # ~20-frame decay, 1-2 bursts a video
FG_DIST = 0.6             # foreground objects 0.3-1.0 m from the lens in ~20% of shots
PASS = os.environ.get("STUDIO_PASS", "main")    # "handles" = the second render pass for dissolves (kit/render.py --handles)
EDIT = {}                 # filled by finalize(): dissolves, cuts, handle frames (also written to story/edit.json)


def orbit_pos(target, yaw, pitch, dist):
    """camera position around a target: yaw 0 = camera south of the target (-Y) looking north, 90 = east; pitch up in degrees"""
    y, p = math.radians(yaw), math.radians(pitch)
    return Vector(target) + dist * Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))


def _phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


_SNAP_R, _SNAP_D = 0.06, 0.35
_SNAP_K = _SNAP_R * _SNAP_D / (_SNAP_R + _SNAP_D)


def _prog(shape, u):
    """progress of one beat at u = (t - start) / length. bell: smooth both ways, slow ends (never fully parks).
    snap: 2-frame ramp to full speed, then a long settle. build: speeds up into the end (carries through a cut).
    linear: constant speed. ease: smoothstep, parks at both ends. whip: a fast symmetric ease (centre = top speed)."""
    if shape == "bell":
        return _phi((u - 0.5) / BELL_SIGMA)
    if shape == "snap":
        if u <= 0: return 0.0
        tot = _SNAP_D - _SNAP_K
        return (_SNAP_D * (1 - math.exp(-u / _SNAP_D)) - _SNAP_K * (1 - math.exp(-u / _SNAP_K))) / tot
    if shape == "build":
        if u <= 0: return 0.0
        return u ** 2.2 if u <= 1 else 1 + 2.2 * (u - 1)
    if shape == "linear":
        return u
    if shape in ("ease", "whip"):
        u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
    if shape == "tail":
        u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3
    raise ValueError(f"unknown beat shape '{shape}' (bell, snap, build, linear, ease, whip)")


def blur_auto(d):
    """background blur (px) for a camera `d` metres from its subject, interpolated in BLUR_BY_DIST"""
    pts = BLUR_BY_DIST
    if d <= pts[0][0]: return pts[0][1]
    for (d0, b0), (d1, b1) in zip(pts, pts[1:]):
        if d <= d1: return b0 + (b1 - b0) * (d - d0) / (d1 - d0)
    return pts[-1][1]


def fstop_for(blur_px, lens, focus_m, behind_m):
    """thin lens: the f-stop that blurs a thing `behind_m` metres behind the focus point by `blur_px` (1920-tall frame).
    blur_px = 80 * L^2 / (N * (s - L)) * |D - s| / D  (L, s, D in mm; 80 px per mm = 1920 / 24)"""
    if not blur_px or blur_px <= 0: return 16.0
    L = float(lens); s = max(focus_m * 1000.0, L * 2); D = s + behind_m * 1000.0
    return max(0.2, min(22.0, PX_PER_MM * L * L * (D - s) / (blur_px * (s - L) * D)))


class _ShotBase:
    def __getitem__(self, k):            # v1 code reads shots like dicts (s["t0"])
        return getattr(self, k)

    def targets(self):
        return [self.target]


class _OldShot(_ShotBase):
    """a v1 shot(...): start/end pairs, eased, hard cut out of it by default"""

    def __init__(self, d):
        self.__dict__.update(d)

    def values(self, f, f0, f1):
        u = min(1.0, max(0.0, (f - f0) / max(1, f1 - f0 - 1)))
        e = ease(u, self.kind)
        tg = self.target.lerp(self.target_b, e)
        yaw = lerp(*self.yaw, e); pitch = lerp(*self.pitch, e); dist = lerp(*self.dist, e); lens = lerp(*self.lens, e)
        if self.whip and f >= f1 - 5:
            yaw += (f - (f1 - 5)) ** 2 * 3.0
        pos = orbit_pos(tg, yaw, pitch, dist)
        if self.shake:
            tt = f / FPS
            pos += Vector((math.sin(tt * 37.3 + 1), math.sin(tt * 31.1 + 2), math.sin(tt * 43.7 + 3))) * self.shake
        R = (tg - pos).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(self.roll), 3, "Z")
        fp = Vector(self.focus) if self.focus is not None else tg
        return pos, R, lens, max(0.2, (fp - pos).length), self.fstop

    def targets(self):
        return [self.target, self.target_b]


def shot(t0, t1, target, yaw=(0, 0), pitch=(8, 8), dist=(6, 5), lens=(30, 30), target_b=None, look="day", kind="inout",
         fstop=4.0, focus=None, shake=0.0, roll=0.0, whip_out=False, into="cut"):
    """v1: one camera shot from t0 to t1 (seconds). The camera orbits `target` (moving to target_b if given):
    yaw / pitch / dist / lens are (start, end) pairs, so every shot moves. look = the sky preset for this shot.
    fstop: lower = blurrier background (2.0 close-ups, 5.6 wide). shake: metres of handheld wobble.
    whip_out: a fast pan in the last 5 frames, blurred, into the next shot. into: how this shot starts ("cut" as in v1,
    or "dissolve" / "calm" for the v2 cross-dissolve)."""
    pair = lambda v: v if isinstance(v, (tuple, list)) and len(v) == 2 and not isinstance(v[0], (tuple, list)) else (v, v)
    s = _OldShot(dict(t0=t0, t1=t1, target=Vector(target), target_b=Vector(target_b) if target_b is not None else Vector(target),
                      yaw=pair(yaw), pitch=pair(pitch), dist=pair(dist), lens=pair(lens), look=look, kind=kind, fstop=fstop,
                      focus=focus, shake=shake, roll=roll, whip=whip_out, into=into, tail=0.0))
    _SHOTS.append(s)
    return s


_PARAMS = ("x", "y", "z", "yaw", "pitch", "logd", "pan", "tilt", "roll")


class Cam(_ShotBase):
    """v2: one camera shot from t0 to t1 (seconds), written the way the study measured the format's camera.

    at      a Char (aims at it: height preset decides where on the body) or a point (x, y, z)
    size    framing preset: macro, cu, mcu, medium, full, wide, set (sets distance, lens and background blur)
    height  low, chest, eye, high, top (camera height and pitch)
    yaw     where the camera stands around the aim point: 0 = south looking north, 90 = east looking west
    screen  where the aim point sits in frame (x, y from the top-left), default SCREEN
    dist / pitch / lens / z   override the presets (z = aim height in metres)
    blur    background blur in px (default: follows the camera distance, BLUR_BY_DIST); behind = how far behind the
            focus that blur is measured (m, default 2.5 x the camera distance)
    fstop   a fixed f-stop instead (overrides blur); focus = a Char (its face) or a point, default the aim point
    look    the light preset for this shot; into = how this shot starts: "dissolve" (8 frames), "calm" (11), "cut", or
            a number of frames. A whip() on the shot before makes this one land with a whip tail automatically.
    creep   always-on drift: "auto" (7%/s push), None, or a dict like dict(orbit=3) (per second, see creep())

    Beats run one after another (each starts when 85% of the last has passed) unless given at=. Chain them:
        Cam(9.4, 12.9, voigt, size="mcu", height="chest", yaw=-20).push().arc(-14)
    """

    def __init__(self, t0, t1, at, yaw=0.0, size="medium", height="eye", dist=None, pitch=None, lens=None, z=None,
                 screen=None, look="day", blur=None, behind=None, fstop=None, focus=None, roll=0.0, into="dissolve",
                 creep="auto", name=None):
        self.t0, self.t1 = float(t0), float(t1)
        self.look, self.into, self.tail, self.name = look, into, 0.0, name
        if size not in DIST_FOR and size != "top": raise ValueError(f"size must be one of {sorted(DIST_FOR)}")
        if height not in HEIGHT_FOR: raise ValueError(f"height must be one of {sorted(HEIGHT_FOR)}")
        self.size = size
        zf, pt = HEIGHT_FOR[height]
        if isinstance(at, Char):
            g = at._pos(self.t0)[0]
            tz = z if z is not None else g.z + zf * 1.6 * at.k
            target = Vector((g.x, g.y, tz))
            self.subject = at
        else:
            target = Vector(at) if len(at) == 3 else Vector((at[0], at[1], 0.0))
            if z is not None: target.z = z
            self.subject = None
        self.target = target
        d = dist if dist is not None else DIST_FOR.get(size, 12.0)
        self.lens = float(lens if lens is not None else LENS_FOR.get(size, LENS))
        if self.lens > LENS_MAX: print(f"NOTE: {self.lens:.0f} mm is longer than the study's {LENS_MAX} mm limit")
        sx, sy = screen if screen is not None else SCREEN
        pan = math.degrees(math.atan((sx - 0.5) * (SENSOR_MM * 1080 / 1920) / self.lens))
        tilt = math.degrees(math.atan((sy - 0.5) * SENSOR_MM / self.lens))
        self.base = dict(x=target.x, y=target.y, z=target.z, yaw=float(yaw), pitch=float(pitch if pitch is not None else pt),
                         logd=math.log(d), pan=pan, tilt=tilt, roll=float(roll))
        self.blur = blur                  # None = follow the camera distance (BLUR_BY_DIST)
        self.behind, self.fstop, self.focus = behind, fstop, focus
        self.beats, self.shakes = [], []
        self.creeps = {"logd": -math.log(1 + CREEP)} if creep == "auto" else {}
        if isinstance(creep, dict): self.creep(**creep)
        self.follow_c = None
        self._cursor = self.t0 - 0.1          # the first beat is already under way at the cut
        _SHOTS.append(self)

    # --- beats (amounts default to the study's typical beat; dur in seconds; shape bell / snap / build / linear / ease)
    def _beat(self, deltas, dur, at, shape):
        dur = float(dur or BEAT)
        a = self._cursor if at is None else float(at)
        self.beats.append((deltas, a, a + dur, shape))
        self._cursor = a + dur * BEAT_OVERLAP
        return self

    def push(self, amount=PUSH, dur=None, at=None, shape="bell"):
        """dolly in: the distance ends at distance / (1 + amount)"""
        return self._beat({"logd": -math.log(1 + amount)}, dur, at, shape)

    def pull(self, amount=PULL, dur=None, at=None, shape="bell"):
        """dolly out: the distance ends at distance * (1 + amount)"""
        return self._beat({"logd": math.log(1 + amount)}, dur, at, shape)

    def orbit(self, deg=ORBIT_DEG, dur=None, at=None, shape="bell"):
        """circle the aim point by deg (+ = counter-clockwise seen from above: the camera swings to its right)"""
        return self._beat({"yaw": deg}, dur, at, shape)

    def arc(self, deg=ARC_DEG, dur=None, at=None, shape="bell"):
        """a faster partial orbit (the study's arc/pan move)"""
        return self._beat({"yaw": deg}, dur, at, shape)

    def crane(self, deg=CRANE_DEG, rise=0.0, dur=None, at=None, shape="bell"):
        """swing the camera up (+) or down (-) around the aim point; rise also lifts the aim point (metres)"""
        return self._beat({"pitch": deg, "z": rise}, dur, at, shape)

    def rise(self, m, dur=None, at=None, shape="bell"):
        """pedestal: camera and aim point go up (+) or down (-) together"""
        return self._beat({"z": m}, dur, at, shape)

    def pan(self, deg=ARC_DEG, dur=None, at=None, shape="bell"):
        """turn the camera on the spot (+ = to the left)"""
        return self._beat({"pan": deg}, dur, at, shape)

    def tilt(self, deg, dur=None, at=None, shape="bell"):
        """tilt the camera on the spot (+ = up)"""
        return self._beat({"tilt": deg}, dur, at, shape)

    def track(self, m, dur=None, at=None, shape="bell"):
        """slide sideways with the aim point (+ = to screen right), like a camera on rails beside the action"""
        y = math.radians(self.base["yaw"])
        return self._beat({"x": m * math.cos(y), "y": m * math.sin(y)}, dur, at, shape)

    def fly(self, m, dur=None, at=None, shape="bell"):
        """move camera and aim point forward together (fly-through; study 130-570%/s)"""
        y = math.radians(self.base["yaw"])
        return self._beat({"x": -m * math.sin(y), "y": m * math.cos(y)}, dur, at, shape)

    def roll_to(self, deg, dur=None, at=None, shape="bell"):
        return self._beat({"roll": deg}, dur, at, shape)

    def move(self, dur=None, at=None, shape="bell", **deltas):
        """any mix in one beat: move(push=0.3, yaw=12, pitch=-5, z=0.2, pan=4)"""
        d = {}
        for k, v in deltas.items():
            if k == "push": d["logd"] = d.get("logd", 0) - math.log(1 + v)
            elif k == "pull": d["logd"] = d.get("logd", 0) + math.log(1 + v)
            elif k in _PARAMS: d[k] = d.get(k, 0) + v
            else: raise ValueError(f"move(): unknown '{k}'")
        return self._beat(d, dur, at, shape)

    def hook(self, amount=HOOK_PUSH, dur=HOOK_DUR):
        """the opening push of a video: fast at the cut, settling (study 150-350%/s in the first 0.5-0.8 s)"""
        return self._beat({"logd": -math.log(1 + amount)}, dur, self.t0 - 1.0 / FPS, "snap")

    def snap(self, **deltas):
        """a snap beat: full speed after two frames, then a long settle into the next creep (24% of the study's beats)"""
        dur = deltas.pop("dur", BEAT); at = deltas.pop("at", None)
        return self.move(dur=dur, at=at, shape="snap", **deltas)

    def whip(self, deg=WHIP_DEG, frames=WHIP_FRAMES, at=None):
        """whip pan out of this shot: the cut to the next shot hides in the middle of the blur, and the next shot lands
        with a WHIP_TAIL-second tail in the same direction. at = the whip's centre (default: this shot's end)."""
        c = float(at) if at is not None else self.t1
        self.beats.append(({"pan": deg}, c - frames / 2 / FPS, c + frames / 2 / FPS, "whip"))
        self.whip_deg = deg
        return self

    def creep(self, push=None, pull=None, orbit=None, crane=None, pan=None, tilt=None, rise=None, track=None):
        """replace the always-on drift (per second): push/pull as a share (0.07 = 7%/s), orbit/crane/pan/tilt in deg/s,
        rise/track in m/s"""
        self.creeps = {}
        if push: self.creeps["logd"] = -math.log(1 + push)
        if pull: self.creeps["logd"] = math.log(1 + pull)
        if orbit: self.creeps["yaw"] = orbit
        if crane: self.creeps["pitch"] = crane
        if pan: self.creeps["pan"] = pan
        if tilt: self.creeps["tilt"] = tilt
        if rise: self.creeps["z"] = rise
        if track:
            y = math.radians(self.base["yaw"]); self.creeps["x"] = track * math.cos(y); self.creeps["y"] = track * math.sin(y)
        return self

    def shake(self, at, deg=SHAKE_DEG, frames=SHAKE_FRAMES):
        """impact shake on a hit: the camera rolls +-deg, alternating every frame, dying out over `frames`"""
        self.shakes.append((float(at), deg, frames)); return self

    def follow(self, c, lag=0.25):
        """keep the aim point on a walking character (track alongside: give the shot a side-on yaw)"""
        g = c._pos(self.t0)[0]
        self.follow_c = (c, lag, Vector((self.base["x"], self.base["y"], 0)) - Vector((g.x, g.y, 0)))
        return self

    # --- evaluation
    def _raw(self, t):
        s = dict(self.base)
        if self.follow_c:
            c, lag, off = self.follow_c
            n = 5; acc = Vector((0, 0, 0))
            for i in range(n):
                acc += c._pos(t - lag * i / (n - 1))[0]
            acc /= n
            s["x"], s["y"] = acc.x + off.x, acc.y + off.y
        for (d, a, b, shape) in self.beats:
            p = _prog(shape, (t - a) / max(1e-4, b - a))
            for k, v in d.items(): s[k] += v * p
        for k, r in self.creeps.items():
            s[k] += r * (t - self.t0)
        if self.tail:
            s["pan"] -= self.tail * 0.5 * (1 - _prog("tail", (t - self.t0) / WHIP_TAIL))
        return s

    def state(self, t):
        """the camera parameters at time t. Outside the shot (dissolve handles) the motion carries on at the speed it had
        at the cut, so both pictures in a dissolve keep moving."""
        h = 1.0 / FPS
        if self.t0 <= t <= self.t1 or (self.tail and t < self.t0):
            return self._raw(t)
        e = self.t0 if t < self.t0 else self.t1
        s0, s1 = self._raw(e), self._raw(e + (h if t < self.t0 else -h))
        k = (t - e) / (h if t < self.t0 else -h)
        return {p: s0[p] + (s1[p] - s0[p]) * k for p in _PARAMS}

    def values(self, f, f0=None, f1=None):
        t = (f - 1) / FPS
        s = self.state(t)
        tg = Vector((s["x"], s["y"], s["z"]))
        d = math.exp(s["logd"])
        pos = orbit_pos(tg, s["yaw"], s["pitch"], d)
        roll, tilt, pan = s["roll"], s["tilt"], s["pan"]
        fi = int(math.floor(f + 1e-6))
        for (ts, deg, n) in self.shakes:
            k = fi - fr(ts)
            if 0 <= k < 2 * n:
                a = deg * math.exp(-k / (n / 3.0)) * (1 if k % 2 == 0 else -1)
                roll += a; tilt += a * 0.35; pan += a * 0.25
        R = ((tg - pos).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(pan), 3, "Y")
             @ Matrix.Rotation(math.radians(tilt), 3, "X") @ Matrix.Rotation(math.radians(roll), 3, "Z"))
        if self.focus is None:
            fp = tg
        elif isinstance(self.focus, Char):
            c = self.focus; fp = c._pos(t)[0] + Vector((0, 0, c.head_z * c.k))
        else:
            fp = Vector(self.focus)
        sd = max(0.2, (fp - pos).length)
        bp = self.blur if self.blur is not None else blur_auto(d)
        N = self.fstop if self.fstop else fstop_for(bp, self.lens, sd, self.behind if self.behind else max(3.0, 2.5 * d))
        return pos, R, self.lens, sd, N

    def point(self, t=None, dist=FG_DIST, sx=0.15, sy=0.8):
        """a world point `dist` metres in front of the lens at screen position (sx, sy) at time t (default: mid-shot).
        Put a foreground object there (a plant, a lamp, a rifle barrel) so it slides past big and blurred."""
        t = (self.t0 + self.t1) / 2 if t is None else t
        pos, R, lens, _, _ = self.values(fr(t))
        hx = SENSOR_MM * 1080 / 1920 / 2 / lens; hy = SENSOR_MM / 2 / lens
        v = Vector(((sx - 0.5) * 2 * hx, (0.5 - sy) * 2 * hy, -1.0)) * dist
        return pos + R @ v

    def targets(self):
        t = [self.target]
        if self.follow_c:
            c = self.follow_c[0]; t += [c._pos(self.t1)[0], c._pos((self.t0 + self.t1) / 2)[0]]
        return t


def shot_list():
    return sorted(_SHOTS, key=lambda s: s.t0)


def _timeline():
    """frame ranges, the edit list (dissolves / cuts / whips) and which shot each frame shows in this render pass"""
    shots = shot_list()
    end = bpy.context.scene.frame_end
    starts = [fr(s.t0) for s in shots]; starts[0] = 1
    for i in range(len(shots) - 1):          # a whip() links to the next shot: it lands with a whip tail
        if getattr(shots[i], "whip_deg", 0):
            shots[i + 1].into = "whip"; shots[i + 1].tail = shots[i].whip_deg
    edits = []
    for i in range(1, len(shots)):
        E = starts[i]; into = shots[i].into
        n = {"dissolve": DISSOLVE, "calm": DISSOLVE_CALM, "cut": 0, "whip": 0}.get(into, into if isinstance(into, int) else 0)
        nxt = starts[i + 1] if i + 1 < len(shots) else end + 1
        n = min(n, 2 * (E - starts[i - 1]) - 2, 2 * (nxt - E) - 2) if n else 0
        kind = "dissolve" if n >= 4 else ("whip" if into == "whip" else "cut")
        edits.append(dict(edit=E, frm=i - 1, to=i, frames=n if kind == "dissolve" else 0, kind=kind, t=round((E - 1) / FPS, 3)))
    prim = {}
    for i, s in enumerate(shots):
        for f in range(starts[i], (starts[i + 1] if i + 1 < len(shots) else end + 3)):
            prim[f] = i
    alt = {}
    for e in edits:
        if e["kind"] != "dissolve": continue
        pre = e["frames"] // 2; post = e["frames"] - pre
        for f in range(e["edit"] - pre, e["edit"]): alt[f] = e["to"]
        for f in range(e["edit"], e["edit"] + post): alt[f] = e["frm"]
    return shots, starts, edits, prim, alt


def _bake_camera():
    cam = bpy.context.scene.camera
    if not _SHOTS: raise RuntimeError("no shots: add Cam(...) or shot(...) calls that cover the whole video")
    shots, starts, edits, prim, alt = _timeline()
    end = bpy.context.scene.frame_end
    t = 0.0
    for s in shots:
        if s.t0 > t + 0.05: print(f"WARNING: no shot between {t:.2f} and {s.t0:.2f} s")
        t = max(t, s.t1)
    if t < (end - 1) / FPS - 0.05: print(f"WARNING: shots stop at {t:.2f} s but the video runs to {(end - 1) / FPS:.2f} s")
    handles = PASS == "handles"
    which = lambda f: alt.get(f, prim[f]) if handles else prim[f]
    bounds = lambda i: (starts[i], min(end + 2, fr(shots[i].t1), starts[i + 1] if i + 1 < len(shots) else end + 2))
    last_look = None
    cut_frames = set()
    prev_eul = None
    for f in range(1, end + 2):
        i = which(f); s = shots[i]
        if s.look != last_look:
            _apply_look(s.look, f); last_look = s.look
        nxt = which(f + 1) if (f + 1) in prim else i
        subs = (f,) if nxt == i else (f, f + 0.5)   # before a cut: a half-frame key keeps motion blur, then hold
        if nxt != i: cut_frames.add(f + 0.5)
        for ff in subs:
            pos, R, lens, sd, N = s.values(ff, *bounds(i))
            eul = R.to_euler("XYZ", prev_eul) if prev_eul is not None else R.to_euler("XYZ")
            prev_eul = eul
            KEYS.vec(cam, "location", ff, pos); KEYS.vec(cam, "rotation_euler", ff, eul)
            KEYS.val(cam.data, "lens", ff, lens)
            KEYS.val(cam.data, "dof.focus_distance", ff, sd)
            KEYS.val(cam.data, "dof.aperture_fstop", ff, N)
        if nxt != i: prev_eul = None
    KEYS.cuts[cam.as_pointer()] = cut_frames
    KEYS.cuts[cam.data.as_pointer()] = cut_frames
    for idb in (bpy.context.scene.world.node_tree, bpy.data.objects["sun"], bpy.data.objects["sun"].data,
                getattr(bpy.context.scene, "compositing_node_group", None)):
        if idb is not None: _constant(idb)
    EDIT.clear()
    EDIT.update(fps=FPS, frames=end, edits=edits, handles=sorted(alt), pass_=PASS,
                shots=[dict(i=i, t0=round(s.t0, 3), t1=round(s.t1, 3), start=starts[i], look=s.look,
                            kind=type(s).__name__, name=getattr(s, "name", None)) for i, s in enumerate(shots)])
    try:
        json.dump(EDIT, open(os.path.join(STORY, "edit.json"), "w"), indent=1)
    except OSError as e:
        print("edit.json not written:", e)


def finalize():
    """bake every character and the camera. kit/render.py calls this after story/scene.py."""
    import time
    t0 = time.time()
    done = set()          # v2: meshes a scene built by hand with a PBR material but no UVs get box UVs
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.data.name not in done and "UVMap" not in ob.data.uv_layers and any(_is_pbr(s) for s in ob.data.materials):
            _box_uv(ob.data); done.add(ob.data.name)
    for c in _CHARS: c.bake()
    _bake_camera()
    KEYS.flush()
    nd = sum(1 for e in EDIT.get("edits", []) if e["kind"] == "dissolve")
    print(f"baked {len(_CHARS)} characters and {len(_SHOTS)} shots ({nd} dissolves, pass {PASS}) in {time.time() - t0:.1f} s")

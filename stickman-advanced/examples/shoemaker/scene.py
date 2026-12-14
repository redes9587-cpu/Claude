# The Shoemaker Who Robbed a Town Hall (the Captain of Köpenick, 1906). Kit v2 version: richer sets (painterly
# textures, stone and plaster rooms full of props, window light), the v2 camera (Cam: every shot moves, dissolves,
# hard cuts only where the script punches) and the format's muted palette. Script, voice, timing and captions are v1's.
# Nine sets 1000 m apart (each shot only sees one):
#   TH = Köpenick town hall square (the hero object: red brick, tower, clock), OF = the mayor's office,
#   SH = the secondhand shop, KB = the barracks street, RG = the shooting range, TN = the train line and station,
#   BS = a Berlin street (prison gate + passport office), PL = the Kaiser's palace room, FR = a fair with a photographer.
# Every time is tied to a spoken word with W(line, "word"), so a new voice take keeps the cuts on the words.
from studio import *
from mathutils import Matrix
from studio import _constant, _attr_mat, _jit, _rgb, _is_pbr     # not exported by "import *" (leading underscore)

TH, OF, SH, KB, RG = V(0, 0, 0), V(1000, 0, 0), V(0, 1000, 0), V(-1000, 0, 0), V(0, -1000, 0)
TN, BS, PL, FR = V(1000, 1000, 0), V(-1000, 1000, 0), V(1000, -1000, 0), V(-1000, -1000, 0)
Z = 0.06            # top of plazas and roads: where feet stand outdoors
# round 3: hand-painted materials (three flat tones per brick/stone/plank, dark mortar, bricks 3x real size, no photo
# textures), matte two-band toon bodies, fuller house fronts, peach distance haze beyond 20 m
use_painted(True)
OPTS["toon"] = True
OPTS["house_extras"] = True
OPTS["win_glow"], OPTS["win_col"] = 1.3, "#ffbf70"
haze(0.34, start=10, depth=90, falloff="LINEAR")
OPTS["win_lit_frac"] = 0.4        # round 3, push 2: half the plain windows glow warm in the golden light
PAD = 6 / FPS       # a dissolve shows both shots for 4 frames each side of the edit: people enter this early / leave this late


# ---------------------------------------------------------------- helpers
def _n(w):
    return "".join(ch for ch in w.lower() if ch.isalnum())


def W(i, word, k=1):
    """start of `word` (the k-th time) inside script line i"""
    hits = [w for w in T.words if w["line"] == i and w["n"] == _n(word)]
    if len(hits) < k:
        raise KeyError(f"'{word}' #{k} not in line {i}: {[w['w'] for w in T.words if w['line'] == i]}")
    return hits[k - 1]["s"]


def WE(i, word, k=1):
    hits = [w for w in T.words if w["line"] == i and w["n"] == _n(word)]
    return hits[k - 1]["e"]


def ct(t):
    """the time of the frame a cut at t lands on"""
    return round(t * FPS) / FPS


def tele(c, t, to):
    """jump a character to `to` exactly on the cut at t (hidden by the cut).
    A walk before it must end by ce(t) and a walk after it must start at ct(t) or later: moves run in start order."""
    tc = ct(t)
    c.move(tc - 0.02, tc - 0.01, V(to))


def ce(t):
    """end time for a walk that is followed by a jump on the cut at t"""
    return ct(t) - 0.03


def on_cut(t):
    return ct(t) - 0.005


def window_vis(c, t_on=None, t_off=None, props=(), early_off=False):
    """visible from the edit at t_on to the edit at t_off. A dissolve shows the outgoing and the incoming shot together
    for a few frames, so a person appears PAD early and leaves PAD late (every set is only seen by its own shots).
    early_off=True leaves PAD early instead: for the ending, where the incoming shot already shows 'today'."""
    on = on_cut(t_on) - PAD if (t_on is not None and t_on > 0) else None
    off = None if t_off is None else (on_cut(t_off) - PAD if early_off else on_cut(t_off) + PAD)
    if on is not None:
        c.show(on)
    if off is not None:
        c.hide(off)
    for p in props:
        show_at(p, on, off)


def attach(objs, c, local, unflip=False):
    """a prop held by a character: parented to its camera-facing root (local metres, -y = toward the camera)"""
    g = group(objs, "held")
    g.parent = getattr(c, "flip", c.root)     # the mirrored child (kit fix), so held props swap sides with the person
    g.matrix_parent_inverse = Matrix()
    g.location = local
    if unflip and c.face0 < 0:
        g.scale = (-1, 1, 1)
    return g


def wallify(m):
    """the kit's brick/stone pattern uses object X and Y only, so on a wall (X/Z) it shows as vertical stripes.
    Turning the texture mapping 90 degrees about X puts the courses on the wall.
    (v2: a Poly Haven texture is box-mapped already, so it is left alone.)"""
    if _is_pbr(m):
        return m
    for n in m.node_tree.nodes:
        if n.type == "MAPPING":
            n.inputs["Rotation"].default_value = (math.radians(-90), 0, 0)
    return m


BRICK = wallify(M("#a34d3a", "brick", scale=0.9, key="wall_brick_red"))
BRICK_Y = wallify(M("#c99a5e", "brick", scale=0.9, key="wall_brick_yellow"))
CREAM = M("#efe4cc")
STONE = wallify(M("#b9ab92", "stone", scale=1.4, key="wall_stone"))
DSTONE = M("#8f8a82", "stone", scale=1.2)
SLATE = M("#4b5262", "brick", scale=0.45, color2="#3a404c")
COPPER = M("#5e9a86", "paint", var=0.12)
GOLD = M("#d9ac3c", "gold")
COBBLE = M("#a29684", "cobble", scale=1.1)
INK = M("#151517")
PAPER = M("#f2ecdc")
RWOOD = M("#6b4423", "wood", scale=0.3)
GUNM = M("#2a2c31", "metal", rough=0.35)
STEEL = M("#d6dbe2", "metal", rough=0.15)
NAVY = M("#22409a", "fabric")
REDC = M("#d63a2c", "fabric")
BRONZE = M("#86592e", "metal")
PUFF = M("#f6f6f6", "paint", var=0.05, emit=0.5)
PLANK = M("#8a6440", "planks", scale=0.4)


def rifle_parts():
    return [box((0.07, 0.05, 0.5), V(0, 0, 0), RWOOD, bevel=0.012, name="stock"),
            cyl(0.018, 0.42, V(0, 0, 0.48), GUNM, seg=8, name="barrel"),
            box((0.045, 0.035, 0.045), V(0, 0, 0.88), GUNM, bevel=0.005, name="muzzle"),
            cone(0.013, 0.24, V(0, 0, 0.92), STEEL, seg=6, name="bayonet")]


def give_rifle(c):
    """shouldered rifle on the right side (root space: -y toward the camera)"""
    return attach(rifle_parts(), c, (0.24, -0.03, 0.5))


def paper_parts(headline="EXTRA!"):
    """round 3: a real front page (masthead, rule, headline, a photo and four lines of printed text)"""
    p = [box((0.44, 0.012, 0.32), V(0, 0, 0), PAPER, bevel=0.003, name="paper"),
         text3d("BERLIN DAILY NEWS", V(0, -0.009, 0.296), size=0.027, mat=INK, depth=0.0015, name="masthead"),
         box((0.4, 0.004, 0.004), V(0, -0.008, 0.276), INK, bevel=0, name="rule"),
         text3d(headline, V(0, -0.009, 0.236), size=0.062, mat=INK, depth=0.002, name="headline"),
         box((0.17, 0.004, 0.12), V(-0.1, -0.008, 0.06), M("#6f6a62"), bevel=0, name="photo"),
         ball(0.03, V(-0.1, -0.011, 0.14), M("#efe8da"), squash=(1, 0.1, 1), seg=12, name="photo_head"),
         box((0.06, 0.004, 0.06), V(-0.1, -0.011, 0.065), M("#2b3a6b"), bevel=0, name="photo_coat")]
    for k, ln in enumerate(("A shoemaker in", "a captain's coat", "takes the town", "hall of Köpenick")):
        p.append(text3d(ln, V(0.11, -0.009, 0.165 - k * 0.037), size=0.021, mat=INK, depth=0.001, name="paper_text"))
    return p


def give_paper(c, headline="EXTRA!"):
    return attach(paper_parts(headline), c, (0.0, -0.07, 0.6), unflip=True)


def puff_burst(at, t, n=9, size=0.12, seed=3):
    """a cartoon puff of smoke (a costume swap, a slammed door)"""
    rr = rnd(seed)
    for i in range(n):
        a = i / n * 6.28 + rr.uniform(-0.3, 0.3)
        p0 = V(at) + V(math.cos(a) * 0.3, -0.12, 0.3 + rr.uniform(0, 1.3))
        b = ball(size * rr.uniform(0.7, 1.1), p0, PUFF, seg=10, name="puff")
        b.scale = (0.001,) * 3; b.keyframe_insert("scale", frame=max(1, fr(t) - 1))
        b.scale = (0.4,) * 3
        key_move(b, t, t + 0.45, to=p0 + V(math.cos(a) * 0.35, -0.1, 0.2), scale=(1.2, 1.2, 1.2), kind="out")
        b.scale = (0.001,) * 3; b.keyframe_insert("scale", frame=fr(t + 0.55))


def ground(O, size=(140, 70), col=PAL["grass"]):
    """a flat grass slab with its top at z 0 under a whole outdoor set (the bumpy terrain stays lower, for the far hills)"""
    return box((size[0], size[1], 0.4), O + V(0, 0, -0.4), M(col, "grass", scale=3), bevel=0, name="ground")


def soldier_names(a, b):
    return [f"grenadier_{i:02d}" for i in range(a, b + 1)]


# ====================================================================== TH: the town hall square (hero set)
def town_hall(O):
    FYl, W_, D_, H_ = 2.0, 26.0, 12.0, 11.0
    cy = FYl + D_ / 2
    box((W_, D_, H_), O + V(0, cy, 0), BRICK, bevel=0.06, name="th_main")
    box((W_ + 0.5, D_ + 0.5, 0.5), O + V(0, cy, 0), STONE, bevel=0.04, name="th_plinth")
    for z in (3.9, 7.4):
        box((W_ + 0.24, D_ + 0.24, 0.26), O + V(0, cy, z), CREAM, bevel=0.03, name="th_band")
    box((W_ + 0.4, D_ + 0.4, 0.45), O + V(0, cy, H_ - 0.45), CREAM, bevel=0.04, name="th_cornice")
    prism([(-D_ / 2 - 0.5, H_ - 0.05), (D_ / 2 + 0.5, H_ - 0.05), (0, H_ + 5.2)], W_ + 0.8, O + V(0, cy, 0), SLATE, axis="X", name="th_roof")
    step = [(-3, 0), (3, 0), (3, 1.5), (2.2, 1.5), (2.2, 2.8), (1.3, 2.8), (1.3, 4.0), (0.45, 4.0), (0.45, 5.0),
            (-0.45, 5.0), (-0.45, 4.0), (-1.3, 4.0), (-1.3, 2.8), (-2.2, 2.8), (-2.2, 1.5), (-3, 1.5)]
    for gx in (-10.6, 7.6):
        prism(step, 1.0, O + V(gx, FYl + 0.3, H_ - 0.1), BRICK, name="gable")
        window(O + V(gx, FYl - 0.21, H_ + 0.9), w=0.8, h=1.3, frame="#efe4cc")
    xs = [-11.9, -9.6, 0.4, 2.8, 5.2, 7.6, 10.0, 12.2]
    for z, h in ((1.4, 1.8), (4.6, 2.0), (8.1, 1.9)):
        for x in xs:
            if z == 1.4 and x in (-9.6, 7.6):
                continue
            window(O + V(x, FYl, z), w=1.0, h=h, frame="#efe4cc", shutters=None)
            prism([(-0.6, 0), (0.6, 0), (0, 0.55)], 0.14, O + V(x, FYl - 0.04, z + h + 0.12), CREAM, name="arch")
    for dx in (-9.6, 7.6):
        door(O + V(dx, FYl - 0.02, 0.5), w=1.4, h=2.5, color="#5a3220", frame="#efe4cc")
        prism([(-0.85, 0), (0.85, 0), (0, 0.8)], 0.16, O + V(dx, FYl - 0.06, 3.1), CREAM, name="arch")
        box((2.4, 0.9, 0.25), O + V(dx, FYl - 0.45, 0), STONE, bevel=0.03, name="step")
        box((2.0, 0.5, 0.5), O + V(dx, FYl - 0.25, 0), STONE, bevel=0.03, name="step")
    # the tower, in front of the facade, with the main door and the clock
    TW, TH_ = 5.6, 27.0
    TF = FYl - 2.2
    tcy = TF + TW / 2
    box((TW, TW, TH_), O + V(-4, tcy, 0), BRICK, bevel=0.05, name="tower")
    box((TW + 0.4, TW + 0.4, 0.5), O + V(-4, tcy, 0), STONE, bevel=0.04, name="tower_plinth")
    for z in (3.9, 7.4, 11.0, 17.6, 23.4):
        box((TW + 0.24, TW + 0.24, 0.26), O + V(-4, tcy, z), CREAM, bevel=0.03, name="tower_band")
    box((TW + 0.6, TW + 0.6, 0.5), O + V(-4, tcy, TH_ - 0.5), CREAM, bevel=0.04, name="tower_cornice")
    for sx in (-1, 1):
        for sy in (-1, 1):
            c0 = O + V(-4 + sx * 2.75, tcy + sy * 2.75, TH_)
            cyl(0.42, 2.0, c0, BRICK, seg=12, name="turret")
            cone(0.56, 2.3, c0 + V(0, 0, 2.0), COPPER, seg=12, name="turret_roof")
    roof = cone(4.3, 9.5, O + V(-4, tcy, TH_), COPPER, seg=4, name="tower_roof")
    roof.rotation_euler = (0, 0, math.radians(45))
    cyl(0.06, 1.6, O + V(-4, tcy, TH_ + 9.4), GOLD, seg=8, name="finial")
    ball(0.24, O + V(-4, tcy, TH_ + 11.0), GOLD, seg=12, name="finial_ball")
    for wx in (-4.9, -3.1):
        for wz in (12.3, 18.6):
            window(O + V(wx, TF, wz), w=0.7, h=2.3, frame="#efe4cc")
            prism([(-0.45, 0), (0.45, 0), (0, 0.5)], 0.14, O + V(wx, TF - 0.04, wz + 2.42), CREAM, name="arch")
    window(O + V(-4, TF, 4.6), w=1.4, h=2.2, frame="#efe4cc")
    prism([(-0.8, 0), (0.8, 0), (0, 0.8)], 0.14, O + V(-4, TF - 0.04, 6.95), CREAM, name="arch")
    door(O + V(-4, TF - 0.02, 0.5), w=2.0, h=3.1, color="#5a3220", frame="#efe4cc")
    prism([(-1.25, 0), (1.25, 0), (0, 1.3)], 0.2, O + V(-4, TF - 0.08, 3.68), CREAM, name="arch")
    box((3.6, 1.0, 0.25), O + V(-4, TF - 0.5, 0), STONE, bevel=0.03, name="step")
    box((3.2, 0.5, 0.5), O + V(-4, TF - 0.25, 0), STONE, bevel=0.03, name="step")
    lantern(O + V(-5.6, TF - 0.2, 2.9)); lantern(O + V(-2.4, TF - 0.2, 2.9))
    cz = 20.6
    cf = O + V(-4, TF - 0.08, cz)
    cyl(1.75, 0.12, cf + V(0, 0.03, 0), M("#2d2a28", "metal"), axis="Y", seg=40, origin="center", name="clock_rim")
    cyl(1.55, 0.12, cf, M("#f4ecd8", emit=0.15), axis="Y", seg=40, origin="center", name="clock_face")
    for k in range(12):
        a = math.radians(k * 30)
        box((0.16 if k % 3 == 0 else 0.09, 0.04, 0.32 if k % 3 == 0 else 0.2), cf + V(1.27 * math.sin(a), -0.08, 1.27 * math.cos(a)),
            INK, bevel=0, origin="center", rot=(0, k * 30, 0), name="tick")
    hour = group([box((0.15, 0.04, 0.85), cf + V(0, -0.12, -0.12), INK, bevel=0, name="hour")], "hour_hand", at=cf)
    minute = group([box((0.09, 0.04, 1.32), cf + V(0, -0.16, -0.12), INK, bevel=0, name="minute")], "minute_hand", at=cf)
    hour.rotation_euler = (0, math.radians(-60), 0)
    ball(0.1, cf + V(0, -0.2, 0), GOLD, seg=10, name="clock_pin")
    # "stand still for half an hour": the minute hand sweeps half a turn while the shot holds on the clock
    key_move(minute, W(10, "half") - 0.05, W(10, "and") + 0.1, rot=(0, 180, 0), kind="inout")
    key_move(hour, W(10, "half") - 0.05, W(10, "and") + 0.1, rot=(0, -45, 0), kind="inout")
    return hour, minute, TF, cf


hour_g, minute_g, TF, CLOCK = town_hall(TH)
box((50, 36, 0.06), TH + V(0, -16, 0), COBBLE, bevel=0, name="plaza")
box((6, 40, 0.07), TH + V(0, -54, 0), COBBLE, bevel=0, name="road_south")
terrain(TH + V(0, 0, -0.4), size=(320, 320), hills=0.6, seed=3)
ground(TH + V(0, -12, 0), size=(130, 110))
house_row(TH + V(-28.5, -33, 0), n=8, facing=90, seed=4, lit=True)
house_row(TH + V(28.5, 1, 0), n=6, facing=-90, seed=9, lit=True)
house_row(TH + V(-34, 24, 0), n=14, seed=6, lit=True)
for (x, y) in [(-19, -6), (-19, -16), (-19, -26), (19, -6), (19, -16), (19, -26)]:
    cyl(1.0, 0.5, TH + V(x, y, 0), STONE, seg=20, name="planter")
    tree(TH + V(x, y, 0.5), kind="round", h=5.6, seed=int(x * 3 + y))
for x in (-14.5, 2.5, 12.5):
    lamp_post(TH + V(x, -2.6, Z), lit=False)
bench(TH + V(-14, -10, Z)); bench(TH + V(11, -9.6, Z), rot=180)
FT = TH + V(9, -16, 0)
cyl(2.4, 0.55, FT, STONE, seg=32, name="fountain"); cyl(2.15, 0.05, FT + V(0, 0, 0.47), M(PAL["water"], "water"), seg=32, name="fountain_water")
cyl(0.3, 1.7, FT, STONE, seg=16, name="fountain_column"); cyl(0.9, 0.22, FT + V(0, 0, 1.7), STONE, r2=0.6, seg=24, name="fountain_bowl")
ball(0.22, FT + V(0, 0, 2.05), GOLD, seg=12, name="fountain_ball")
cart(TH + V(20, -30, Z), rot=20); barrel(TH + V(22.4, -28.6, Z)); barrel(TH + V(23.1, -29.4, Z)); crate(TH + V(17.6, -31.2, Z), rot=15)
for (x, y) in [(-22, -3), (21.5, -3.5), (-22, -32)]:
    bush(TH + V(x, y, Z), r=0.8)
mountains(TH, n=10, h=(16, 30), seed=4, color="#c3a3b6")
clouds(TH, n=14, radius=95, height=(24, 38), seed=5, color="#fbe0cf")
scatter(TH + V(0, -52, 0), size=(90, 26), n=320, seed=11, avoid=[(-3.5, -90, 3.5, -30)])
# the notice board by the main door: the passport office is somewhere else
NB = TH + V(-8.8, -1.0, Z)
nb = [box((1.9, 0.08, 1.2), NB + V(0, 0, 1.0), M("#3b2a1e", "wood"), bevel=0.02, name="nb_frame"),
      box((1.74, 0.06, 1.04), NB + V(0, -0.02, 1.08), PAPER, bevel=0.01, name="nb_paper")]
for i, (txt, sz) in enumerate([("PASSPORTS", 0.22), ("OTHER END", 0.19), ("OF TOWN", 0.19)]):
    nb.append(text3d(txt, NB + V(-0.05, -0.06, 1.87 - i * 0.3), size=sz, mat=INK, depth=0.004, name="nb_text"))
nb.append(arrow(NB + V(0.42, -0.06, 1.27), length=0.4, color="#b8352b", name="nb_arrow"))
for sx in (-0.8, 0.8):
    nb.append(box((0.09, 0.09, 1.1), NB + V(sx, 0.02, 0), M("#3b2a1e", "wood"), name="nb_post"))
# v2: up for the whole second visit (the shots dissolve into each other, so it cannot pop in on an edit)
show_at(group(nb, "notice_board"), on_cut(W(10, "He")) - PAD, on_cut(W(15, "And")) - PAD)
# the statue (only "today", in the last shots)
SB = TH + V(-0.9, -3.4, Z)
st = [box((1.3, 1.3, 1.0), SB, STONE, bevel=0.04, name="plinth"), box((0.6, 0.02, 0.26), SB + V(0, -0.66, 0.5), GOLD, bevel=0, name="plaque"),
      text3d("THE CAPTAIN", SB + V(0, -0.672, 0.665), size=0.062, mat=M("#3a2610"), depth=0.002, name="plaque_text"),
      text3d("OF KÖPENICK", SB + V(0, -0.672, 0.575), size=0.062, mat=M("#3a2610"), depth=0.002, name="plaque_text"),
      box((1.4, 1.4, 0.1), SB + V(0, 0, 1.0), STONE, bevel=0.03, name="plinth_cap")]
statue = group(st, "statue", at=SB)
show_at(statue, on_cut(W(15, "And")) - PAD, None)


def bronze_char(c, dark="#1c1208", light_="#9c6a34"):
    """turn one cast member into a bronze statue: every part gets its own copy of the cut-out material,
    the picture's brightness drives a dark-to-light bronze ramp, and it shines like metal"""
    def lin(h):
        h = h.lstrip("#"); return [((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)] + [1.0]
    for ob in c.parts:
        for i, m in enumerate(list(ob.data.materials)):
            m2 = m.copy(); ob.data.materials[i] = m2
            nt = m2.node_tree; N = nt.nodes
            tex = next(n for n in N if n.type == "TEX_IMAGE"); b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
            bw = N.new("ShaderNodeRGBToBW"); nt.links.new(tex.outputs["Color"], bw.inputs[0])
            ramp = N.new("ShaderNodeValToRGB"); nt.links.new(bw.outputs[0], ramp.inputs["Fac"])
            ramp.color_ramp.elements[0].color = lin(dark); ramp.color_ramp.elements[1].color = lin(light_)
            nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"]); nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = 0.08
            b.inputs["Metallic"].default_value = 0.9; b.inputs["Roughness"].default_value = 0.3


statue_v = char("voigt", SB + V(0, 0, 1.1), face=1, scale=1.15, expr="determined")
statue_v.gesture(0.0, T.dur + 1, "salute")
statue_v.hide(0.0)          # round 3: only the camera target now; the statue itself is the 3D bronze below


def bronze_statue(at, h=1.95):
    """round 3: the captain in bronze, modelled in 3D (legs, bean body, the big round head with a cap, a saluting arm),
    metallic with no face, so it reads as a statue and holds up under an orbit"""
    BR = M("#6b5b3a", "metal", rough=0.6, key="statue_bronze"); BD = M("#3c3322", "metal", rough=0.65, key="statue_dark")     # push 3: patina, not plastic
    k = h / 1.95
    Q = lambda x, y, z: at + V(x * k, y * k, z * k)
    p = []
    for sx in (-1, 1):
        p.append(cyl(0.058 * k, 0.52 * k, Q(sx * 0.1, 0, 0), BR, seg=14, name="statue_leg"))
        p.append(ball(0.085 * k, Q(sx * 0.1, -0.05, 0.04), BD, squash=(1, 1.7, 0.6), seg=14, name="statue_boot"))
    p.append(ball(0.3 * k, Q(0, 0, 0.86), BR, squash=(0.95, 0.78, 1.18), seg=28, name="statue_body"))
    p.append(cyl(0.255 * k, 0.05 * k, Q(0, 0, 0.66), BD, seg=28, name="statue_belt"))
    p.append(box((0.08 * k, 0.04 * k, 0.7 * k), Q(0.0, -0.22, 0.6), BD, bevel=0.01, rot=(0, -38, 0), name="statue_sash"))
    p.append(ball(0.28 * k, Q(0, 0, 1.47), BR, seg=32, name="statue_head"))
    p.append(cyl(0.255 * k, 0.17 * k, Q(0, 0.02, 1.6), BD, seg=28, name="statue_cap"))
    p.append(box((0.42 * k, 0.17 * k, 0.03 * k), Q(0, -0.2, 1.6), BD, bevel=0.01, name="statue_brim"))
    p.append(ball(0.045 * k, Q(0, -0.235, 1.7), BR, seg=12, name="statue_cockade"))
    p.append(tube([Q(0.25, 0, 1.06), Q(0.44, -0.12, 1.28), Q(0.24, -0.24, 1.55)], 0.045 * k, BR, name="statue_arm"))
    p.append(ball(0.06 * k, Q(0.22, -0.26, 1.57), BR, seg=12, name="statue_hand"))
    p.append(tube([Q(-0.25, 0, 1.06), Q(-0.34, -0.02, 0.84), Q(-0.31, 0, 0.62)], 0.045 * k, BR, name="statue_arm"))
    p.append(ball(0.065 * k, Q(-0.31, 0, 0.6), BR, seg=12, name="statue_hand"))
    return group(p, "bronze_statue")


bst = bronze_statue(SB + V(0, 0, 1.1))
show_at(bst, on_cut(W(15, "And")) - PAD, None)

# --- people at the square
t_end_1906 = W(15, "And")
# the hook: Voigt leads ten soldiers along the front of the town hall
HOOK_V, HOOK_T1 = 1.13, W(1, "You") + 0.1
hv = char("voigt", TH + V(-11.8, -5.0, Z), face=1, expr="smug")
hv.walk(0.0, HOOK_T1, TH + V(-11.8 + HOOK_V * HOOK_T1, -5.0, Z), phase=0.0, hz=1.3)
hv.expr(W(0, "robbed"), "grin"); hv.expr(W(0, "helped"), "smug")
window_vis(hv, None, W(1, "You"))
hook_sold = []
for i, nm in enumerate(soldier_names(1, 10)):
    row, col = i // 2, i % 2
    p0 = TH + V(-11.8 - 1.3 - 1.05 * row, -4.55 - 0.9 * col, Z)
    s = char(nm, p0, face=1, expr="determined")
    s.walk(0.0, HOOK_T1, p0 + V(HOOK_V * HOOK_T1, 0, 0), phase=0.0, hz=1.3)
    if i % 3 == 0:
        s.expr(W(0, "helped"), "grin")
    window_vis(s, None, W(1, "You"), props=[give_rifle(s)])
    hook_sold.append(s)
# townsfolk of 1906 watching (until the ending)
# render check: crowd_03/04 stood inside the carriage's path (y -9) and crowd_06 blocked the horse; all three now wait behind it
folk = [("crowd_01", (-16.5, -9.5), 1), ("crowd_02", (-15.4, -10.3), 1), ("crowd_03", (1.8, -6.9), -1),
        ("crowd_04", (3.3, -7.4), -1), ("crowd_05", (-5.2, -9.8), 1), ("crowd_06", (5.9, -6.8), -1)]
for nm, (x, y), fc in folk:
    f = char(nm, TH + V(x, y, Z), face=fc, expr="neutral")
    f.expr(W(0, "robbed") + 0.1, "shocked"); f.expr(W(6, "guard"), "worried"); f.expr(W(10, "sent"), "shocked")
    f.expr(W(10, "stand"), "neutral")
    window_vis(f, None, t_end_1906, early_off=True)
# march into the town hall: Voigt + ten soldiers again
t6 = W(6, "He"); t6g = W(6, "put"); t6a = W(6, "and")
mv = char("voigt", TH + V(-10.6, -2.8, Z), face=1, expr="determined")
mv.walk(t6 - 0.3, ce(t6g), TH + V(-6.2, -1.9, Z), phase=0.0, hz=1.7)
tele(mv, t6g, TH + V(-5.0, -2.6, Z))
mv.walk(ct(t6g), t6a, TH + V(-4.0, -1.6, Z), phase=0.0, hz=1.3)
mv.gesture(t6g + 0.1, t6a - 0.1, "point"); mv.expr(t6g, "angry")
window_vis(mv, t6 - 0.3, t6a)
posts = [(-5.9, -1.55), (-2.1, -1.55), (-10.9, 0.75), (-8.3, 0.75), (6.3, 0.75), (8.9, 0.75)]
guards, inside = [], []
for i, nm in enumerate(soldier_names(1, 10)):
    row, col = i // 2, i % 2
    p0 = TH + V(-10.6 - 1.2 - 1.0 * row, -2.4 - 0.9 * col, Z)
    s = char(nm, p0, face=1, expr="determined")
    s.walk(t6 - 0.3, ce(t6g), p0 + V(4.4, 0.6, 0), phase=0.0, hz=1.7)
    if i < 6:      # the door guards: on the cut they are a step from their doors, then step in and salute
        px, py = posts[i]
        tele(s, t6g, TH + V(px - 1.2 * (1 if i % 2 == 0 else -1), py - 0.7, Z))
        s.walk(ct(t6g) + 0.05, t6g + 0.85, TH + V(px, py, Z), phase=0.0, hz=1.4)
        s.turn(t6g + 0.9, -1 if i % 2 == 0 else 1)
        s.gesture(t6g + 0.9, t6a + 0.3, "salute")
        s.expr(W(10, "told"), "determined"); s.gesture(W(10, "stand") - 0.1, W(10, "half"), "salute")
        s.expr(W(11, "not"), "neutral")
        rf_ = give_rifle(s)
        window_vis(s, t6 - 0.3, t_end_1906, props=[rf_], early_off=True)
        guards.append(s)
    else:          # these go inside with Voigt
        tele(s, t6g, TH + V(-6.1 - 0.7 * (i - 6), -3.2 - 0.35 * (i % 2), Z))
        s.walk(ct(t6g), t6a, TH + V(-5.0 - 0.6 * (i - 6), -2.3 - 0.3 * (i % 2), Z), phase=0.0, hz=1.3)
        window_vis(s, t6 - 0.3, t6a)
        inside.append(s)
# the mayor leaves for Berlin in a carriage; Voigt orders the rest to stand still, then walks off
t10 = W(10, "He"); t10t = W(10, "told"); t10h = W(10, "half"); t10a = W(10, "and")
HORSE = M("#7a4a2a", "paint")
cg = [cart(TH + V(0, 0, 0), rot=0)]
hp = [ball(0.55, TH + V(2.9, 0, 1.25), HORSE, squash=(1.5, 0.62, 0.7), seg=18, name="horse_body"),
      cyl(0.17, 0.95, TH + V(3.55, 0, 1.35), HORSE, rot=(0, 35, 0), seg=12, name="horse_neck"),
      box((0.55, 0.26, 0.28), TH + V(4.25, 0, 2.0), HORSE, rot=(0, 20, 0), bevel=0.06, name="horse_head"),
      box((0.08, 0.3, 0.5), TH + V(3.65, 0, 1.75), M("#2b1d14"), rot=(0, 35, 0), bevel=0.02, name="mane"),
      tube([TH + V(2.15, 0, 1.4), TH + V(1.95, 0, 1.0), TH + V(1.9, 0, 0.75)], 0.06, M("#2b1d14"), name="tail")]
for lx in (2.45, 3.35):
    for ly in (-0.2, 0.2):
        hp.append(cyl(0.065, 1.0, TH + V(lx, ly, 0.0), HORSE, seg=8, name="horse_leg"))
horse = group(hp, "horse", at=TH)
carriage = group(cg + [horse], "carriage", at=TH)
c_a, c_b = TH + V(-3.0, -9.0, Z), TH + V(7.5, -9.0, Z)
carriage.location = c_a
key_move(carriage, t10 - 0.2, t10t + 0.3, to=c_b, kind="linear")
prop_bounce(horse, t10 - 0.2, t10t + 0.3, amp=0.05, hz=3.2)
show_at(carriage, on_cut(t10) - PAD, t10a)        # gone while the camera is up on the clock
my = char("mayor", c_a + V(-0.35, 0.1, 0.62), face=-1, expr="sad")
my.move(t10 - 0.2, t10t + 0.3, c_b + V(-0.35, 0.1, 0.62), kind="linear")
window_vis(my, t10, None); my.hide(t10a)            # rides in the carriage until it goes
esc = char("grenadier_08", c_a + V(0.45, -0.2, 0.62), face=1, expr="determined")
esc.move(t10 - 0.2, t10t + 0.3, c_b + V(0.45, -0.2, 0.62), kind="linear")
window_vis(esc, t10, None); esc.hide(t10a)
v10 = char("voigt", TH + V(-4.0, -2.7, Z), face=-1, expr="determined")
v10.gesture(t10t + 0.1, t10h - 0.1, "point"); v10.expr(t10t, "angry"); v10.expr(t10h, "smug")
v10.turn(t10a - 0.05, -1)
v10.walk(t10a, W(11, "was"), TH + V(-7.7, -1.5, Z), hz=1.6)     # v2: ends beside the notice board, not in front of it
v10.expr(t10a, "whistle"); v10.gag(t10a + 0.1, W(11, "was"), "notes")
v10.expr(W(11, "not") - 0.1, "shocked"); v10.gesture(W(11, "even"), W(12, "Ten") + 0.3, "facepalm")
v10.gag(W(11, "not"), W(12, "Ten") + 0.3, "question")
window_vis(v10, t10, W(12, "Ten"))
# tourists, today
tour = [("crowd_07", (0.9, -5.0), -1), ("crowd_08", (-2.9, -5.2), 1), ("crowd_09", (2.3, -6.4), -1), ("crowd_10", (-4.4, -6.8), 1),
        ("crowd_11", (-4.6, -8.6), 1), ("crowd_12", (4.2, -4.6), -1)]
for i, (nm, (x, y), fc) in enumerate(tour):
    tp = char(nm, TH + V(x, y, Z), face=fc, expr="happy")
    tp.expr(W(15, "statue"), ["grin", "happy", "laugh", "happy", "grin", "smug"][i])
    held = []
    if i == 0:
        held = [attach([box((0.22, 0.12, 0.15), V(0, 0, 0), M("#26262b"), bevel=0.02, name="cam_body"),
                        cyl(0.05, 0.08, V(0, -0.1, 0.07), M("#0e0e10", "glass"), axis="Y", origin="center", name="cam_lens")], tp, (0.12, -0.08, 0.95))]
        tp.gesture(W(15, "And"), T.dur + 1, "hold")
    if i == 3:
        tp.gesture(W(15, "stands"), T.dur + 1, "point")
    window_vis(tp, t_end_1906, None, props=held)

# ====================================================================== OF: the mayor's office (v2: the hero interior)
# Same floor plan and story props as v1 (desk, safe, receipt), now a full room: parquet, plaster walls over a panelled
# wainscot with mouldings, a beamed ceiling and chandelier, a tall arched window with gathered drapes and a light shaft,
# the Kaiser's portrait between sconces, a grandfather clock, bookcases, a fireplace with a live fire, a door, a globe,
# a flag, plants and clutter, and the hero prop: the iron-bound cash box on the desk.
tile_floor(OF + V(0, -0.4, 0), size=(9.0, 7.6), tile=0.42, a="#7a4e2e", b="#6a4024", grout="#2a1a10", var=0.1, seed=31)
carpet(OF + V(0.2, 0.6, 0.0), size=(4.6, 3.4), color="#5a1e22", border="#24324e", pattern="brocade")
OFW = "#8a5a48"                    # muted wine plaster (warm, not loud)
BW_ = [V(4.5, 2.675, 0), V(-4.2, 2.675, 0)]           # back wall (room on -y)
LW_ = [V(-4.075, 2.8, 0), V(-4.075, -3.6, 0)]         # left wall (room on +x)
RW_ = [V(4.375, -3.6, 0), V(4.375, 2.8, 0)]           # right wall (room on -x)
WIN_X = -2.5
plaster(OF + BW_[0], OF + BW_[1], h=3.7, color=OFW, holes=[(4.5 - WIN_X - 0.65, 1.05, 4.5 - WIN_X + 0.65, 3.3, True)])
plaster(OF + LW_[0], OF + LW_[1], h=3.7, color=OFW, holes=[(1.0, 0.0, 2.2, 2.3)])       # the door (s = 2.8 - y)
plaster(OF + RW_[0], OF + RW_[1], h=3.7, color=OFW)
for a_, b_ in (BW_, LW_, RW_):
    panelling(OF + a_, OF + b_, h=1.0, color="#4a2c1a", panel=0.85)
    moulding(OF + a_, OF + b_, 1.0, "chair", color="#3a2214")
    moulding(OF + a_, OF + b_, 3.7, "crown", color="#e6d6b8", scale=1.2)
beam_ceiling(OF + V(0.15, -0.4, 0), size=(8.5, 6.6), z=3.7, color="#3e2616", plaster_col="#d9c8a8", spacing=1.25)
# the window: arched, bright, deep red drapes, and a warm shaft of light onto the carpet
arch_window(OF + V(WIN_X, 2.72, 1.05), w=1.3, h=2.25, rot=0, frame="#3a2a1c", glass="#fff1d6", glow=2.0)   # v2 fix: 5.0 clipped to a white blob behind the drapes
drapes(OF + V(WIN_X, 2.58, 3.55), w=2.3, h=3.4, color="#7e1a22", tieback=0.6, open_k=0.32)
light_shaft(OF + V(WIN_X, 2.6, 2.3), OF + V(-1.55, 0.35, 0.02), w=1.05, w2=1.6, strength=0.15)     # push 2: softer (it washed out the guards)
light("AREA", OF + V(WIN_X, 3.6, 2.6), energy=900, color=(1.0, 0.86, 0.64), radius=1.4, reach=14, rot=(-62, 0, 0), name="window_sun")
light("AREA", OF + V(-0.6, -2.4, 3.3), energy=260, color=(1.0, 0.86, 0.72), radius=3.5, reach=14, rot=(25, 0, 0), name="office_fill")
light("AREA", OF + V(2.6, 0.2, 3.5), energy=120, color=(0.75, 0.82, 1.0), radius=2.5, reach=10, name="office_cool")
# the back wall: the Kaiser's portrait between two sconces, a grandfather clock, the safe and a bookcase
portrait(OF + V(0.4, 2.64, 2.3), w=0.95, h=1.2, frame="#c9a040", bg="#2e3a34", coat="#1c2436", sash="#b8322a")
for sx_ in (-0.75, 1.55):
    sconce(OF + V(sx_, 2.67, 2.05), seed=int(sx_ * 10) + 40)
CLK = OF + V(2.05, 2.45, 0)
ck = MeshBuilder("clock_case")
ck.box((0, 0, 0.25), (0.6, 0.38, 0.5), "#4a2a18"); ck.box((0, 0, 1.15), (0.48, 0.32, 1.3), "#5a321c")
ck.box((0, 0, 2.05), (0.62, 0.4, 0.55), "#4a2a18"); ck.box((0, 0, 2.38), (0.7, 0.44, 0.1), "#3a2012")
ck.box((0, -0.17, 1.15), (0.3, 0.02, 1.0), "#2a1a10")
ck.cyl((0, -0.21, 2.05), 0.2, 0.02, "#efe6d0", seg=32, axis="Y")
ck.cyl((0, -0.205, 2.05), 0.22, 0.012, "#c9a040", seg=32, axis="Y")
for k in range(12):
    a_ = k / 12 * 2 * math.pi
    ck.box((0.16 * math.sin(a_), -0.224, 2.05 + 0.16 * math.cos(a_)), (0.012, 0.004, 0.035), "#1c1c1c", ry=-math.degrees(a_))
ck.done(_attr_mat(rough=0.5, bump=0.05, noise=0.08), bevel=0.006, at=CLK)
clk_hand = group([box((0.012, 0.006, 0.13), CLK + V(0, -0.235, 2.05), M("#141414"), bevel=0, name="clock_hand")], "clock_hand_g", at=CLK + V(0, -0.235, 2.05))
pend = group([cyl(0.006, 0.6, CLK + V(0, -0.19, 0.95), M("#c9a040", "gold"), seg=6, name="pendulum_rod"),
              cyl(0.07, 0.015, CLK + V(0, -0.19, 0.92), M("#c9a040", "gold"), axis="Y", seg=20, origin="center", name="pendulum_bob")], "pendulum", at=CLK + V(0, -0.19, 1.55))
for f_ in range(1, fr(T.dur) + 2, 2):
    KEYS.vec(pend, "rotation_euler", f_, (0, math.radians(7 * math.sin(f_ / FPS * math.pi)), 0))
    KEYS.vec(clk_hand, "rotation_euler", f_, (0, math.radians(f_ / FPS * 6), 0))
bookcase(OF + V(3.45, 2.42, 0), w=1.6, h=2.7, seed=33)
bookcase(OF + V(4.15, 0.55, 0), w=1.7, h=2.7, rot=-90, seed=34)
bookcase(OF + V(4.15, -1.55, 0), w=1.3, h=2.1, rot=-90, seed=35)
# the left wall: a door (the soldiers came in through it), a fireplace with a painting over it
door(OF + V(-4.05, 1.2, 0), w=1.2, h=2.25, rot=90, color="#4a2a18", frame="#e6d6b8")
fireplace(OF + V(-4.07, -1.2, 0), rot=90, w=1.6, h=1.35, color="#b9ab95", seed=36)
portrait(OF + V(-4.05, -1.2, 2.3), w=1.2, h=0.85, rot=90, frame="#c9a040", bg="#4a5a4a", coat="#6a5a3a", face="#c8b08a", seed=37)
# the desk (a partner's desk with a green leather top, drawers and brass pulls) and three chairs
dk = MeshBuilder("desk")
DW, DD, DH = 2.1, 1.05, 0.78
dk.box((0, 0, DH - 0.025), (DW, DD, 0.05), "#4a2a18"); dk.box((0, 0, DH + 0.0005), (DW - 0.18, DD - 0.18, 0.004), "#2e4a34")
for sx_ in (-1, 1):
    dk.box((sx_ * (DW / 2 - 0.3), 0, (DH - 0.05) / 2), (0.56, DD - 0.06, DH - 0.05), "#5a321c")
    for k in range(3):
        z_ = 0.14 + k * 0.21
        dk.box((sx_ * (DW / 2 - 0.3), -(DD - 0.06) / 2 - 0.005, z_), (0.5, 0.012, 0.18), "#6a3c22")
        dk.box((sx_ * (DW / 2 - 0.3), -(DD - 0.06) / 2 - 0.02, z_ + 0.02), (0.1, 0.02, 0.02), "#c9a040")
dk.box((0, 0.35, 0.45), (DW - 1.2, 0.04, 0.55), "#5a321c")
dk.box((0, 0, DH - 0.075), (DW - 1.18, DD - 0.1, 0.05), "#4a2a18")
dk.done(_attr_mat(rough=0.45, bump=0.06, noise=0.1, scale=4), bevel=0.008, at=OF + V(0.3, 0.9, 0))
def armchair(at, rot=0.0, leather="#6a2a1e", wood="#3a2214", high=False):
    ch_ = MeshBuilder("armchair"); bh = 1.15 if high else 0.85
    ch_.box((0, 0, 0.42), (0.62, 0.58, 0.14), leather)
    ch_.box((0, 0.27, 0.42 + bh / 2), (0.62, 0.12, bh), leather)
    for sx_ in (-1, 1):
        ch_.box((sx_ * 0.33, 0, 0.62), (0.08, 0.56, 0.06), wood); ch_.box((sx_ * 0.33, -0.22, 0.5), (0.06, 0.06, 0.2), wood)
        for sy_ in (-1, 1):
            ch_.box((sx_ * 0.27, sy_ * 0.24, 0.17), (0.06, 0.06, 0.34), wood)
    for k in range(3):
        for j in range(2 if not high else 3):
            ch_.ball((-0.18 + 0.18 * k, 0.205, 0.68 + 0.25 * j), 0.018, "#3a1410", sub=1)
    ch_.box((0, 0.28, 0.42 + bh + 0.04), (0.7, 0.14, 0.08), wood)
    return ch_.done(_attr_mat(rough=0.5, bump=0.08, noise=0.1, scale=6), bevel=0.02, segs=2, at=at, rot=rot)
armchair(OF + V(0.3, 1.78, 0), rot=0, high=True)
armchair(OF + V(1.95, -0.8, 0), rot=165); armchair(OF + V(3.0, -0.3, 0), rot=215)     # visitors' chairs, clear of the people
desk_set(OF + V(-0.45, 1.12, DH), seed=38)
papers(OF + V(0.45, 1.12, DH), n=7, seed=39)
cyl(0.05, 0.36, OF + V(-0.85, 1.22, DH), M("#c9a24a", "gold"), seg=12, name="lamp_stem")
cyl(0.2, 0.12, OF + V(-0.85, 1.22, DH + 0.36), M("#2f6b4a", "glow", emit=1.4), r2=0.12, seg=24, name="lamp_shade")
light("POINT", OF + V(-0.85, 1.12, DH + 0.3), energy=45, color=(1, 0.8, 0.5), radius=0.1, reach=5)
chandelier(OF + V(0.3, 0.6, 3.6), r=0.62, arms=8, drop=0.95, energy=150, seed=41)
# corners: a globe, a flag, plants, a coat stand, an umbrella stand, a side table with a decanter, boxes, a bin
gl_ = MeshBuilder("globe")
gl_.cyl((0, 0, 0.04), 0.22, 0.05, "#3a2214", seg=24); gl_.cyl((0, 0, 0.45), 0.035, 0.8, "#3a2214", seg=10)
for k in range(24):
    a_ = 2 * math.pi * k / 24
    gl_.box((0.29 * math.cos(a_), 0, 1.1 + 0.29 * math.sin(a_)), (0.05, 0.03, 0.025), "#c9a040", ry=-math.degrees(a_))
gl_.done(_attr_mat(rough=0.4, bump=0.03, noise=0.05), bevel=0.004, at=OF + V(-3.35, 2.05, 0), rot=30)
ball(0.26, OF + V(-3.35, 2.05, 1.1), M("#c9b07a", "paint", var=0.25, color2="#6a8a6a"), seg=32, name="globe_ball")
cyl(0.025, 2.6, OF + V(-1.0, 2.45, 0), M("#3a2214", "wood"), seg=8, name="flag_pole")
ball(0.05, OF + V(-1.0, 2.45, 2.62), M("#c9a040", "gold"), seg=10, name="flag_tip")
banner(OF + V(-1.0 + 0.32, 2.42, 2.5), w=0.5, h=1.3, color="#1c1c20", trim="#e6e0d0", emblem="#e6e0d0", rod=False)
for (p_, k_) in ((OF + V(-3.7, 2.3, 0), "pottedPlant"), (OF + V(3.9, -2.6, 0), "pottedPlant"), (OF + V(-3.65, -2.8, 0), "coatRackStanding"),
                 (OF + V(1.75, 1.45, 0), "trashcan"), (OF + V(3.95, 1.75, 0), "sideTableDrawers")):
    kit_model(k_, p_, rot=0, height={"pottedPlant": 1.3, "coatRackStanding": 1.9, "trashcan": 0.4, "sideTableDrawers": 0.7}[k_])
dec = MeshBuilder("decanter")
dec.cyl((0, 0, 0.12), 0.07, 0.22, "#7a2a20", seg=16, r2=0.03); dec.cyl((0, 0, 0.26), 0.02, 0.08, "#7a2a20", seg=10)
for k in range(2):
    dec.cyl((0.14 + 0.09 * k, 0.05, 0.05), 0.03, 0.1, "#d8c8a8", seg=12)
dec.done(_attr_mat(rough=0.1, bump=0, noise=0.03), at=OF + V(3.95, 1.75, 0.7))
for k in range(3):
    box((0.42, 0.32, 0.26), OF + V(3.5 - 0.05 * k, 1.1, 0.26 * k), M(["#8a6a42", "#7a5a3a", "#9a7a4a"][k], "paint", var=0.08), bevel=0.01, rot=(0, 0, 6 * k - 4), name="doc_box")
cyl(0.13, 0.55, OF + V(-3.3, -2.9, 0), M("#5a3a22", "wood"), seg=16, name="umbrella_stand")
for k in range(2):
    cyl(0.018, 0.95, OF + V(-3.33 + 0.06 * k, -2.9, 0.1), M(["#1c1c20", "#4a1a1a"][k]), seg=8, name="umbrella")
# the safe: open box, money inside, a door that swings
SF = OF + V(2.65, 1.95, 0)
SAFE = M("#2f4a40", "metal", rough=0.45)
box((1.0, 0.08, 1.3), SF + V(0, 0.36, 0), SAFE, bevel=0.02, name="safe_back")
for sx in (-1, 1):
    box((0.08, 0.8, 1.3), SF + V(sx * 0.46, 0, 0), SAFE, bevel=0.02, name="safe_side")
box((1.0, 0.8, 0.1), SF, SAFE, bevel=0.02, name="safe_bottom"); box((1.0, 0.8, 0.1), SF + V(0, 0, 1.2), SAFE, bevel=0.02, name="safe_top")
box((0.84, 0.66, 0.04), SF + V(0, 0, 0.62), M("#24463a", "metal"), bevel=0, name="safe_shelf")
box((0.84, 0.02, 1.1), SF + V(0, 0.31, 0.1), M("#1d2a24"), bevel=0, name="safe_inside")
MONEY = M("#9ab07a", "paint", var=0.08)
for zz in (0.1, 0.66):
    for k in range(3):
        for j in range(3):
            box((0.24, 0.13, 0.07), SF + V(-0.27 + k * 0.27, 0.05, zz + j * 0.075), MONEY, bevel=0.005, name="money")
            box((0.05, 0.135, 0.072), SF + V(-0.27 + k * 0.27, 0.05, zz + j * 0.075), PAPER, bevel=0, name="band")
sd = [box((1.0, 0.08, 1.3), SF + V(0, -0.44, 0), SAFE, bevel=0.03, name="safe_door"),
      cyl(0.13, 0.06, SF + V(0.05, -0.5, 0.75), GOLD, axis="Y", seg=20, origin="center", name="dial"),
      box((0.06, 0.06, 0.3), SF + V(0.3, -0.5, 0.62), GOLD, bevel=0.01, name="handle"),
      text3d("SAFE", SF + V(0.0, -0.49, 1.05), size=0.12, mat=GOLD, depth=0.005, name="safe_word")]
safe_door = group(sd, "safe_door_g", at=SF + V(-0.5, -0.44, 0))
t9 = W(9, "Then")
key_move(safe_door, t9 + 0.1, t9 + 0.55, rot=(0, 0, -105), kind="out")
# THE hero prop: the cash box on the desk (riveted iron bands, a gold lock plate, ring handles, notes and gold coins)
CB = OF + V(0.95, 0.72, DH)
t9f = W(9, "from")
strongbox(CB, rot=-8, s=0.85, open_t=t9f + 0.05, open_dur=0.6, coins=70, notes=10, seed=42)
# Voigt takes the money: bundles lift out of the box and stack up on the desk in front of him
for k, tt in enumerate([W(9, "cash"), W(9, "cash") + 0.15, W(9, "box"), W(9, "box") + 0.15]):
    m_ = group([box((0.17, 0.09, 0.05), V(0, 0, 0), MONEY, bevel=0.004, name="cash"),
                box((0.04, 0.092, 0.052), V(0, 0, 0), PAPER, bevel=0, name="cash_band")], "cash_g")
    src = CB + V(-0.08 + 0.05 * k, 0.0, 0.2); dst = CB + V(-0.42, -0.18, 0.003 + 0.052 * k)
    m_.location = src; m_.scale = (0.001,) * 3; m_.keyframe_insert("scale", frame=max(1, fr(tt) - 1))
    m_.scale = (1, 1, 1); m_.keyframe_insert("scale", frame=fr(tt))
    key_move(m_, tt, tt + 0.3, to=dst + V(0, 0, 0), frm=src, kind="inout")
coin_rr = random.Random(77); spill = []
for k in range(16):
    cp_ = CB + V(-0.25 - coin_rr.uniform(0, 0.38), -0.3 + coin_rr.uniform(0, 0.22), 0.0)
    spill += [cyl(0.024, 0.006, cp_, GOLD, seg=20, name="coin"), cyl(0.017, 0.0075, cp_, M("#c99a2e", "gold"), seg=20, name="coin_face")]
    if k % 4 == 0:
        spill += [cyl(0.024, 0.006, cp_ + V(0.004, 0.003, 0.006), GOLD, seg=20, name="coin")]
spill_g = group(spill, "coin_spill")
show_at(spill_g, W(9, "cash") + 0.1, None)
# the receipt and the quill
RC = OF + V(-0.12, 0.6, 0.787)
box((0.34, 0.44, 0.004), RC, PAPER, bevel=0, name="receipt")
text3d("RECEIPT", RC + V(0, 0.16, 0.006), size=0.055, mat=INK, depth=0.001, rot=(0, 0, 0), name="receipt_word")
for k, ln in enumerate(("Received from the town", "treasury of Köpenick,", "16 October 1906:", "the cash box, in full.")):    # round 3: real printed text
    text3d(ln, RC + V(0, 0.1 - k * 0.036, 0.006), size=0.023, mat=INK, depth=0.0008, rot=(0, 0, 0), name="receipt_text")
text3d("Signed:", RC + V(-0.1, -0.07, 0.006), size=0.02, mat=INK, depth=0.0008, rot=(0, 0, 0), name="receipt_text")
t_sig0, t_sig1 = W(9, "signed"), W(9, "name")
sig_pts = [RC + V(-0.12 + 0.24 * (i / 14) + 0.012 * math.cos(i * 2.3), -0.12 + 0.016 * math.sin(i * 2.3), 0.007) for i in range(15)]   # push 2: a looped hand, not a zigzag
for k in range(4):
    seg_ = tube(sig_pts[k * 3:k * 3 + 4], 0.0022, INK, name="signature")
    show_at(seg_, t_sig0 + 0.15 + k * (t_sig1 - t_sig0 - 0.3) / 4, None)
quill = group([cyl(0.006, 0.34, RC + V(0, 0, 0), M("#2e1d14"), seg=6, name="quill_shaft"),       # push 2: a dark dip pen with a gold nib
               cone(0.0075, 0.03, RC + V(0, 0, -0.028), M("#c9a040", "gold"), seg=8, name="quill_nib"),
               prism([(-0.02, 0.1), (0.035, 0.12), (0.01, 0.33), (-0.03, 0.3)], 0.004, RC + V(0, 0, 0), M("#3b2a20"), name="quill_feather")],
              "quill", at=RC)
quill.location = RC + V(-0.12, -0.12, 0.0); quill.rotation_euler = (math.radians(-20), math.radians(25), 0)
q0 = quill.location.copy()
f = fr(t_sig0)
while f <= fr(t_sig1 + 0.1):
    s_ = (f - fr(t_sig0)) / max(1, fr(t_sig1 + 0.1) - fr(t_sig0))
    quill.location = q0 + V(0.24 * s_, 0.025 * math.sin(f * 1.3), 0.004 * abs(math.sin(f * 0.9)))
    quill.keyframe_insert("location", frame=f)
    f += 1
quill.location = q0
# people in the office
t17 = W(6, "and")
ov = char("voigt", OF + V(-1.3, 0.1, 0), face=1, expr="angry")
ov.gesture(W(6, "arrested"), W(7, "Where") - 0.1, "point")
ov.expr(W(7, "Where"), "smug"); ov.turn(W(8, "Voigt") - 0.05, -1)
ov.gesture(W(8, "pointed"), W(8, "That") - 0.1, "point"); ov.expr(W(8, "pointed"), "smug")
ov.turn(t9 - 0.05, 1); ov.walk(t9, t9 + 0.75, OF + V(-0.55, 0.15, 0), hz=1.4)     # v2: walks (a dissolve cannot hide a jump)
ov.expr(W(9, "marks"), "grin"); ov.expr(W(9, "signed"), "smug"); ov.expr(W(9, "warden's"), "whistle")
ov.gag(W(9, "warden's"), W(10, "He") + 0.1, "notes")
mo = char("mayor", OF + V(0.3, 1.5, 0), face=-1, expr="neutral")
mo.expr(W(6, "arrested") + 0.1, "shocked"); mo.gesture(W(6, "arrested") + 0.2, W(7, "Where") - 0.1, "raise")
mo.expr(W(7, "Where"), "angry"); mo.say(*T.line(7)); mo.gesture(W(7, "is"), W(8, "Voigt") - 0.1, "point")
mo.expr(W(8, "That"), "worried"); mo.gag(W(8, "That") + 0.1, W(9, "Then"), "sweat")
mo.expr(W(9, "Then"), "sad"); mo.expr(W(9, "signed"), "worried")
tr_ = char("treasurer", OF + V(3.55, 1.3, 0), face=-1, expr="worried")
tr_.expr(W(9, "took"), "shocked"); tr_.gesture(t9 + 0.1, t9 + 0.6, "reach"); tr_.expr(W(9, "marks"), "sad")
tr_.gag(W(9, "marks"), W(9, "and") + 0.2, "sweat")
for nm, (x, y) in (("grenadier_09", (-2.35, 0.75)), ("grenadier_10", (-2.95, 0.3))):
    g_ = char(nm, OF + V(x, y, 0), face=1, expr="determined")
    g_.expr(W(8, "soldiers"), "smug")
    give_rifle(g_)

# ====================================================================== SH: the secondhand shop (v2 room)
tile_floor(SH + V(0, -0.3, 0), size=(8.2, 7.4), tile=0.38, a="#7e5a38", b="#6e4c2e", grout="#2e2014", var=0.12, seed=61)
carpet(SH + V(-0.5, -0.1, 0.0), size=(2.1, 1.4), color="#7a2a22", border="#2e1c14", trim="#b8893a", pattern="brocade")   # v2 fix: a deep red rug (the blue one read flat purple in the blur)
SHW = "#6f8270"                    # muted sage plaster
SBW = [V(4.0, 2.675, 0), V(-3.8, 2.675, 0)]
SLW = [V(-3.675, 2.8, 0), V(-3.675, -3.6, 0)]
SRW = [V(3.875, -3.6, 0), V(3.875, 2.8, 0)]
plaster(SH + SBW[0], SH + SBW[1], h=3.5, color=SHW)
plaster(SH + SLW[0], SH + SLW[1], h=3.5, color=SHW)
plaster(SH + SRW[0], SH + SRW[1], h=3.5, color=SHW, holes=[(3.8 - 0.65, 0.95, 3.8 + 0.65, 2.8, True)])     # the arched window (s = y + 3.6)
for a_, b_ in (SBW, SLW, SRW):
    panelling(SH + a_, SH + b_, h=1.0, color="#4a2f1b", panel=0.8)
    moulding(SH + a_, SH + b_, 1.0, "chair", color="#3a2414")
    moulding(SH + a_, SH + b_, 3.5, "crown", color="#e6d6b8")
beam_ceiling(SH + V(0, -0.4, 0), size=(7.7, 6.6), z=3.5, color="#3e2616", plaster_col="#d9c8a8", spacing=1.2)
box((2.8, 0.08, 0.55), SH + V(0.7, 2.62, 2.45), M("#2b2420", "planks", scale=0.3), bevel=0.02, name="shop_sign")
text3d("SECONDHAND", SH + V(0.7, 2.56, 2.72), size=0.29, mat=M("#e8c46a", emit=0.25), depth=0.01, name="shop_word")
for x in (-3.1, -0.7):
    cyl(0.03, 1.95, SH + V(x, 2.15, 0), M(PAL["iron"], "metal"), seg=8, name="rack_post")
cyl(0.025, 2.5, SH + V(-3.15, 2.15, 1.9), M(PAL["iron"], "metal"), axis="X", seg=8, name="rack_rail")
coat_cols = ["#6a4b2e", "#3f5e4a", "#22409a", "#7e3b30", "#4b4a6a"]
for k, col in enumerate(coat_cols):
    x = -2.85 + k * 0.48
    tube([SH + V(x - 0.17, 2.15, 1.72), SH + V(x, 2.15, 1.86), SH + V(x + 0.17, 2.15, 1.72)], 0.012, M("#3a3a3a"), name="hanger")
    co = box((0.42, 0.14, 0.86), SH + V(x, 2.15, 0.86), M(col, "fabric"), bevel=0.03, name="coat")
    if k == 2:     # the captain's coat: it goes when the shopkeeper holds it up
        cc = [co, box((0.44, 0.15, 0.1), SH + V(x, 2.14, 1.62), REDC, bevel=0.02, name="collar")]
        for b_ in range(4):
            cc.append(ball(0.022, SH + V(x, 2.07, 1.5 - b_ * 0.16), GOLD, seg=8, name="button"))
        rack_coat = group(cc, "captain_coat_rack")
        show_at(rack_coat, None, W(2, "uniform") - 0.15)
shelf(SH + V(-3.4, 0.3, 0), w=1.6, h=2.2, rot=90, seed=6)
for k, col in enumerate(["#1f1f24", "#6b5b4b", "#26262b"]):
    cyl(0.13, 0.22, SH + V(-3.35, -0.2 + k * 0.4, 2.25), M(col, "fabric"), seg=16, name="hat")
bookcase(SH + V(2.75, 2.42, 0), w=1.5, h=2.3, seed=62, fill=0.8)
for x in (-2.7, -2.3, -1.9):
    for sx in (-0.07, 0.07):
        box((0.11, 0.26, 0.3), SH + V(x + sx, 1.25, 0), M("#1a1a1c", "metal", rough=0.5), bevel=0.03, name="boot")
box((2.8, 0.75, 0.95), SH + V(0.8, 0.9, 0), M("#6b4423", "planks", scale=0.4), bevel=0.02, name="counter")
box((3.0, 0.85, 0.06), SH + V(0.8, 0.9, 0.95), M("#4a2f1b", "wood"), bevel=0.015, name="counter_top")
box((0.42, 0.36, 0.3), SH + V(1.95, 1.0, 1.01), M("#c9a24a", "gold"), bevel=0.03, name="register")
papers(SH + V(-0.05, 1.05, 1.01), n=3, seed=63, spread=0.12)
cyl(0.14, 1.1, SH + V(2.9, 1.9, 0), M("#3a3a3a", "metal"), seg=10, name="form_stand")
ball(0.3, SH + V(2.9, 1.9, 1.35), M("#c98f6b", "fabric"), squash=(1, 0.7, 1.3), seg=16, name="dress_form")
arch_window(SH + V(3.92, 0.2 + 0.0, 0.95), w=1.3, h=1.85, rot=-90, frame="#3a2a1c", glass="#fff1d6", glow=5.0)
drapes(SH + V(3.75, 0.2, 3.1), w=2.1, h=2.9, rot=-90, color="#6e2a24", tieback=0.6, open_k=0.32)
light_shaft(SH + V(3.8, 0.2, 2.0), SH + V(1.6, -0.3, 0.02), w=0.9, w2=1.4, strength=0.3)
light("AREA", SH + V(4.8, 0.2, 2.3), energy=700, color=(1.0, 0.88, 0.66), radius=1.3, reach=12, rot=(0, 62, 0), name="shop_sun")
cyl(0.01, 0.6, SH + V(0.6, 0.5, 2.8), M("#222222"), seg=6, name="cord")
cone(0.28, 0.2, SH + V(0.6, 0.5, 2.62), M("#2f5d4a", "metal"), seg=20, name="lamp_shade")
ball(0.08, SH + V(0.6, 0.5, 2.6), M("#ffe0a0", "glow", emit=8.0), seg=10, name="bulb")
light("POINT", SH + V(0.6, 0.5, 2.5), energy=90, color=(1, 0.8, 0.55), radius=0.1, reach=8)
light("AREA", SH + V(0, -2.4, 3.2), energy=300, color=(1.0, 0.9, 0.78), radius=3.5, reach=12, rot=(25, 0, 0), name="shop_fill")
for sx_ in (-1.6, 0.0):
    sconce(SH + V(sx_, 2.67, 2.1), seed=int(sx_ * 10) + 64)
portrait(SH + V(-2.45, 2.66, 2.55), w=0.6, h=0.45, frame="#8a6a3a", bg="#7a8a9a", coat="#3a4a3a", seed=65)
for (p_, k_, hh) in ((SH + V(-3.2, -2.6, 0), "coatRackStanding", 1.9), (SH + V(3.4, -2.4, 0), "pottedPlant", 1.2),
                     (SH + V(-1.4, 2.35, 0), "cardboardBoxOpen", 0.4), (SH + V(3.35, 1.55, 0), "plantSmall2", 0.5)):
    kit_model(k_, p_, height=hh)
for k in range(3):
    crate(SH + V(-2.9 + 0.05 * k, -1.2, 0.5 * k), s=0.5, rot=10 * k)
# the uniform pieces land on the counter one by one
CT = SH + V(0, 0.8, 1.01)
cap = group([cyl(0.13, 0.1, CT + V(0.25, 0, 0), NAVY, seg=20, name="cap"), cyl(0.135, 0.035, CT + V(0.25, 0, 0.01), REDC, seg=20, name="cap_band"),
             box((0.2, 0.12, 0.02), CT + V(0.25, -0.13, 0.0), INK, bevel=0.005, name="visor")], "cap_g", at=CT + V(0.25, 0, 0))
pop_in(cap, W(2, "piece", 1), 0.3)
coat_f = group([box((0.44, 0.34, 0.1), CT + V(0.68, 0, 0), NAVY, bevel=0.03, name="coat_folded"),
                box((0.44, 0.07, 0.04), CT + V(0.68, 0.12, 0.1), REDC, bevel=0.01, name="coat_collar"),
                box((0.05, 0.36, 0.012), CT + V(0.68, 0, 0.1), REDC, bevel=0, rot=(0, 0, 35), name="coat_sash")] +
               [ball(0.02, CT + V(0.68 + dx, -0.08, 0.1), GOLD, seg=8, name="button") for dx in (-0.12, -0.04, 0.04, 0.12)], "coat_g", at=CT + V(0.68, 0, 0))
pop_in(coat_f, W(2, "piece", 2), 0.3)
boots = group([box((0.11, 0.28, 0.3), CT + V(1.08 + dx, 0, 0), M("#111113", "metal", rough=0.3), bevel=0.03, name="boot") for dx in (-0.08, 0.08)], "boots_g", at=CT + V(1.08, 0, 0))
pop_in(boots, W(2, "secondhand"), 0.3)
tag = group([box((0.24, 0.01, 0.14), CT + V(1.36, -0.14, 0.02), PAPER, bevel=0.003, name="tag"),
             text3d("USED", CT + V(1.36, -0.15, 0.09), size=0.06, mat=M("#b8352b"), depth=0.002, name="tag_word")], "tag_g", at=CT + V(1.36, -0.14, 0))
tag.rotation_euler = (0, 0, math.radians(-12))
pop_in(tag, W(2, "secondhand") + 0.25, 0.25)
sk = char("shopkeeper", SH + V(1.15, 1.65, 0.38), face=-1, expr="smug")     # push 2: on a step behind the counter (read as a head on a block)
box((1.4, 0.9, 0.38), SH + V(1.15, 1.75, 0), M("#4a2f1b", "planks", scale=0.4), bevel=0.02, name="counter_step")
# push 2: the counter is a shop counter, not a bare plank: a bell, a ledger, folded shirts, a hat box and a pair of boots
cyl(0.05, 0.012, SH + V(1.95, 0.72, 1.01), M("#3a2a1a"), seg=20, name="bell_base"); ball(0.045, SH + V(1.95, 0.72, 1.05), M("#c9a040", "gold"), squash=(1, 1, 0.8), seg=16, name="bell")
box((0.3, 0.22, 0.04), SH + V(1.55, 0.95, 1.01), M("#7a2a22"), bevel=0.01, rot=(0, 0, 12), name="ledger")
for k_, c_ in enumerate(("#f0ead8", "#9fb3c8", "#e9d8b8")):
    box((0.34, 0.26, 0.06), SH + V(2.05, 1.05, 1.01 + 0.06 * k_), M(c_, "fabric"), bevel=0.015, rot=(0, 0, 4 * k_ - 4), name="folded_shirt")
cyl(0.17, 0.2, SH + V(-0.35, 1.0, 1.01), M("#b98d5c", "paint"), seg=24, name="hat_box"); cyl(0.18, 0.03, SH + V(-0.35, 1.0, 1.21), M("#8a5a36"), seg=24, name="hat_box_lid")
held_coat = attach([box((0.42, 0.04, 0.62), V(0, 0, 0), NAVY, bevel=0.02, name="coat"), box((0.44, 0.05, 0.1), V(0, -0.005, 0.56), REDC, bevel=0.01, name="collar"),
                    box((0.06, 0.05, 0.62), V(0.14, -0.006, 0), REDC, bevel=0, name="sash")] +
                   [ball(0.02, V(0, -0.03, 0.46 - b_ * 0.12), GOLD, seg=8, name="button") for b_ in range(4)], sk, (0.0, -0.08, 0.42))
show_at(held_coat, W(2, "uniform") - 0.15, W(2, "piece"))
sk.gesture(W(2, "uniform") - 0.2, W(2, "piece"), "hold"); sk.expr(W(2, "piece"), "happy")
sk.expr(W(3, "put"), "shocked")
sv = char("voigt_poor", SH + V(-0.75, 0.2, 0), face=1, expr="neutral")
sv.expr(W(2, "bought"), "happy"); sv.expr(W(2, "uniform"), "grin"); sv.gesture(W(2, "bought"), W(2, "uniform"), "reach")
sv.hide(W(3, "put") + 0.05)
sc_ = char("voigt", SH + V(-0.75, 0.2, 0), face=1, expr="smug")
sc_.show(W(3, "put") + 0.05); sc_.gag(W(3, "put") + 0.1, W(3, "outside"), "sparkle"); sc_.gesture(W(3, "on"), W(3, "outside") + 0.3, "hips")
puff_burst(SH + V(-0.75, 0.2, 0), W(3, "put"), n=14)

# ====================================================================== KB: the barracks street
box((100, 7, 0.06), KB + V(0, 0, 0), M("#8f877c", "cobble", scale=1.0), bevel=0, name="road")
for sy in (-1, 1):
    box((100, 2.2, 0.14), KB + V(0, sy * 4.6, 0), M("#b5ab9c", "stone", scale=0.8), bevel=0.02, name="sidewalk")
for x0, w_ in ((-10.2, 15.6), (10.2, 15.6)):
    box((w_, 0.7, 3.0), KB + V(x0, 6.4, 0), BRICK_Y, bevel=0.03, name="yard_wall")
    box((w_ + 0.1, 0.85, 0.2), KB + V(x0, 6.4, 3.0), STONE, bevel=0.02, name="coping")
for sx in (-1, 1):
    box((0.9, 0.9, 3.8), KB + V(sx * 2.6, 6.4, 0), STONE, bevel=0.04, name="gate_pillar")
    ball(0.34, KB + V(sx * 2.6, 6.4, 4.15), STONE, seg=14, name="pillar_ball")
    # an open iron gate leaf: built around its hinge (local x 0 .. -1.9 * sx), then swung inward
    gate_bars = [box((1.9, 0.06, 0.08), V(-sx * 0.95, 0, z), M(PAL["iron"], "metal"), bevel=0.01, name="gate_rail") for z in (0.4, 2.5)]
    gate_bars += [cyl(0.025, 2.6, V(-sx * (0.1 + k * 0.24), 0, 0.1), M(PAL["iron"], "metal"), seg=6, name="gate_bar") for k in range(8)]
    gl = group(gate_bars, "gate_leaf")
    gl.location = KB + V(sx * 2.1, 6.75, 0.14)
    gl.rotation_euler = (0, 0, math.radians(-80 * sx))
box((40, 22, 0.05), KB + V(0, 17, 0), M("#c9b48a", "sand"), bevel=0, name="yard")
box((34, 10, 10), KB + V(0, 21, 0), BRICK_Y, bevel=0.06, name="barracks")
prism([(-5.4, 9.9), (5.4, 9.9), (0, 13.6)], 34.6, KB + V(0, 21, 0), SLATE, axis="X", name="barracks_roof")
for z in (3.3, 6.6):
    box((34.2, 10.2, 0.25), KB + V(0, 21, z), CREAM, bevel=0.02, name="band")
for z in (1.2, 4.2, 7.3):
    for x in range(-15, 16, 3):
        if z == 1.2 and abs(x) < 2:
            continue
        window(KB + V(x, 16, z), w=0.9, h=1.5, frame="#efe4cc")
door(KB + V(0, 15.98, 0), w=1.8, h=2.6, color="#3a2a1a", frame="#efe4cc")
_fl = flag(KB + V(6.5, 9.5, 0.05), h=8.0, color="#151515")       # push 2: the imperial black, white and red, not grey stripes
for k_, c_ in enumerate(("#f2f2f2", "#c0392b")):
    _b = plane((1.0, 0.217), (KB.x + 6.5 + 0.5, KB.y + 9.5 - 0.003 * (k_ + 1), 0.05 + 8.0 - 0.38 - 0.217 * k_), M(c_, "fabric"), rot=(90, 0, 0), name="flag", subdiv=6)
    _w = _b.modifiers.new("wave", "WAVE"); _w.height = 0.06; _w.width = 0.5; _w.speed = 0.08; _w.use_normal = False; _w.use_x = True; _w.use_y = False
STRIPE = M("#151515", "stripes", color2="#f2f2f2", scale=0.5)
for sx in (-1, 1):
    bx = KB + V(sx * 4.0, 5.2, 0.14)
    box((1.1, 1.1, 2.3), bx, STRIPE, bevel=0.03, name="sentry_box")
    prism([(-0.7, 0), (0.7, 0), (0, 0.55)], 1.3, bx + V(0, 0, 2.3), M("#151515", "paint"), name="sentry_roof")
for x in (-14, -4, 6, 16):
    tree(KB + V(x, -4.6, 0.14), kind="round", h=5.0, seed=int(x + 50))
for x in (-9, 1, 11):
    lamp_post(KB + V(3.6 if x == 1 else x, -4.0, 0.14), lit=False)     # v2: x=1 stood in the barracks crane path
bench(KB + V(-6.5, -4.9, 0.14), rot=180)
house_row(KB + V(-46, 9.4, 0), n=5, seed=13, lit=True)
house_row(KB + V(34, -12.6, 0), n=14, facing=180, seed=14, lit=True)
terrain(KB + V(0, 0, -0.4), size=(300, 300), hills=0.6, seed=6)
ground(KB, size=(150, 70))
mountains(KB, n=10, h=(16, 30), seed=7, color="#c3a3b6"); clouds(KB, n=14, radius=95, height=(24, 38), seed=8, color="#fbe0cf")
scatter(KB + V(0, -8.0, 0), size=(100, 4.0), n=380, seed=15)
# the coat on a stand (the mechanism shot)
CS = KB + V(9.6, -1.9, Z)
COATB = M("#2f56d4", "paint", rough=0.7)
cst = [cyl(0.04, 1.45, CS, RWOOD, seg=8, name="stand_post"), cyl(0.24, 0.05, CS, RWOOD, seg=16, name="stand_foot"),
       cyl(0.025, 0.6, CS + V(-0.3, 0, 1.38), RWOOD, axis="X", seg=8, name="stand_bar"),
       box((0.48, 0.16, 0.72), CS + V(0, 0, 0.7), COATB, bevel=0.06, name="stand_coat"),
       box((0.5, 0.17, 0.11), CS + V(0, 0, 1.33), REDC, bevel=0.03, name="stand_collar"),
       box((0.06, 0.012, 0.66), CS + V(0.0, -0.088, 0.72), REDC, bevel=0, rot=(0, 32, 0), name="stand_sash"),
       box((0.5, 0.17, 0.06), CS + V(0, 0, 0.82), INK, bevel=0.01, name="stand_belt"),
       cyl(0.16, 0.12, CS + V(0, 0, 1.5), COATB, seg=20, name="stand_cap"), cyl(0.165, 0.04, CS + V(0, 0, 1.51), REDC, seg=20, name="stand_band"),
       box((0.22, 0.14, 0.025), CS + V(0, -0.16, 1.5), INK, bevel=0.005, name="stand_visor")]
cst += [ball(0.025, CS + V(-0.06, -0.085, 1.15 - k * 0.14), GOLD, seg=8, name="button") for k in range(4)]
cst += [box((0.12, 0.05, 0.03), CS + V(sx * 0.27, 0, 1.36), GOLD, bevel=0.005, name="epaulette") for sx in (-1, 1)]
coat_stand = group(cst, "coat_stand")
t13i = W(13, "In")
show_at(coat_stand, on_cut(W(13, "Nobody")), None)
# A: four soldiers march past Voigt, he barks, they follow
t4h, t4f = W(4, "He"), W(4, "followed")
kb4 = []
kv = char("voigt", KB + V(2.2, 3.55, 0.14), face=-1, expr="smug")
kv.gesture(W(3, "outside"), W(4, "Four") - 0.2, "hips")
kv.expr(t4h, "angry"); kv.gesture(t4h + 0.05, t4f - 0.1, "point"); kv.gag(t4h + 0.05, t4f, "exclaim")
kv.turn(t4f - 0.05, 1); kv.expr(t4f, "smug"); kv.walk(t4f, W(5, "He") + 0.1, KB + V(4.0, 3.35, 0.14), hz=1.3)
window_vis(kv, W(3, "outside"), W(5, "He") + 0.2)
for i, nm in enumerate(soldier_names(1, 4)):
    xe = 1.8 - 1.0 * i
    s = char(nm, KB + V(xe - 4.8, 1.0, Z), face=1, expr="neutral")
    s.walk(W(3, "outside") - 0.1, t4h + 0.15, KB + V(xe, 1.0, Z), phase=0.0, hz=1.3)
    s.expr(t4h + 0.1, "shocked"); s.gesture(t4h + 0.4, t4f - 0.1, "salute"); s.expr(t4h + 0.45, "determined")
    s.walk(t4f + 0.05, W(5, "He") + 0.2, KB + V(xe + 1.3, 1.0, Z), phase=0.0, hz=1.3)
    window_vis(s, W(3, "outside"), W(5, "He") + 0.2, props=[give_rifle(s)])
    kb4.append(s)
# B: "Nobody had asked who he was": one soldier almost asks
t13 = W(13, "Nobody")
bv = char("voigt", KB + V(-21.4, 1.2, Z), face=1, expr="smug")
bv.walk(t13 - 0.1, t13 + 0.55, KB + V(-20.7, 1.2, Z), hz=1.3)
bv.turn(t13 + 0.75, -1); bv.expr(t13 + 0.75, "angry"); bv.gesture(t13 + 0.8, t13i - 0.3, "point")
window_vis(bv, t13, t13i)
for i, nm in enumerate(soldier_names(5, 8)):
    p0 = KB + V(-22.6 - 1.0 * i, 1.0 + 0.15 * (i % 2), Z)
    s = char(nm, p0, face=1, expr="happy")
    s.walk(t13 - 0.1, t13 + 0.55, p0 + V(0.7, 0, 0), phase=0.0, hz=1.3)
    if i == 0:
        s.expr(t13 + 0.15, "worried"); s.gag(t13 + 0.15, t13 + 0.95, "question")
        s.expr(t13 + 0.95, "shocked"); s.gesture(t13 + 1.05, t13i, "salute"); s.expr(t13 + 1.15, "determined")
    else:
        s.expr(t13 + 0.9, "determined"); s.gesture(t13 + 1.1, t13i, "salute")
    window_vis(s, t13, t13i)
# C: soldiers salute the empty coat
t13c = W(13, "coat")
for i, nm in enumerate(soldier_names(1, 4)):
    xe = 8.6 - 0.8 * i
    p0 = KB + V(xe - 1.6, -1.75, Z)
    s = char(nm, p0, face=1, expr="determined")
    s.walk(t13i - 0.1, t13c - 0.15, KB + V(xe, -1.75, Z), phase=0.0, hz=1.3)
    s.gesture(t13c - 0.05, W(14, "He") + 0.3, "salute"); s.expr(W(13, "proof"), ["determined", "happy", "determined", "smug"][i])
    window_vis(s, t13i, W(14, "He"), props=[give_rifle(s)])

# ====================================================================== RG: the shooting range
terrain(RG, size=(220, 220), hills=0.8, seed=8)
box((28, 3.4, 0.05), RG + V(0, 0.8, 0), M("#a08560", "dirt"), bevel=0, name="firing_line")
for k in range(6):
    x = -6.25 + k * 2.5
    tb = RG + V(x, 16, 0)
    for sx in (-0.45, 0.45):
        box((0.1, 0.1, 1.3), tb + V(sx, 0.05, 0), RWOOD, name="target_post")
    cyl(0.62, 0.06, tb + V(0, 0, 1.75), M("#f4ecd8"), axis="Y", seg=32, origin="center", name="target")
    for r_, dy, col in ((0.46, -0.035, "#c0392b"), (0.3, -0.045, "#f4ecd8"), (0.14, -0.055, "#c0392b")):
        cyl(r_, 0.02, tb + V(0, dy, 1.75), M(col), axis="Y", seg=32, origin="center", name="ring")
box((32, 4, 3.2), RG + V(0, 19.6, 0), M("#8a6a48", "dirt"), bevel=0.2, name="berm")
box((32, 4.2, 0.3), RG + V(0, 19.6, 3.1), M(PAL["grass"], "grass"), bevel=0.1, name="berm_top")
house(RG + V(-12, 5.5, 0), w=4.0, d=3.2, h=2.8, wall="#c9a46a", roof=PAL["roof_slate"], chimney=False)
flag(RG + V(9.5, 3.5, 0), h=4.5, color="#c0392b")
bench(RG + V(9.4, -2.3, 0.05))     # v2: out of the range shot sightline
for k in range(3):
    rf = group(rifle_parts(), "rack_rifle")
    rf.location = RG + V(8.9 + k * 0.4, -2.1, 0.5); rf.rotation_euler = (math.radians(-18), 0, 0)
fence(RG + V(-15, -7.5, 0), RG + V(15, -7.5, 0))     # round 3: back out of the orbiting range camera
for (x, y) in [(-16, 8), (-18, 14), (14, 9), (17, 15), (-8, 26), (6, 27), (20, 24)]:
    tree(RG + V(x, y, 0), kind="pine" if x % 2 else "round", h=5.5, seed=int(abs(x * 7 + y)))
scatter(RG + V(0, 6, 0), size=(40, 16), n=420, seed=17, avoid=[(-14, -0.9, 14, 2.5)])
mountains(RG, n=10, h=(18, 34), seed=9, color="#c3a3b6"); clouds(RG, n=14, radius=95, height=(24, 38), seed=13, color="#fbe0cf")
# round 3: a tree line and a town skyline behind the berm, a guard hut, and grass with real blades where the camera looks
_rr = rnd(77)
for k in range(22):
    x = -33 + k * 3.0 + _rr.uniform(-0.8, 0.8)
    tree(RG + V(x, 24.5 + _rr.uniform(-1.5, 2.5), 0), kind="pine" if k % 3 else "round", h=_rr.uniform(6.0, 9.5), seed=300 + k)
skyline(RG, n=26, dist=(70, 105), seed=507, gap=(122, 148))     # push 3: no spire behind the captain's head
house(RG + V(15.5, 12.0, 0), w=3.6, d=3.0, h=2.9, wall="#b98d5c", roof=PAL["roof_red"], chimney=True, seed=71)
for k in range(5):
    crate(RG + V(11.6 + 0.75 * (k % 3), 5.6 + 0.8 * (k // 3), 0.05), s=0.7, rot=_rr.uniform(-15, 15))
scatter(RG + V(4, -2.5, 0), size=(30, 20), n=2600, kinds=("tuft", "tuft", "tuft", "flower", "pebble"), seed=18,
        avoid=[(-14, -1000.9, 14, -997.5)])
t5 = W(5, "He"); t5r = W(5, "range")
rv = char("voigt", RG + V(5.4, -0.4, 0.05), face=-1, expr="determined")
rv.walk(t5 - 0.1, t5 + 0.9, RG + V(4.0, -0.4, 0.05), hz=1.2)
rv.expr(W(5, "grabbed"), "angry"); rv.gesture(W(5, "six"), W(5, "and") + 0.2, "point"); rv.gag(W(5, "six"), W(5, "range"), "exclaim")
rv.expr(t5r, "smug")
for i, nm in enumerate(soldier_names(5, 10)):
    x = -3.6 + 1.2 * i
    s = char(nm, RG + V(x, 1.3 - 0.25 * (i % 2), 0.05), face=1 if i % 2 else -1, expr="neutral")
    s.expr(W(5, "six"), "shocked"); s.turn(W(5, "more"), 1)
    s.gesture(t5r - 0.15 + 0.04 * i, W(5, "and") + 0.3, "salute"); s.expr(t5r, "determined")
    give_rifle(s)

# ====================================================================== TN: the train to Köpenick
terrain(TN + V(0, 0, -0.4), size=(260, 260), hills=0.9, seed=12)
ground(TN, size=(200, 80))
rails(TN + V(-90, 0, 0), TN + V(90, 0, 0))
box((180, 26, 0.06), TN + V(0, 19, 0), M("#d9b44a", "grass", scale=2), bevel=0, name="wheat")
box((180, 20, 0.06), TN + V(0, -16, 0), M(PAL["grass"], "grass", scale=3), bevel=0, name="meadow")
poles = [x for x in range(-84, 85, 14) if abs(x) > 12]          # telegraph line behind the track, gap at the station
for x in poles:
    cyl(0.1, 6.0, TN + V(x, 5.2, 0), RWOOD, seg=8, name="tele_pole")
    box((0.08, 1.2, 0.08), TN + V(x, 5.2, 5.7), RWOOD, name="tele_bar")
for a_, b_ in zip(poles, poles[1:]):
    if b_ - a_ != 14:
        continue
    for dy in (-0.45, 0.45):
        tube([TN + V(a_ + 14 * i / 8, 5.2 + dy, 5.82 - 0.45 * 4 * (i / 8) * (1 - i / 8)) for i in range(9)], 0.012, M("#222222"), name="wire")
for (x, y, kd) in [(-30, 12, "round"), (-24, 14, "round"), (-6, 13, "pine"), (8, 12, "round"), (30, 13, "round"), (44, 12, "pine"), (-46, -10, "round"), (20, -12, "round")]:
    tree(TN + V(x, y, 0), kind=kd, h=6.0, seed=int(abs(x * 3 + y)))
house(TN + V(-22, 32, 0), w=7, d=5, h=3.2, wall="#e6c88f", roof=PAL["roof_red"], seed=3)
WM = TN + V(-40, 30, 0)
cyl(1.6, 8.0, WM, M("#efe4cc", "paint"), r2=1.0, seg=12, name="windmill"); cone(1.3, 2.0, WM + V(0, 0, 8.0), M("#7a4a3a"), seg=12, name="windmill_cap")
blades = group([box((0.5, 0.08, 6.0), WM + V(0, -1.3, 8.0 - 3.0), RWOOD, bevel=0, origin="bottom", name="blade"),
                box((6.0, 0.08, 0.5), WM + V(0, -1.3, 8.0), RWOOD, bevel=0, origin="center", name="blade")], "blades", at=WM + V(0, -1.3, 8.0))
key_move(blades, W(5, "and") - 0.3, W(6, "He") + 0.2, rot=(0, 90, 0), kind="linear")
# the station: the train stops with its first wagon beside the platform
box((18, 8.0, 0.9), TN + V(0, 5.8, 0), STONE, bevel=0.04, name="platform")
box((18.1, 0.3, 0.12), TN + V(0, 1.95, 0.9), M("#e8e0cc", "stone", scale=0.6), bevel=0.02, name="platform_edge")
house(TN + V(0.5, 7.2, 0.9), w=7.0, d=4.0, h=3.2, wall="#d9b38c", roof=PAL["roof_slate"], seed=8, chimney=True)
sign("KÖPENICK", TN + V(-5.2, 2.6, 2.3), w=3.0, h=0.7, board="#1c2e4a", ink="#f4ecd8")
for x in (-8.0, 6.5):
    lamp_post(TN + V(x, 2.6, 0.9), lit=False)
bench(TN + V(4.6, 3.3, 0.9)); barrel(TN + V(-7.2, 4.4, 0.9)); crate(TN + V(-6.3, 4.6, 0.9), s=0.6, rot=12)
mountains(TN, n=10, h=(16, 30), seed=13, color="#c3a3b6"); clouds(TN, n=14, radius=95, height=(24, 38), seed=14, color="#fbe0cf")
scatter(TN + V(0, -8, 0), size=(80, 8), n=260, seed=19, avoid=[(-90, -2.2, 90, 2.2)])
for k_, x_ in enumerate((-13.0, -9.5, -5.5, -2.0, 2.2, 6.5)):      # v2: bushes beside the track whip past the riding camera
    bush(TN + V(x_, -3.3 - 0.3 * (k_ % 2), 0), r=0.55, seed=90 + k_)


def train_parts(o):
    LOCO = M("#26282d", "metal", rough=0.45); TRED = M("#b8352b", "paint"); GRN = M("#3f6e4f", "planks", scale=0.35)
    p = [box((5.6, 1.6, 0.35), o + V(-2.8, 0, 0.55), LOCO, name="chassis"),
         cyl(0.75, 3.6, o + V(-4.0, 0, 1.65), LOCO, axis="X", seg=24, name="boiler"),
         cyl(0.78, 0.35, o + V(-0.5, 0, 1.65), M("#3a3d44", "metal"), axis="X", seg=24, name="smokebox"),
         cyl(0.22, 1.1, o + V(-1.0, 0, 2.3), LOCO, r2=0.32, seg=16, name="stack"),
         ball(0.32, o + V(-2.3, 0, 2.35), GOLD, seg=14, name="dome"),
         box((1.6, 1.7, 1.7), o + V(-4.8, 0, 0.9), TRED, bevel=0.04, name="cab"),
         box((1.9, 1.9, 0.12), o + V(-4.8, 0, 2.6), LOCO, bevel=0.02, name="cab_roof"),
         prism([(-0.1, 0.0), (0.55, 0.0), (-0.1, 0.55)], 1.5, o + V(0, 0, 0.25), TRED, name="cowcatcher"),
         cyl(0.15, 0.25, o + V(-0.35, 0, 2.3), GOLD, axis="X", seg=12, name="headlamp")]
    for sy in (-1, 1):
        p.append(box((0.6, 0.04, 0.6), o + V(-4.8, sy * 0.86, 1.6), M("#1c1c1f"), bevel=0, name="cab_window"))
        for x in (-0.9, -2.2, -3.5):
            p.append(cyl(0.5, 0.12, o + V(x, sy * 0.82, 0.5), TRED, axis="Y", seg=20, origin="center", name="wheel"))
    for wx in (-8.3, -12.9):
        p.append(box((4.2, 1.9, 0.2), o + V(wx, 0, 0.75), RWOOD, bevel=0.02, name="wagon_floor"))
        for sy in (-1, 1):
            p.append(box((4.2, 0.1, 0.75), o + V(wx, sy * 0.92, 0.95), GRN, bevel=0.02, name="wagon_side"))
            for dx in (-1.3, 1.3):
                p.append(cyl(0.42, 0.1, o + V(wx + dx, sy * 0.86, 0.42), M("#2a2c31", "metal"), axis="Y", seg=18, origin="center", name="wheel"))
        for dx in (-2.05, 2.05):
            p.append(box((0.1, 1.9, 0.75), o + V(wx + dx, 0, 0.95), GRN, bevel=0.02, name="wagon_end"))
    return p


ta, tb_, tc_ = W(5, "and") - 0.3, W(5, "town"), W(6, "He") + 0.1
D1 = 18.0
D2 = (D1 / (tb_ - ta)) * (tc_ - tb_) / 3.0     # an ease-out (1 - (1 - s)^3) that starts at the same speed


def xf(t):
    if t <= ta: return -16.0
    if t <= tb_: return -16.0 + D1 * (t - ta) / (tb_ - ta)
    s_ = min(1.0, (t - tb_) / (tc_ - tb_))
    return -16.0 + D1 + D2 * (1 - (1 - s_) ** 3)


TRZ = 0.25
train = group(train_parts(TN + V(0, 0, TRZ)), "train", at=TN + V(0, 0, TRZ))
train.location = TN + V(-16, 0, TRZ)
key_move(train, ta, tb_, to=TN + V(xf(tb_), 0, TRZ), kind="linear")
key_move(train, tb_, tc_, to=TN + V(xf(tc_), 0, TRZ), kind="out")
t_ = ta
k_ = 0
while t_ < tc_ - 0.2:
    sp = TN + V(xf(t_) - 1.0, 0, TRZ + 3.45)
    b = ball(0.3, sp, PUFF, seg=10, name="steam")
    b.scale = (0.001,) * 3; b.keyframe_insert("scale", frame=max(1, fr(t_) - 1))
    b.scale = (0.35,) * 3
    key_move(b, t_, t_ + 0.9, to=sp + V(-1.6, 0.5, 2.0), scale=(1.7, 1.7, 1.7), frm=sp, kind="out")
    b.scale = (0.001,) * 3; b.keyframe_insert("scale", frame=fr(t_ + 0.95))
    t_ += 0.16; k_ += 1
riders = [("voigt", -6.8, 0.0)] + [(nm, -7.7 - 0.85 * (i % 3), (-0.4 if i % 2 else 0.4) * 0) for i, nm in enumerate(soldier_names(1, 3))]
riders += [(nm, -11.4 - 0.9 * i, 0.0) for i, nm in enumerate(soldier_names(4, 7))]
for j, (nm, dx, dy) in enumerate(riders):
    p0 = TN + V(-16 + dx, dy + (0.25 if j % 2 else -0.25), TRZ + 0.95)
    c = char(nm, p0, face=1, expr="happy" if nm == "voigt" else "determined")
    c.move(ta, tb_, p0 + V(xf(tb_) + 16, 0, 0), kind="linear")
    c.move(tb_, tc_, p0 + V(xf(tc_) + 16, 0, 0), kind="out")
    if nm == "voigt":
        train_v = c
        c.expr(W(5, "Berlin"), "smug"); c.gesture(W(5, "train"), W(5, "Berlin"), "point")
    elif j % 3 == 0:
        c.expr(W(5, "Berlin"), "happy")

# ====================================================================== BS: a Berlin street (prison gate, passport office)
box((110, 7, 0.06), BS, M("#8f877c", "cobble", scale=1.0), bevel=0, name="road")
for sy in (-1, 1):
    box((110, 2.2, 0.14), BS + V(0, sy * 4.6, 0), M("#b5ab9c", "stone", scale=0.8), bevel=0.02, name="sidewalk")
PRIS = wallify(M("#8d8a84", "stone", scale=1.0, key="wall_prison"))
box((12, 1.0, 5.2), BS + V(-16.0, 6.5, 0), PRIS, bevel=0.04, name="prison_wall")
box((10, 1.0, 5.2), BS + V(1.0, 6.5, 0), PRIS, bevel=0.04, name="prison_wall")
for gx in (-9.0, -3.0):
    box((2.0, 2.0, 7.0), BS + V(gx, 6.5, 0), PRIS, bevel=0.04, name="gate_tower")
    for k in range(3):
        for sx_, sy_ in ((-0.75 + 0.75 * k, -0.85),):
            box((0.42, 0.3, 0.45), BS + V(gx + sx_, 6.5 + sy_, 7.0), PRIS, bevel=0.02, name="merlon")
box((4.0, 1.2, 1.7), BS + V(-6, 6.5, 4.3), PRIS, bevel=0.03, name="gate_arch")
box((2.6, 0.08, 0.6), BS + V(-6, 5.86, 4.75), M("#2b2420"), bevel=0.02, name="prison_plaque")
text3d("PRISON", BS + V(-6, 5.8, 5.05), size=0.42, mat=M("#e8e0cc", emit=0.2), depth=0.01, name="prison_word")
LEAF = M("#5a3a22", "planks", scale=0.3)
leaves = []
for hx, cx_, sgn in ((-8.0, -7.0, 1), (-4.0, -5.0, -1)):
    lp = [box((2.0, 0.16, 4.2), BS + V(cx_, 6.0, 0), LEAF, bevel=0.02, name="gate_leaf")]
    for zz in (0.8, 2.1, 3.4):
        lp.append(box((2.0, 0.2, 0.12), BS + V(cx_, 5.98, zz), M(PAL["iron"], "metal"), bevel=0.01, name="leaf_band"))
    g_ = group(lp, "leaf", at=BS + V(hx, 6.0, 0))
    leaves.append((g_, sgn))
box((14, 10, 0.05), BS + V(-6, 12, 0), M("#a49a88", "dirt"), bevel=0, name="prison_yard")
box((14, 7, 9), BS + V(-6, 16.5, 0), wallify(M("#6f6c68", "brick", scale=0.8, key="wall_prison_block")), bevel=0.05, name="prison_block")
for z in (2.0, 5.2):
    for x in range(-11, 0, 2):
        box((0.6, 0.06, 0.9), BS + V(x, 12.97, z), M("#1c1c1f"), bevel=0, name="cell_window")
        for b_ in range(3):
            cyl(0.02, 0.9, BS + V(x - 0.18 + b_ * 0.18, 12.92, z), M(PAL["iron"], "metal"), seg=6, name="bar")


def leaves_to(t0, t1, ang):
    for g_, sgn in leaves:
        key_move(g_, t0, t1, rot=(0, 0, ang * sgn), kind="out" if ang else "in")


leaves_to(W(1, "You") - 0.1, W(1, "You") + 0.35, 100)
leaves_to(W(1, "fifty-seven") + 0.25, W(1, "fifty-seven") + 0.6, 0)
leaves_to(W(14, "He") - 0.1, W(14, "He") + 0.35, 100)
# the passport office (window opening built from four wall pieces)
FAC = M("#d9c7a5", "paint", var=0.1)
box((3.9, 0.4, 8), BS + V(11.95, 4.2, 0), FAC, bevel=0.02, name="office_wall")
box((5.9, 0.4, 8), BS + V(19.05, 4.2, 0), FAC, bevel=0.02, name="office_wall")
box((2.2, 0.4, 1.0), BS + V(15, 4.2, 0), FAC, bevel=0.0, name="office_wall")
box((2.2, 0.4, 5.6), BS + V(15, 4.2, 2.4), FAC, bevel=0.0, name="office_wall")
box((12, 0.3, 8), BS + V(16, 8.0, 0), M("#b88a5a", "paint"), bevel=0, name="office_back")
for sx in (10.15, 21.85):
    box((0.3, 4.0, 8), BS + V(sx, 6.0, 0), FAC, bevel=0, name="office_side")
box((12, 4.2, 0.3), BS + V(16, 6.0, 8), FAC, bevel=0.02, name="office_roofslab")
prism([(-2.6, 8.2), (2.6, 8.2), (0, 10.4)], 12.4, BS + V(16, 6.0, 0), SLATE, axis="X", name="office_roof")
shelf(BS + V(15, 7.75, 0), w=2.4, h=2.6, seed=9)
light("POINT", BS + V(15, 6.2, 2.6), energy=70, color=(1, 0.85, 0.6), radius=0.15, reach=6)
box((2.6, 0.7, 0.1), BS + V(15, 4.0, 0.95), STONE, bevel=0.02, name="sill")
box((3.8, 0.1, 0.72), BS + V(15, 3.95, 4.3), M("#1f3d2f", "paint"), bevel=0.02, name="office_sign")
text3d("PASSPORT OFFICE", BS + V(15, 3.88, 4.66), size=0.3, mat=M("#f4ecd8", emit=0.25), depth=0.008, name="office_word")
for x in (12.0, 18.0, 20.6):
    window(BS + V(x, 4.0, 5.4), w=1.0, h=1.5, frame="#efe4cc")
window(BS + V(18.6, 4.0, 1.2), w=1.2, h=1.6, frame="#efe4cc")
shutter = box((2.3, 0.06, 1.45), BS + V(15, 3.97, 2.45), M("#7b7f86", "stripes", color2="#5d6168", scale=0.08), bevel=0.01, name="shutter")
t_pp = W(1, "passport")
key_move(shutter, t_pp + 0.05, t_pp + 0.22, to=shutter.location - V(0, 0, 1.45), kind="in")
house_row(BS + V(23, 8.6, 0), n=7, seed=21, lit=True)
house_row(BS + V(-48, 8.6, 0), n=4, seed=22, lit=True)
for x in (-16, -1, 9, 26, 36):
    lamp_post(BS + V(x, 4.4, 0.14), lit=True)
for x in (-12, 4, 30):
    tree(BS + V(x, -4.7, 0.14), kind="round", h=5.0, seed=int(abs(x) + 70))
LIT = BS + V(33.5, -3.4, 0.14)
cyl(0.7, 2.8, LIT, M("#2f4a3a", "paint"), seg=24, name="ad_column")
for k, col in enumerate(["#e8c46a", "#c0392b", "#f4ecd8", "#5bc0de"]):
    a = k * 1.57
    box((0.6, 0.05, 0.9), LIT + V(math.sin(a) * 0.71, -math.cos(a) * 0.71, 1.1), M(col), rot=(0, 0, math.degrees(a)), bevel=0.01, name="poster")
cyl(0.8, 0.2, LIT + V(0, 0, 2.8), M("#2f4a3a", "metal"), seg=24, name="ad_rim"); ball(0.65, LIT + V(0, 0, 2.95), M("#2f4a3a", "metal"), squash=(1, 1, 0.6), seg=20, name="ad_dome")
barrel(BS + V(8.2, 4.7, 0.14)); crate(BS + V(22.6, 4.9, 0.14), s=0.6)
house_row(BS + V(40, -12.6, 0), n=16, facing=180, seed=23, lit=True)
scatter(BS + V(0, -8.0, 0), size=(100, 4.0), n=380, seed=24)
terrain(BS + V(0, 0, -0.4), size=(300, 300), hills=0.6, seed=9)
ground(BS, size=(150, 70))
box((4.2, 1.7, 0.06), BS + V(-6, 6.4, 0), M("#a49a88", "cobble", scale=0.8), bevel=0, name="gate_floor")
box((11.4, 3.7, 0.05), BS + V(16, 6.1, 0), M("#7a5432", "planks", scale=0.4), bevel=0, name="office_floor")
mountains(BS, n=10, h=(16, 30), seed=15, color="#c3a3b6"); clouds(BS, n=14, radius=95, height=(24, 38), seed=16, color="#fbe0cf")
# 1: out of prison, to the passport window
t1 = W(1, "You"); t1f = W(1, "fifty-seven"); t1a = W(1, "and")
pv = char("voigt_poor", BS + V(-6, 6.7, Z), face=1, expr="sad")
pv.walk(t1 + 0.1, ce(t1f), BS + V(-6, 5.1, Z), hz=1.2)
tele(pv, t1f, BS + V(-4.7, 1.7, Z))
pv.walk(ct(t1f), ce(t1a), BS + V(-2.5, 1.7, Z), hz=1.2)
pv.expr(t1 + 0.4, "neutral"); pv.expr(W(1, "prison"), "worried"); pv.gesture(W(1, "just"), W(1, "and") - 0.1, "shrug")
tele(pv, t1a, BS + V(13.55, 2.5, Z))
pv.expr(t1a, "neutral"); pv.gesture(t1a + 0.05, t_pp, "point"); pv.expr(t_pp + 0.2, "shocked"); pv.gag(t_pp + 0.25, W(2, "So"), "sweat")
window_vis(pv, None, W(2, "So"))
clerk = char("clerk", BS + V(15.0, 5.3, 0.0), face=-1, expr="neutral")
clerk.expr(t1a + 0.1, "smug"); clerk.say(t1a + 0.1, t_pp + 0.1)
# 12: caught at dusk
t12 = W(12, "Ten"); t12c = W(12, "caught"); t12b = W(12, "But")
av = char("voigt_poor", BS + V(-1.6, 1.3, Z), face=1, expr="whistle")
av.walk(t12 - 0.1, t12c - 0.1, BS + V(-0.1, 1.3, Z), hz=1.2)
av.expr(t12c - 0.05, "shocked"); av.gesture(t12c, t12b + 0.3, "raise"); av.gag(t12c, t12b + 0.3, "sweat")
window_vis(av, t12, t12b)
for nm, x0, x1, fc in (("police_01", 3.1, 0.95, -1), ("police_02", -3.9, -1.15, 1)):
    pc = char(nm, BS + V(x0, 0.9, Z), face=fc, expr="determined")
    pc.walk(t12 - 0.1, t12c, BS + V(x1, 0.95, Z), hz=1.9)
    pc.gesture(t12c, t12b + 0.3, "hold" if fc < 0 else "point"); pc.expr(t12c + 0.2, "smug")
    window_vis(pc, t12, t12b)
# 12: the newspapers
t12w = W(12, "world"); t12k = W(12, "and")
for i, (nm, x, y, fc) in enumerate([("crowd_01", 22.8, 2.4, 1), ("crowd_02", 24.0, 1.4, -1), ("crowd_03", 25.6, 2.7, 1),
                                     ("crowd_04", 27.0, 1.5, -1), ("crowd_05", 28.6, 2.6, 1), ("crowd_06", 30.0, 1.7, -1)]):
    nc = char(nm, BS + V(x, y, Z), face=fc, expr="neutral")
    pp_ = give_paper(nc, "CAPTAIN!")
    nc.gesture(t12b - 0.2, t12k + 0.3, "hold")
    nc.expr(W(12, "story") + 0.12 * i, "laugh"); nc.bounce(W(12, "story") + 0.12 * i, t12k + 0.3, amp=0.03, hz=4.5)
    nc.tilt(W(12, "went") + 0.1 * i, t12k + 0.3, 10 * fc)
    window_vis(nc, t12b, t12k, props=[pp_])
nb_ = char("newsboy", BS + V(26.5, 0.2, Z), face=1, expr="grin")
npap = attach(paper_parts("EXTRA!"), nb_, (0.5, -0.08, 0.92))
nb_.gesture(t12b - 0.2, t12k + 0.3, "point"); nb_.say(t12b + 0.1, t12k)
window_vis(nb_, t12b, t12k, props=[npap])
for k in range(5):
    fp = box((0.42, 0.01, 0.3), BS + V(24 + k * 1.3, 0.0, 2.6), PAPER, bevel=0, name="flying_paper")
    fp.rotation_euler = (math.radians(70), 0, math.radians(20 * k))
    key_move(fp, t12b, t12k, to=fp.location + V(0.8, -0.5, 1.6 + 0.3 * k), rot=(160 + 30 * k, 40, 120 * k), kind="linear")
    show_at(fp, on_cut(t12b) - PAD, on_cut(t12k) + PAD)
# 14: out early, grinning
t14 = W(14, "He"); t14a = W(14, "and")
ev = char("voigt_poor", BS + V(-6, 6.7, Z), face=1, expr="grin")
ev.walk(t14 + 0.1, t14a + 0.1, BS + V(-6, 5.0, Z), hz=1.3); ev.gag(t14 + 0.1, t14a + 0.1, "sparkle"); ev.gesture(t14 + 0.1, t14a + 0.1, "wave")
window_vis(ev, t14, t14a)

# ====================================================================== PL: the Kaiser's room (v2: a throne room)
# Stone walls of single blocks, fluted columns, a rose window and two arched windows with light shafts, gathered drapes
# behind a gilded throne on a dais, banners, a blue carpet runner with a red border, two chandeliers, candle stands.
tile_floor(PL + V(0, -0.2, 0), size=(10.2, 8.6), tile=0.7, a="#cfc3ae", b="#8f8472", grout="#3e3830", seed=51)
carpet(PL + V(0, -0.6, 0.0), size=(2.0, 7.2), color="#26407a", border="#9a2228", trim="#d4a63a")
PLB = [V(4.95, 3.45, 0), V(-4.95, 3.45, 0)]
masonry(PL + PLB[0], PL + PLB[1], h=6.0, stone=(0.66, 0.36), color="#a39888", seed=52,
        holes=[(4.95 - 2.6 - 0.62, 1.1, 4.95 - 2.6 + 0.62, 3.6, True), (4.95 + 2.6 - 0.62, 1.1, 4.95 + 2.6 + 0.62, 3.6, True)])
masonry(PL + V(-4.85, 3.5, 0), PL + V(-4.85, -4.4, 0), h=6.0, stone=(0.66, 0.36), color="#9d9282", seed=53)
masonry(PL + V(4.85, -4.4, 0), PL + V(4.85, 3.5, 0), h=6.0, stone=(0.66, 0.36), color="#9d9282", seed=54)
for a_, b_ in ((PLB[0], PLB[1]), (V(-4.85, 3.5, 0), V(-4.85, -4.4, 0)), (V(4.85, -4.4, 0), V(4.85, 3.5, 0))):
    moulding(PL + a_, PL + b_, 0.0, "base", color="#7a7064", scale=1.6)
    moulding(PL + a_, PL + b_, 6.0, "cornice", color="#b8ab96", scale=1.3)
beam_ceiling(PL + V(0, -0.45, 0), size=(9.8, 8.0), z=6.0, color="#3a2414", plaster_col="#b8a890", spacing=1.6, axis="Y")
for x_ in (-2.6, 2.6):
    arch_window(PL + V(x_, 3.5, 1.1), w=1.2, h=2.5, glass="#ffeccc", glow=2.2, frame="#2a2420")
    arch(PL + V(x_, 3.35, 1.1), w=1.24, h=2.52, depth=0.32, ring=0.26, n=11, color="#b4a894", keystone="#c9a040", seed=55 + int(x_))
    light_shaft(PL + V(x_, 3.4, 2.4), PL + V(x_ * 0.7, 0.4, 0.02), w=0.95, w2=1.5, strength=0.14)
    light("AREA", PL + V(x_, 4.4, 2.9), energy=650, color=(1.0, 0.88, 0.66), radius=1.2, reach=14, rot=(-60, 0, 0), name="pl_window_sun")
rose_window(PL + V(0, 3.38, 4.55), r=0.95, glow=2.4)
light_shaft(PL + V(0, 3.4, 4.5), PL + V(0.3, 0.9, 0.02), w=1.3, w2=1.9, strength=0.1, color=(1.0, 0.8, 0.62))
# columns along both sides, banners between them
for x_ in (-3.55, 3.55):
    for y_ in (-2.3, 0.6, 2.75):
        column(PL + V(x_, y_, 0), h=5.4, r=0.27, color="#cfc3ae", gold_ring="#c9a040", seed=int(y_ * 10))
        sconce(PL + V(x_ - math.copysign(0.29, x_), y_, 2.4), rot=(90 if x_ > 0 else -90), seed=int(x_ * y_ * 10) + 60)
    for y_ in (-0.85, 1.7):
        banner(PL + V(math.copysign(4.78, x_), y_, 4.6), w=0.85, h=2.5, rot=(90 if x_ > 0 else -90), color="#7a1a20", emblem="#1a1a1a")
# the dais and the throne under drapes
dz = MeshBuilder("dais")
dz.box((0, 0, 0.1), (3.6, 2.0, 0.2), "#7a1a20"); dz.box((0, 0.2, 0.3), (3.0, 1.6, 0.2), "#7a1a20")
for sx_ in (-1, 1):
    dz.box((sx_ * 1.8, 0, 0.11), (0.06, 2.02, 0.22), "#c9a040")
dz.done(_attr_mat(rough=0.7, bump=0.05, noise=0.06), bevel=0.01, at=PL + V(0, 2.45, 0))
th_ = MeshBuilder("throne")
TZ = 0.4
th_.box((0, 0, TZ + 0.25), (1.0, 0.8, 0.5), "#c9a040"); th_.box((0, -0.02, TZ + 0.52), (0.86, 0.7, 0.08), "#a01e26")
th_.box((0, 0.35, TZ + 1.25), (1.04, 0.14, 1.6), "#c9a040"); th_.box((0, 0.27, TZ + 1.2), (0.78, 0.04, 1.3), "#a01e26")
th_.prism([(-0.52, TZ + 2.05), (0.52, TZ + 2.05), (0.3, TZ + 2.35), (0, TZ + 2.6), (-0.3, TZ + 2.35)], 0.28, 0.42, "#c9a040")
th_.ball((0, 0.3, TZ + 2.7), 0.1, "#e0b84a")
for sx_ in (-1, 1):
    th_.box((sx_ * 0.56, 0.0, TZ + 0.75), (0.12, 0.8, 0.1), "#c9a040"); th_.box((sx_ * 0.56, -0.36, TZ + 0.55), (0.12, 0.1, 0.4), "#c9a040")
    th_.ball((sx_ * 0.56, -0.4, TZ + 0.82), 0.07, "#e0b84a")
    th_.box((sx_ * 0.5, 0.35, TZ + 2.1), (0.1, 0.16, 0.2), "#c9a040")
for k in range(4):
    for j in range(3):
        th_.ball((-0.27 + 0.18 * k, 0.245, TZ + 0.8 + 0.3 * j), 0.022, "#e0b84a", sub=1)
th_.done(_attr_mat(rough=0.35, bump=0.05, noise=0.08, metal=0.0), bevel=0.012, at=PL + V(0, 2.75, 0))
drapes(PL + V(0, 3.25, 4.1), w=3.0, h=4.0, color="#8a1c24", tieback=0.55, open_k=0.35, folds=6)
for x_ in (-1.9, 1.9):
    cs_ = MeshBuilder("candle_stand")
    cs_.cyl((0, 0, 0.05), 0.2, 0.1, "#c9a040", seg=20); cs_.cyl((0, 0, 0.8), 0.04, 1.5, "#c9a040", seg=12)
    cs_.cyl((0, 0, 1.58), 0.16, 0.06, "#c9a040", seg=20)
    for k in range(3):
        a_ = 2 * math.pi * k / 3
        cs_.cyl((0.09 * math.cos(a_), 0.09 * math.sin(a_), 1.7), 0.025, 0.2, "#f2ead8", seg=8)
    cs_.done(M("#c9a040", "gold"), bevel=0.004, at=PL + V(x_, 1.55, 0))
    for k in range(3):
        a_ = 2 * math.pi * k / 3
        flame(PL + V(x_ + 0.09 * math.cos(a_), 1.55 + 0.09 * math.sin(a_), 1.81), r=0.025, h=0.08, seed=70 + k + int(x_ * 3))
    flicker_light(light("POINT", PL + V(x_, 1.4, 1.95), energy=60, color=(1, 0.7, 0.4), radius=0.1, reach=6), amount=0.12, seed=int(x_ * 7))
chandelier(PL + V(0, -0.8, 6.0), r=0.85, arms=10, drop=1.7, energy=200, seed=56)
chandelier(PL + V(0, 1.9, 6.0), r=0.7, arms=8, drop=1.6, energy=140, seed=57)
for (p_, k_) in ((PL + V(-4.2, -3.6, 0), "pottedPlant"), (PL + V(4.2, -3.6, 0), "pottedPlant")):
    kit_model(k_, p_, height=1.5)
light("AREA", PL + V(0, -3.4, 4.0), energy=260, color=(1.0, 0.88, 0.74), radius=4.0, reach=16, rot=(35, 0, 0), name="pl_fill")
light("AREA", PL + V(0, 2.2, 5.0), energy=150, color=(1.0, 0.84, 0.66), radius=2.5, reach=8, name="pl_top")
light("AREA", PL + V(-3.0, 0.0, 4.5), energy=120, color=(0.72, 0.8, 1.0), radius=3.0, reach=10, name="pl_cool")
t12l = W(12, "laughed")
ks = char("kaiser", PL + V(0.75, 1.0, 0), face=-1, expr="smug")
kp = give_paper(ks, "CAPTAIN!")
ks.gesture(t12k - 0.2, T.dur, "hold")
ks.expr(W(12, "Kaiser") + 0.1, "grin"); ks.expr(t12l - 0.15, "laugh"); ks.tilt(t12l - 0.15, W(13, "Nobody") + 0.3, 14)
ks.bounce(t12l - 0.15, W(13, "Nobody") + 0.3, amp=0.035, hz=5.0)
for nm, (x, y), fc in (("crowd_13", (-1.3, 0.85), 1), ("crowd_14", (2.6, 1.1), -1)):     # v2: off the dais
    cr = char(nm, PL + V(x, y, 0), face=fc, expr="neutral")
    cr.expr(t12l + 0.15, "laugh"); cr.bounce(t12l + 0.15, W(13, "Nobody") + 0.3, amp=0.025, hz=4.5)

# ====================================================================== FR: a fair with a photographer
terrain(FR, size=(220, 220), hills=0.7, seed=15)
box((26, 16, 0.05), FR + V(0, 1, 0), M("#b89a6a", "dirt"), bevel=0, name="fair_ground")
box((3.4, 2.2, 0.5), FR + V(0, 2.5, 0), M("#8e3b30", "planks", scale=0.4), bevel=0.03, name="stage")
box((4.2, 0.15, 3.0), FR + V(0, 3.65, 0.5), M("#7fb3d5", "paint"), bevel=0.02, name="backdrop")
box((4.2, 0.1, 0.6), FR + V(0, 3.56, 0.5), M("#5e9a3e", "paint"), bevel=0, name="painted_hill")
for sx in (-1, 1):
    box((0.5, 0.25, 3.3), FR + V(sx * 2.2, 3.55, 0.5), M("#9e2424", "fabric"), bevel=0.04, name="stage_curtain")
    cyl(0.07, 4.8, FR + V(sx * 2.45, 3.4, 0), RWOOD, seg=8, name="banner_pole")
box((4.6, 0.1, 0.8), FR + V(0, 3.4, 3.85), M("#b8352b", "paint"), bevel=0.02, name="banner")
text3d("MEET THE CAPTAIN", FR + V(0, 3.33, 4.25), size=0.34, mat=M("#f4ecd8", emit=0.3), depth=0.01, name="banner_word")
TSTR = M("#c0392b", "stripes", color2="#f4ecd8", scale=0.6)
for (x, y) in ((-9, 7.5), (8.5, 8.5)):
    cyl(2.6, 2.4, FR + V(x, y, 0), TSTR, seg=24, name="tent"); cone(3.0, 2.3, FR + V(x, y, 2.4), TSTR, seg=24, name="tent_roof")
    flag(FR + V(x, y, 4.6), h=1.4, color="#f2c14e")
for sx in (-1, 1):
    cyl(0.08, 4.6, FR + V(sx * 7.0, 0.8, 0), RWOOD, seg=8, name="bunting_pole")
bpts = [FR + V(-7.0 + 14 * i / 20, 0.8, 4.5 - 1.1 * math.sin(math.pi * i / 20)) for i in range(21)]
tube(bpts, 0.015, M("#3a3a3a"), name="bunting")
for i, p in enumerate(bpts[1:-1]):
    prism([(-0.15, 0), (0, -0.3), (0.15, 0)], 0.01, p, M(["#c0392b", "#f2c14e", "#2980b9", "#5cb85c"][i % 4]), name="pennant")
CAMP = FR + V(1.45, -1.05, 0)
cam = [box((0.38, 0.45, 0.36), CAMP + V(0, 0, 1.15), M("#5a3a22", "wood"), bevel=0.02, name="box_camera"),
       cyl(0.09, 0.2, CAMP + V(0, 0.3, 1.33), GOLD, axis="Y", seg=16, origin="center", name="lens"),
       box((0.5, 0.35, 0.45), CAMP + V(0, -0.35, 1.05), M("#141414", "fabric"), bevel=0.05, name="cloth")]
for a in (0, 2.1, 4.2):
    cam.append(tube([CAMP + V(0, 0, 1.15), CAMP + V(0.45 * math.sin(a), 0.45 * math.cos(a), 0.05)], 0.02, RWOOD, name="tripod"))
cam_g = group(cam, "photo_camera", at=CAMP)
cam_g.rotation_euler = (0, 0, math.radians(23))
FLB = FR + V(2.45, -1.35, 2.3)
flash_ball = ball(0.16, FLB, M("#ffffff", "glow", emit=40.0), seg=12, name="flash")
flash_ball.visible_shadow = False     # round 3 fix: grown past 0.2 m the bulb swallowed its own lamp (two dark frames per flash)
cyl(0.015, 0.5, FLB - V(0, 0, 0.5), M("#222222"), seg=6, name="flash_stick")
flash_l = light("POINT", FLB + V(0, 0.2, 0), energy=0, color=(1, 1, 1), radius=0.2, reach=12)
t14p, t14u = W(14, "photos"), W(14, "uniform")
flash_ball.scale = (0.001,) * 3; flash_ball.keyframe_insert("scale", frame=1)
for tt in (t14p, t14u):
    puff_burst(FLB + V(0, 0, 0.2), tt + 3 / FPS, n=7, size=0.11, seed=int(tt * 10))     # round 3: a puff after the flash
    for df, sc, en in ((-1, 0.001, 0), (0, 1.1, 1500), (1, 1.7, 2600), (2, 1.5, 2100), (3, 1.15, 1300), (4, 0.7, 600), (5, 0.001, 0)):
        flash_ball.scale = (sc,) * 3; flash_ball.keyframe_insert("scale", frame=fr(tt) + df)
        flash_l.data.energy = en; flash_l.data.keyframe_insert("energy", frame=fr(tt) + df)
for ob in (flash_ball, flash_l.data):
    _constant(ob)
for (x, y) in [(-15, 6), (14, 4), (-13, -6), (16, -5)]:
    tree(FR + V(x, y, 0), kind="round", h=5.5, seed=int(abs(x * 5 + y)))
for x in (-5.5, 5.5):
    lamp_post(FR + V(x, -3.5, 0.05), lit=False)
scatter(FR + V(0, -12, 0), size=(60, 10), n=260, seed=21)
mountains(FR, n=10, h=(16, 30), seed=17, color="#c3a3b6"); clouds(FR, n=14, radius=95, height=(24, 38), seed=18, color="#fbe0cf")
fv = char("voigt", FR + V(0, 2.45, 0.5), face=1, expr="smug")
fv.gesture(t14a, T.dur, "salute"); fv.expr(t14p, "grin"); fv.expr(t14p + 0.25, "smug"); fv.expr(t14u + 0.1, "grin")
ph = char("photographer", FR + V(2.15, -1.45, 0.05), face=-1, expr="happy")
ph.gesture(t14a, T.dur, "raise"); ph.expr(t14p, "grin")
for i, nm in enumerate(["crowd_08", "crowd_09", "newsboy", "crowd_10", "crowd_11", "crowd_12"]):
    q = char(nm, FR + V(-3.0 - 0.95 * i, 0.1 - 0.4 * i, 0.05), face=1, expr="happy")
    q.expr(t14p + 0.1, ["laugh", "grin", "happy", "laugh", "grin", "happy"][i])
    if i % 2 == 0:
        q.gesture(t14p, t14u + 0.4, "wave")

# ---------------------------------------------------------------- v2 set dressing for the outdoor sets
def stall(at, rot=0.0, awning=("#b8322a", "#efe4cc"), goods=("#c0392b", "#e8a33a", "#6a9a3a", "#8a4a8a"), seed=1):
    """a market stall: four posts, a counter with crates of produce, a striped sloping awning. Front faces -Y before rot."""
    rng = random.Random(seed); mb = MeshBuilder("stall"); W_, D_ = 2.4, 1.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box((sx * (W_ / 2 - 0.05), sy * (D_ / 2 - 0.05), 1.1), (0.08, 0.08, 2.2 + (0.3 if sy > 0 else 0)), "#5a3a22")
    mb.box((0, -0.15, 0.85), (W_, D_ - 0.3, 0.08), "#7a5232"); mb.box((0, -0.15, 0.42), (W_ - 0.1, D_ - 0.35, 0.84), "#6a4428")
    for k in range(4):
        x = -W_ / 2 + 0.33 + k * 0.58
        mb.box((x, -0.25, 0.97), (0.5, 0.42, 0.16), "#a07a4a")
        for j in range(9):
            mb.ball((x + rng.uniform(-0.18, 0.18), -0.25 + rng.uniform(-0.14, 0.14), 1.07 + rng.uniform(0, 0.06)), 0.055,
                    _jit(goods[k % len(goods)], 0.08, rng), sub=1)
    n = 8
    for k in range(n):        # the striped awning, sloping down to the front
        x0 = -W_ / 2 - 0.1 + (W_ + 0.2) * k / n
        mb.box((x0 + (W_ + 0.2) / n / 2, -0.05, 2.32), ((W_ + 0.2) / n, D_ + 0.5, 0.05), awning[k % 2], rx=14)
    for k in range(n):        # scalloped edge
        mb.ball((-W_ / 2 - 0.1 + (W_ + 0.2) * (k + 0.5) / n, -D_ / 2 - 0.3, 2.13), 0.13, awning[k % 2], squash=(1.2, 0.25, 0.7))
    return mb.done(_attr_mat(rough=0.75, bump=0.06, noise=0.08, scale=3), bevel=0.01, at=at, rot=rot)


def flower_box(at, w=1.1, rot=0.0, seed=1, flowers=("#d63a3a", "#e8c040", "#e86a9a", "#f2f2f2")):
    rng = random.Random(seed); mb = MeshBuilder("flower_box")
    mb.box((0, 0, 0.1), (w, 0.26, 0.2), "#5a3a22")
    for k in range(int(w * 9)):
        x = -w / 2 + 0.06 + (w - 0.12) * k / max(1, int(w * 9) - 1)
        mb.ball((x, rng.uniform(-0.06, 0.06), 0.24 + rng.uniform(0, 0.06)), 0.07, _jit("#3f7a3a", 0.1, rng), sub=1)
        if k % 2 == 0:
            mb.ball((x + 0.02, rng.uniform(-0.08, 0.02), 0.31 + rng.uniform(0, 0.05)), 0.045, rng.choice(flowers), sub=1)
    return mb.done(_attr_mat(rough=0.8, bump=0.05, noise=0.08), bevel=0.008, at=at, rot=rot)


def goods_pile(at, seed=1, n=5, rot=0.0):
    """barrels, crates and sacks stacked by a wall"""
    rng = random.Random(seed); out = []
    for k in range(n):
        p = V(at) + V(rng.uniform(-0.9, 0.9), rng.uniform(-0.4, 0.4), 0)
        kind = rng.choice(("barrel", "crate", "crate", "sack"))
        if kind == "barrel": out.append(barrel(p, r=rng.uniform(0.26, 0.32), h=rng.uniform(0.7, 0.85)))
        elif kind == "crate": out.append(crate(p, s=rng.uniform(0.45, 0.65), rot=rng.uniform(-20, 20)))
        else: out.append(ball(0.26, p + V(0, 0, 0.2), M("#b89a6a", "fabric"), squash=(1.0, 0.85, 0.75), seg=12, name="sack"))
    return out


# TH: hanging banners on the town hall, flower boxes on the ground floor, a market on both sides of the square
for x_ in (1.6, 4.0, 8.8, 11.1, -10.75):
    banner(TH + V(x_, 1.9, 10.3), w=0.8, h=3.2, color="#7a1a20", emblem="#1a1a1a")
for x_ in (-11.9, 0.4, 2.8, 5.2, 10.0, 12.2):
    flower_box(TH + V(x_, 1.82, 1.25), seed=int(x_ * 10) + 300)
for k_, (x_, y_, r_) in enumerate(((-21.0, -2.0, 90), (-21.0, -10.5, 90), (21.5, -10.5, -90), (21.0, -1.0, -90))):
    stall(TH + V(x_, y_, Z), rot=r_, awning=(("#b8322a", "#efe4cc"), ("#2f5d8a", "#efe4cc"))[k_ % 2], seed=310 + k_)
for k_, p_ in enumerate((V(-20.2, -6.2, Z), V(-14.6, 1.0, Z), V(14.5, 1.0, Z), V(22.4, -6.0, Z))):
    goods_pile(TH + p_, seed=320 + k_)
for x_ in (-12.8, 9.0):
    lantern(TH + V(x_, 1.85, 2.9))
# BS: barrels and a cart by the prison gate, crates at the passport office, posters on the wall
goods_pile(BS + V(-0.8, 4.9, 0.14), seed=330); goods_pile(BS + V(9.0, 3.3, 0.14), seed=331, n=4)
cart(BS + V(3.5, 4.4, 0.14), rot=10)
for k_, x_ in enumerate((-14.5, -12.0, 2.0, 4.6)):
    box((0.7, 0.02, 0.95), BS + V(x_, 5.98, 1.6 + 0.15 * (k_ % 2)), M(["#e8d8b0", "#d9c08a", "#efe4cc", "#e0c8a0"][k_]), bevel=0.003, name="poster")
    text3d(["WANTED", "NOTICE", "ORDER", "BERLIN"][k_], BS + V(x_, 5.96, 1.95 + 0.15 * (k_ % 2)), size=0.13, mat=M("#2a2420"), depth=0.002, name="poster_word")
for x_ in (12.0, 18.0, 20.6):
    flower_box(BS + V(x_, 3.88, 5.3), seed=int(x_) + 340)
# KB: banners on the barracks, flags on the gate pillars
for x_ in (-13.5, -7.5, 7.5, 13.5):
    banner(KB + V(x_, 15.9, 9.6), w=0.9, h=3.4, color="#1c1c20", trim="#e6e0d0", emblem="#e6e0d0")
for sx_ in (-1, 1):
    banner(KB + V(sx_ * 2.6, 5.9, 3.7), w=0.6, h=1.6, color="#1c1c20", trim="#e6e0d0", emblem="#e6e0d0", rod=True)
goods_pile(KB + V(-6.0, 5.4, 0.14), seed=350, n=4); goods_pile(KB + V(9.5, 5.4, 0.14), seed=351, n=4)
# FR: painted clouds and a sun on the photographer's backdrop (it was a flat blue board)
for (cx_, cz_, s_) in ((-1.2, 2.9, 1.0), (0.9, 3.15, 0.8), (1.6, 2.55, 0.6)):
    for k_ in range(4):
        ball(0.22 * s_, FR + V(cx_ + (k_ - 1.5) * 0.2 * s_, 3.55, cz_ + (0.06 if k_ in (1, 2) else 0) * s_), M("#f4f1ea"), squash=(1.3, 0.12, 0.8), seg=14, name="painted_cloud")
cyl(0.3, 0.02, FR + V(-0.4, 3.56, 3.05), M("#f2c14e", emit=0.4), axis="Y", seg=28, origin="center", name="painted_sun")

# ---------------------------------------------------------------- critic round: fuller, punchier exteriors
# sunny_deep: the sunny look with less flat sky fill, so the shade has contrast and the colours hold (the papers street
# and the second town-hall visit read washed out next to the office interiors)
LOOKS["sunny_deep"] = dict(LOOKS["sunny"], world=0.92, hdri_k=0.65, sun=4.7, sat=1.1)
# TH second visit (carriage, stand, walk-off, notice board): a crowd behind the carriage's path and bunting on the hall
t12t = W(12, "Ten")
th_crowd = [("crowd_07", (-1.2, -5.2), 1), ("crowd_08", (0.2, -6.3), -1), ("crowd_15", (1.0, -4.6), 1), ("crowd_09", (2.6, -5.6), -1),
            ("crowd_16", (4.2, -4.9), 1), ("crowd_10", (4.9, -6.2), -1), ("crowd_11", (7.0, -5.4), 1), ("crowd_12", (7.9, -6.9), -1),
            ("crowd_13", (9.2, -4.8), 1), ("crowd_14", (10.4, -6.1), -1), ("crowd_05", (11.8, -5.0), -1), ("crowd_02", (12.9, -6.4), -1)]
for k_, (nm, (x_, y_), fc_) in enumerate(th_crowd):
    f_ = char(nm, TH + V(x_, y_, Z), face=fc_, expr="neutral")
    f_.expr(t10 + 0.05 * k_, ["shocked", "worried", "shocked", "laugh"][k_ % 4])
    if k_ % 3 == 0:
        f_.gesture(t10 + 0.3 + 0.07 * k_, t10t + 0.2, "point")
    f_.expr(W(10, "stand"), ["neutral", "smug", "worried"][k_ % 3])
    window_vis(f_, t10, t12t)
bunt = []
for (xa, xb) in ((-12.8, -7.2), (-0.8, 5.4), (6.0, 12.8)):
    pts_ = [TH + V(xa + (xb - xa) * i / 14, 1.7, 4.7 - 0.55 * math.sin(math.pi * i / 14)) for i in range(15)]
    bunt.append(tube(pts_, 0.012, M("#3a3a3a"), name="th_bunting"))
    for i, p_ in enumerate(pts_[1:-1]):
        bunt.append(prism([(-0.13, 0), (0, -0.28), (0.13, 0)], 0.01, p_, M(["#b8322a", "#efe4cc", "#2f5d8a", "#e8a33a"][i % 4]), name="th_pennant"))
show_at(group(bunt, "th_bunting_all"), on_cut(t10) - PAD, on_cut(t12t) + PAD)
# BS papers: six more readers between the first six (the street read empty)
for i, (nm, x_, y_, fc_) in enumerate([("crowd_09", 21.4, 1.0, 1), ("crowd_15", 23.4, 0.3, -1), ("crowd_10", 25.0, 3.1, 1),
                                        ("crowd_16", 27.9, 0.5, -1), ("crowd_11", 29.4, 3.0, 1), ("crowd_12", 31.3, 0.9, -1)]):
    nc_ = char(nm, BS + V(x_, y_, Z), face=fc_, expr="neutral")
    pp2_ = give_paper(nc_, "CAPTAIN!")
    nc_.gesture(t12b - 0.2, t12k + 0.3, "hold")
    nc_.expr(W(12, "story") + 0.09 * i + 0.05, "laugh"); nc_.bounce(W(12, "story") + 0.09 * i + 0.05, t12k + 0.3, amp=0.03, hz=4.2)
    window_vis(nc_, t12b, t12k, props=[pp2_])

# ====================================================================== the shots (v2 camera: kit/studio.py "Camera v2")
# Every shot moves (the always-on creep plus one or two beats), most edits are 8-frame dissolves, and the three hard
# cuts sit where the script punches: "and couldn't get a passport", "He barked an order", "and arrested the mayor".
# Two whip pans hide the jumps in the BS street and at the town hall. Sizes, heights, lenses and blur come from the
# camera study of top Shorts in the format, through the kit's presets.
P = lambda o, x, y, z: o + V(x, y, z)
S, I, SD = "golden_hour", "interior", "golden_hour"     # round 3: every exterior in golden hour


def fg_prop(cam, kind, t=None, dist=0.9, sx=0.12, sy=0.9, z=Z, **kw):
    """a foreground object on the ground in front of a moving camera (it slides past big and blurred)"""
    p = cam.point(t, dist, sx, sy)
    at = V((p.x, p.y, z))
    if kind == "bush":
        return bush(at, r=kw.get("r", 0.45))
    if kind == "bollard":
        return [cyl(0.09, 0.85, at, M(PAL["iron"], "metal"), seg=14, name="bollard"),
                ball(0.11, at + V(0, 0, 0.88), M(PAL["iron"], "metal"), seg=12, name="bollard_cap")]
    if kind == "barrel":
        return barrel(at)
    raise ValueError(kind)


# 1 the hook (0.00): Voigt and ten soldiers march at a low camera past the town hall; a fast opening push, then an arc
c1 = Cam(0.0, W(0, "town"), hv, size="full", height="chest", yaw=25, dist=2.8, pitch=-4, screen=(0.5, 0.52), look=S, name="hook").follow(hv).hook(0.9).arc(-12)
# 2 "town hall": the tower and clock from below, craning down onto the marching column
c2 = Cam(W(0, "town"), W(1, "You"), P(TH, -4.5, -3.0, 13.0), size="set", yaw=-32, dist=24, pitch=-4, look=S, name="tower")
c2.move(dur=2.5, at=W(0, "town") + 0.25, x=-3.6, y=-1.9, z=-10.9, pitch=7, push=1.3, shape="tail")     # push 3: lands at 2.1 m, not knee height     # round 3: the TH crane reveal, fast in, slow out
# 3 the prison gate opens; Voigt walks out. A whip pan carries us down the street
c3 = Cam(W(1, "You"), W(1, "fifty-seven"), pv, size="wide", height="low", yaw=10, dist=7.5, pitch=-3, fstop=2.8, look=S, name="prison").push(0.35).whip(-90)     # round 3: whip toward the open street, away from the wall
# 4 (whip tail) walking beside him along the prison wall
c4 = Cam(W(1, "fifty-seven"), W(1, "and"), pv, size="medium", height="eye", yaw=24, look=S, name="walk").follow(pv).arc(10)    # round 3: the street side, off the wall
# 5 HARD CUT "and couldn't get a passport": the shutter slams, the camera shakes
c5 = Cam(W(1, "and"), W(2, "So"), pv, size="medium", height="chest", yaw=-10, screen=(0.36, 0.47), into="cut", look=S, name="passport")
c5.snap(push=0.25, dur=0.9).shake(W(1, "passport") + 0.22)
# 6 the shop: an arc round the counter, then up over it as the pieces land
c6 = Cam(W(2, "So"), W(3, "Then"), P(SH, 0.15, 0.85, 1.2), size="medium", height="chest", yaw=-24, dist=2.9, look=I, name="shop").arc(30, dur=1.5, shape="tail")
c6.move(dur=1.1, at=W(2, "piece") - 0.95, x=0.55, z=-0.15, pitch=45, push=0.35)
# 7 the costume swap, low, pushing in
c7 = Cam(W(3, "Then"), W(3, "outside"), sv, size="mcu", height="low", yaw=16, into="cut", look=I, name="swap").push(0.4, dur=1.0)
# 8 the barracks: from high on the gate and the barracks down to Voigt waiting
c8 = Cam(W(3, "outside"), W(4, "Four"), P(KB, 1.6, 7.0, 6.0), size="set", yaw=-28, dist=13, pitch=8, look=S, name="barracks")
c8.move(dur=1.6, x=0.6, y=-3.4, z=-4.8, pitch=-14, push=0.7, shape="tail")       # round 3: the KB crane, fast in, slow out
# 9 tracking alongside the four soldiers (a barrel slides past in front)
c9 = Cam(W(4, "Four"), W(4, "He"), kb4[1], size="full", height="low", yaw=-4, dist=4.0, pitch=-6, look=S, name="march").follow(kb4[1], lag=0.2).arc(-10)
fg_prop(c9, "barrel", t=W(4, "Four") + 0.9, dist=1.5, sx=0.06, sy=1.02)    # v2 fix: a barrel (the green bush read as a blob)
# 10 HARD CUT "He barked an order": a low close-up from behind him (the four soldiers in the street behind), shake, pull out
c10 = Cam(W(4, "He"), W(5, "He"), kv, size="cu", height="eye", yaw=150, pitch=-12, z=kv.pos0.z + kv.head_z * kv.k - 0.1, into="cut", look=S, name="bark")
c10.snap(push=0.3, dur=0.8).shake(W(4, "He") + 0.12).pull(2.0, at=W(4, "followed") - 0.3, dur=1.2)
# 11 the shooting range, orbiting
c11 = Cam(W(5, "He"), W(5, "and"), P(RG, 3.9, 0.0, 1.15), size="full", height="eye", yaw=44, dist=5.4, pitch=-6, look=S, name="range").orbit(-28, dur=2.1, shape="tail")
# 12 riding with Voigt on the train (bushes whip past), then craning up as it pulls into the station
c12 = Cam(W(5, "and"), W(6, "He"), train_v, size="medium", height="eye", pitch=8, yaw=-20, look=S, name="train").follow(train_v, lag=0.1)
c12.crane(24, dur=1.3, at=W(5, "town") - 0.1, shape="tail").pull(2.0, dur=1.3, at=W(5, "town") - 0.1, shape="tail")
# 13 marching on the town hall, whip out
c13 = Cam(W(6, "He"), W(6, "put"), mv, size="full", height="chest", yaw=32, blur=4, look=S, name="march_th").follow(mv, lag=0.2).whip(90)
# 14 (whip tail) high and wide over the guards stepping to the doors
c14 = Cam(W(6, "put"), W(6, "and"), P(TH, -4.0, -0.6, 1.2), size="wide", height="chest", yaw=-36, dist=9.5, pitch=3, look=S, name="guards").arc(14)   # round 3: chest height (high tilted the verticals and flattened faces)
# 15 HARD CUT "and arrested the mayor"
c15 = Cam(W(6, "and"), W(7, "Where"), mo, size="mcu", height="chest", yaw=-14, into="cut", look=I, name="mayor").snap(push=0.25, dur=0.8)
# 16 one shot with three beats: the mayor asks, the camera swings to Voigt pointing at his soldiers, then pushes on him
c16 = Cam(W(7, "Where"), W(9, "Then"), P(OF, 0.3, 1.5, 1.35), size="mcu", height="chest", yaw=-10, dist=1.5, into="cut", look=I, name="warrant")
c16.move(at=W(8, "Voigt") - 0.45, dur=1.85, x=-1.9, y=-1.15, z=-0.05, yaw=55, pull=1.4)      # round 3: a slower swing
c16.move(at=W(8, "That") - 0.1, dur=1.0, x=0.3, y=-0.25, yaw=-15, push=0.9)
# 17 the cash box: Voigt steps up, the camera cranes over the desk as the lid opens and the money comes out
c17 = Cam(W(9, "Then"), W(9, "and"), P(OF, -0.1, 0.55, 1.15), size="medium", height="chest", yaw=-20, dist=3.0, look=I, name="cashbox")
c17.move(at=W(9, "from") - 0.65, dur=1.0, x=1.05, y=0.2, z=-0.25, pitch=45, push=2.2, yaw=10)
# 18 the receipt, from above, then up to Voigt whistling
c18 = Cam(W(9, "and"), W(10, "He"), P(OF, -0.12, 0.6, 0.8), size="macro", height="high", yaw=-8, pitch=50, look=I, name="receipt")
c18.move(at=W(9, "warden's") - 0.4, dur=1.4, x=-0.4, y=-0.45, z=0.55, pitch=-48, pull=2.8)
# 19 the mayor driven off: tracking with the carriage (kerb posts slide past)
c19 = Cam(W(10, "He"), W(10, "told"), my, size="medium", height="eye", yaw=-20, dist=3.6, screen=(0.5, 0.48), blur=4, look=SD, name="carriage").follow(my, lag=0.15).arc(10)
for k_ in range(3):
    fg_prop(c19, "bollard", t=W(10, "He") + 0.25 + 0.45 * k_, dist=1.0, sx=0.88, sy=0.95)
# 20 "stand still": low on Voigt, the saluting guards behind him
c20 = Cam(W(10, "told"), W(10, "half"), v10, size="medium", height="chest", yaw=18, screen=(0.5, 0.5), blur=14, look=SD, name="stand").push(0.35).arc(-10)
# 21 the clock: the minute hand sweeps half an hour
c21 = Cam(W(10, "half"), W(10, "and"), CLOCK, size="wide", height="eye", yaw=-4, dist=6.0, pitch=-3, lens=17, look=S, name="clock").push(0.25)
# 22 Voigt walks off whistling, the camera craning down after him
c22 = Cam(W(10, "and"), W(11, "was"), v10, size="full", height="eye", yaw=-30, screen=(0.5, 0.5), blur=6, look=SD, name="walk_off").follow(v10, lag=0.3)
# 23 the notice board: "passports, other end of town", facepalm
c23 = Cam(W(11, "was"), W(12, "Ten"), P(TH, -8.3, -1.3, 1.5), size="mcu", height="chest", yaw=4, dist=3.1, lens=14, look=SD, name="board").push(0.15).arc(-8)
# 24 ten days later: caught at dusk
c24 = Cam(W(12, "Ten"), W(12, "But"), P(BS, -0.5, 1.2, 1.0), size="full", height="chest", yaw=-30, pitch=-3, blur=4, look="dusk2", name="caught").push(0.4).arc(8)   # v2 fix: chest height (high showed mostly cobbles)
# 25 the newspapers
c25 = Cam(W(12, "But"), W(12, "and"), P(BS, 26.4, 1.6, 1.4), size="wide", height="eye", pitch=-7, yaw=4, dist=6.0, blur=1, look=SD, name="papers").orbit(-40, dur=1.5, shape="tail")    # round 3: the BS orbit
# 26 the Kaiser laughs: from the hall up to the throne
c26 = Cam(W(12, "and"), W(13, "Nobody"), ks, size="full", height="chest", yaw=-10, dist=5.5, look=I, name="kaiser").push(1.4, dur=1.5, shape="tail").arc(28, dur=1.5, shape="tail")
# 27 "nobody had asked who he was"
c27 = Cam(W(13, "Nobody"), W(13, "In"), bv, size="medium", height="eye", yaw=-20, into="cut", look=SD, name="nobody").follow(bv, lag=0.25).orbit(12)
# 28 the soldiers walk in and salute the coat on its stand (right third)
c28 = Cam(W(13, "In"), W(14, "He"), P(KB, 9.15, -1.9, 1.15), size="full", height="chest", yaw=16, dist=4.8, screen=(0.5, 0.52), blur=3, look=SD, name="coat")
c28.push(1.2, dur=1.6, at=W(13, "In") + 0.1, shape="tail").orbit(-12)        # round 3: push in on the coat at "In Prussia"
# 29 out of prison early, grinning
c29 = Cam(W(14, "He"), W(14, "and"), ev, size="full", height="chest", yaw=-30, blur=4, look=S, name="out").follow(ev, lag=0.25).arc(10)   # v2 fix: track with him (a push ran the camera into him as he walked at it)
# 30 the fair: from high over the crowd down to Voigt posing as the flashes go
c30 = Cam(W(14, "and"), W(15, "And"), fv, size="wide", height="high", yaw=-24, dist=7.0, look=S, name="fair")
c30.move(at=W(14, "and") + 0.5, dur=1.8, push=1.6, pitch=-30, yaw=14, shape="tail")
# 31 today: the bronze statue, craning up and orbiting in golden light
c31 = Cam(W(15, "And"), W(15, "town"), statue_v, size="full", height="low", yaw=-28, dist=3.4, pitch=-12, look="golden_low", name="statue").crane(10, rise=0.6).orbit(40, dur=2.0, shape="tail")
# 32 the last move: back and up until the town hall fills the frame
c32 = Cam(W(15, "town"), T.dur + 0.15, P(TH, -1.5, -3.0, 2.2), size="wide", height="chest", yaw=-24, dist=5.0, look="golden_low", name="end")
c32.move(at=W(15, "town") + 0.05, dur=1.5, pull=2.5, pitch=16, z=4.0)


# ---------------------------------------------------------------- round 3: 30+ people in the squares
def crowd_cluster(o, spots, t_on, t_off, seed, early_off=False, react=(), papers=None):
    """townsfolk standing in small groups: each talks (a small bounce), some gesture, all react to the story beats"""
    rr_ = random.Random(seed); out = []
    for k_, (x_, y_, fc_) in enumerate(spots):
        nm_ = f"crowd_{(seed * 7 + k_ * 5) % 16 + 1:02d}"
        c_ = char(nm_, o + V(x_, y_, Z), face=fc_, expr=rr_.choice(["neutral", "happy", "smug", "worried"]))
        base_ = t_on or 0.0
        for j_ in range(3):
            t0_ = base_ + rr_.uniform(0.2, 1.5) + j_ * 3.5
            c_.bounce(t0_, t0_ + rr_.uniform(0.8, 1.8), amp=0.018, hz=rr_.uniform(3.2, 4.4))
        if rr_.random() < 0.35:
            g_ = base_ + rr_.uniform(0.4, 2.5)
            c_.gesture(g_, g_ + rr_.uniform(0.9, 1.6), rr_.choice(["point", "wave", "shrug", "hips", "raise"]))
        for (tt_, ex_) in react:
            c_.expr(tt_ + rr_.uniform(0.0, 0.3), rr_.choice(ex_) if isinstance(ex_, tuple) else ex_)
        props_ = []
        if papers:
            props_ = [give_paper(c_, papers)]
            c_.gesture(base_ + 0.1, (t_off or base_ + 3) + 0.3, "hold")
        window_vis(c_, t_on, t_off, props=props_, early_off=early_off)
        out.append(c_)
    return out


TH_1906 = [(-18.6, -8.4, 1), (-19.4, -10.4, 1), (-16.8, -12.6, 1), (-18.0, -13.6, 1), (-15.0, -14.6, 1), (-13.6, 0.4, 1), (-12.8, -0.5, 1),
           (15.8, -2.6, -1), (16.9, -3.6, -1), (15.5, -7.4, -1), (17.4, -8.2, -1), (14.6, -12.4, -1), (16.2, -13.2, -1), (12.0, 0.3, -1),
           (11.2, -0.5, -1), (-8.5, -12.5, 1), (-6.9, -13.4, 1), (-2.0, -12.8, 1), (0.2, -13.6, -1), (4.6, -12.2, -1), (2.6, -14.2, -1),
           (-10.8, -14.0, 1)]
crowd_cluster(TH, TH_1906, None, t_end_1906, seed=3, early_off=True,
              react=[(W(0, "robbed"), ("shocked", "worried")), (W(6, "guard"), ("worried", "shocked")), (W(10, "sent"), ("shocked", "laugh")),
                     (W(10, "stand"), ("neutral", "smug"))])
TH_TODAY = [(-6.5, -9.2, 1), (-8.2, -10.4, 1), (5.6, -9.6, -1), (7.4, -10.8, -1), (-14.0, -4.0, 1), (12.6, -3.6, -1), (-11.0, -7.2, 1),
            (9.8, -6.6, -1), (-3.2, -11.6, 1), (1.6, -12.0, -1)]
crowd_cluster(TH, TH_TODAY, t_end_1906, None, seed=5, react=[(W(15, "statue"), ("happy", "grin", "laugh"))])
crowd_cluster(BS, [(33.2, 2.2, -1), (34.8, 1.0, -1), (19.6, 2.8, 1), (18.0, 1.0, 1), (36.4, 2.9, -1), (17.0, 3.0, 1), (37.8, 1.4, -1),
                   (32.0, 0.4, -1)], t12b, t12k, seed=8, react=[(W(12, "story"), ("laugh", "grin", "shocked"))], papers="CAPTAIN!")
crowd_cluster(KB, [(-12.5, 3.6, 1), (-10.8, 4.2, 1), (12.6, 3.4, -1), (14.0, 4.1, -1), (-15.0, 3.9, 1), (15.6, 3.5, -1)], W(3, "outside"), None,
              seed=11, react=[(W(4, "He"), ("shocked", "worried")), (W(13, "In"), ("neutral", "smug"))])
crowd_cluster(FR, [(-6.4, -1.8, 1), (-7.4, -2.6, 1), (5.4, -2.0, -1), (6.6, -1.2, -1), (-5.0, -3.4, 1), (4.2, -3.2, -1), (-8.6, -0.6, 1),
                   (7.8, -2.8, -1)], W(14, "and"), W(15, "And"), seed=13, react=[(t14p, ("laugh", "happy", "grin"))])


# ---------------------------------------------------------------- round 3: foreground props 1-4 m from the lens, low in the frame
def fg_put(cam, kind, t, dist, sx, sy=0.93, seed=0):
    """a prop 1-4 m in front of the lens near the bottom corner of the frame, there only during its own shot"""
    p = cam.point(t, dist, sx, sy); at = V((p.x, p.y, Z))
    rr_ = random.Random(seed)
    if kind == "crates":
        obs = [crate(at, s=0.62, rot=rr_.uniform(-15, 15)), crate(at + V(0.08, 0.05, 0.62), s=0.5, rot=rr_.uniform(-25, 25))]
    elif kind == "barrels":
        obs = [barrel(at), barrel(at + V(0.62, 0.25, 0), r=0.28, h=0.75)]
    elif kind == "lamp":
        obs = [lamp_post(at, lit=False)]
    elif kind == "bush":
        obs = [bush(at, r=0.55, seed=seed)]
    elif kind == "flowers":
        obs = [flower_box(at, w=1.2, rot=rr_.uniform(-20, 20), seed=seed)]
    elif kind == "sacks":
        obs = [ball(0.3, at + V(0, 0, 0.22), M("#b89a6a", "fabric"), squash=(1.0, 0.85, 0.75), seg=12, name="sack"),
               ball(0.27, at + V(0.45, 0.15, 0.2), M("#a88a5a", "fabric"), squash=(1.0, 0.85, 0.75), seg=12, name="sack"),
               crate(at + V(-0.5, 0.25, 0), s=0.55)]
    else:
        raise ValueError(kind)
    for o_ in obs:
        show_at(o_, cam.t0 - PAD, cam.t1 + PAD)
    return obs


for (cam_, kind_, dist_, sx_, sd_) in ((c1, "lamp", 2.6, 0.9, 1), (c11, "sacks", 3.2, 0.12, 3),
                                       (c13, "barrels", 2.6, 0.9, 4), (c20, "crates", 2.4, 0.1, 5), (c22, "flowers", 2.2, 0.88, 6),
                                       (c24, "barrels", 2.4, 0.1, 7), (c25, "crates", 2.8, 0.1, 8), (c25, "barrels", 2.6, 1.0, 13), (c27, "barrels", 2.4, 0.9, 9),
                                       (c29, "sacks", 2.4, 0.9, 10), (c31, "flowers", 2.2, 0.1, 11), (c32, "flowers", 2.6, 0.9, 12)):
    fg_put(cam_, kind_, 0.5 * (cam_.t0 + cam_.t1), dist_, sx_, seed=sd_)


# ---------------------------------------------------------------- round 3: skylines, glowing lamps, line art
for k_, (o_, gap_) in enumerate(((TH, None), (KB, None), (BS, None), (TN, None), (FR, None))):
    skyline(o_, seed=500 + k_, gap=gap_)
LAMP_ON = M("#ffcf7a", "glow", emit=5.0)
for ob_ in list(bpy.context.scene.objects):        # every lamp glows (no extra light, so the shadow pool stays small)
    if ob_.name.startswith("lamp_glass") and ob_.type == "MESH":
        ob_.data.materials.clear(); ob_.data.materials.append(LAMP_ON)
# round 3: lived-in ground (leaves, straw, pebbles, scraps, tufts) on the squares and streets the cameras look down on
litter(TH + V(-2, -4, 0), size=(34, 26), n=2600, seed=41)
litter(KB + V(4, -1, 0), size=(40, 14), n=1800, seed=42)
litter(BS + V(6, 0, 0), size=(64, 14), n=2600, seed=43)
litter(FR + V(-3, -6, 0), size=(26, 22), n=1500, seed=44)
ink_outlines()

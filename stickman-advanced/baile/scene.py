# La epidemia de baile de Estrasburgo (1518). A 15-second Short in Spanish.
# Three sets 1000 m apart (each shot only sees its own):
#   ST = a Strasbourg street: Frau Troffea starts dancing, the neighbours watch and then join in
#   CO = the city council room: the council has "an idea"
#   SG = a market square with a wooden stage, musicians and a crowd of dancers (the payoff)
# Every time is tied to a spoken word with W(line, "word").
import random
from studio import *

ST, CO, SG = V(0, 0, 0), V(1000, 0, 0), V(0, 1000, 0)
Z = 0.06            # top of the cobbled squares: where feet stand outdoors
use_painted(True)
OPTS["toon"] = True
OPTS["house_extras"] = True
OPTS["win_glow"], OPTS["win_col"] = 1.3, "#ffbf70"
OPTS["win_lit_frac"] = 0.4
haze(0.34, start=10, depth=90, falloff="LINEAR")
PAD = 6 / FPS


# ---------------------------------------------------------------- helpers (from the worked example)
def _n(w):
    return "".join(ch for ch in w.lower() if ch.isalnum())


def W(i, word, k=1):
    """start of `word` (the k-th time) inside script line i"""
    hits = [w for w in T.words if w["line"] == i and w["n"] == _n(word)]
    if len(hits) < k:
        raise KeyError(f"'{word}' #{k} not in line {i}: {[w['w'] for w in T.words if w['line'] == i]}")
    return hits[k - 1]["s"]


def ct(t):
    return round(t * FPS) / FPS


def on_cut(t):
    return ct(t) - 0.005


def window_vis(c, t_on=None, t_off=None):
    if t_on is not None and t_on > 0:
        c.show(on_cut(t_on) - PAD)
    if t_off is not None:
        c.hide(on_cut(t_off) + PAD)


def wallify(m):
    for nd in m.node_tree.nodes:
        if nd.type == "MAPPING":
            nd.inputs["Rotation"].default_value = (math.radians(-90), 0, 0)
    return m


def dance(c, t0, t1, seed, amp=0.07, faces=("laugh", "grin", "happy", "dizzy")):
    """a wild dance: hops on the beat, arms up and waving, leaning side to side, turning now and then"""
    rr = random.Random(seed)
    c.bounce(t0, t1, amp=amp, hz=rr.uniform(2.3, 3.0))
    t, k, f = t0 + rr.uniform(0.0, 0.25), 0, rr.choice((1, -1))
    while t < t1:
        d = rr.uniform(0.32, 0.55)
        c.gesture(t, min(t + d, t1), rr.choice(["raise", "wave", "raise", "reach", "wave"]))
        c.tilt(t, min(t + d, t1), (9 if k % 2 else -9) * rr.uniform(0.6, 1.2))
        if k % 3 == 2:
            f = -f; c.turn(t, f)
        t += d; k += 1
    c.expr(t0 + rr.uniform(0, 0.3), rr.choice(faces))


COBBLE = M("#a29684", "cobble", scale=1.1)
STONE = wallify(M("#b9ab92", "stone", scale=1.4, key="wall_stone"))
PLANK = M("#8a6440", "planks", scale=0.4)
DPLANK = M("#6b4a2f", "planks", scale=0.4)
INK = M("#151517")
PAPER = M("#f2ecdc")
GOLD = M("#d9ac3c", "gold")
RED = M("#b8322a", "fabric")
CREAMF = M("#efe4cc", "fabric")


def street_set(O, seed):
    """a full Strasbourg street: cobbled square, timber-and-plaster houses on three sides, trees, props, hills, sky"""
    box((40, 40, 0.06), O + V(0, -10, 0), COBBLE, bevel=0, name="plaza")
    terrain(O + V(0, 0, -0.4), size=(300, 300), hills=0.6, seed=seed)
    house_row(O + V(-32, 9, 0), n=13, seed=seed + 1, lit=True)
    house_row(O + V(-19.5, -34, 0), n=7, facing=90, seed=seed + 2, lit=True)
    house_row(O + V(19.5, 6, 0), n=7, facing=-90, seed=seed + 3, lit=True)
    for (x, y) in [(-15, -6), (15, -6), (-15, -20), (15, -20)]:
        cyl(0.9, 0.45, O + V(x, y, 0), STONE, seg=20, name="planter")
        tree(O + V(x, y, 0.45), kind="round", h=5.2, seed=int(abs(x * 3 + y)) + seed)
    for x in (-10.5, 10.5):
        lamp_post(O + V(x, 2.5, Z), lit=False)
    cart(O + V(12, -1.5, Z), rot=25); barrel(O + V(13.8, 0.2, Z)); barrel(O + V(14.5, -0.6, Z)); crate(O + V(10.2, 0.8, Z), rot=12)
    bench(O + V(-12, -2, Z)); bush(O + V(-17, 4, Z), r=0.8); bush(O + V(17, 3.5, Z), r=0.8)
    mountains(O, n=10, h=(16, 30), seed=seed + 4, color="#c3a3b6")
    clouds(O, n=14, radius=95, height=(24, 38), seed=seed + 5, color="#fbe0cf")
    scatter(O + V(0, -48, 0), size=(90, 24), n=300, seed=seed + 6)


# ====================================================================== ST: the street where it started
street_set(ST, 10)
# the cathedral spire at the end of the street (Strasbourg's landmark), far behind the houses
SP = ST + V(6, 46, 0)
box((10, 10, 22), SP, M("#c48a76", "stone", scale=1.6), bevel=0.1, name="cathedral_tower")
box((6, 6, 12), SP + V(0, 0, 22), M("#c48a76", "stone", scale=1.4), bevel=0.08, name="cathedral_belfry")
cone(3.4, 16, SP + V(0, 0, 34), M("#b07a68", "stone"), seg=8, name="cathedral_spire")
sign("1518", ST + V(-6.5, 3.6, Z), w=1.4, h=0.6, board="#6b4423")

t_pocos = W(1, "pocos")
tro = char("troffea", ST + V(0, -3.0, Z), face=1, expr="happy")
dance(tro, 0.0, W(2, "Así") + 0.4, seed=1, amp=0.09, faces=("laugh",))
tro.expr(W(0, "paró"), "dizzy")
# the street watches: shocked at first, then they start to dance too ("decenas de vecinos bailaban con ella")
ST_SPOTS = [(-4.2, -1.2, 1), (-5.4, -2.8, 1), (-3.6, -5.6, 1), (-6.2, -5.0, 1), (4.0, -1.0, -1), (5.3, -2.6, -1), (3.8, -5.9, -1),
            (6.4, -4.4, -1), (-2.0, -7.6, 1), (2.2, -7.8, -1), (-7.6, -1.6, 1), (7.8, -1.2, -1), (-1.6, 0.4, 1), (1.8, 0.6, -1)]
for k, (x, y, fc) in enumerate(ST_SPOTS):
    c = char(f"crowd_{k + 1:02d}", ST + V(x, y, Z), face=fc, expr="neutral")
    rr = random.Random(100 + k)
    c.expr(W(0, "bailar") + rr.uniform(0, 0.4), rr.choice(["shocked", "worried", "shocked"]))
    if rr.random() < 0.5:
        c.gesture(W(0, "calle") + rr.uniform(0, 0.4), W(0, "paró") + 0.3, rr.choice(["point", "cover", "facepalm"]))
    c.expr(W(0, "paró") + rr.uniform(0, 0.2), rr.choice(["shocked", "dizzy"]))
    t_join = t_pocos + 0.15 + k * 0.12          # one after another they join in
    dance(c, t_join, W(2, "Así") + 0.4, seed=200 + k, amp=0.06)

# ====================================================================== CO: the city council room
tile_floor(CO + V(0, -0.4, 0), size=(9.0, 7.6), tile=0.42, a="#7a4e2e", b="#6a4024", grout="#2a1a10", var=0.1, seed=31)
carpet(CO + V(0.0, 0.4, 0.0), size=(4.4, 3.2), color="#5a1e22", border="#24324e", pattern="brocade")
WALLC = "#8a6a4a"
BW_ = [V(4.5, 2.675, 0), V(-4.2, 2.675, 0)]
LW_ = [V(-4.075, 2.8, 0), V(-4.075, -3.6, 0)]
RW_ = [V(4.375, -3.6, 0), V(4.375, 2.8, 0)]
WIN_X = -2.3
plaster(CO + BW_[0], CO + BW_[1], h=3.7, color=WALLC, holes=[(4.5 - WIN_X - 0.65, 1.05, 4.5 - WIN_X + 0.65, 3.3, True)])
plaster(CO + LW_[0], CO + LW_[1], h=3.7, color=WALLC)
plaster(CO + RW_[0], CO + RW_[1], h=3.7, color=WALLC)
for a_, b_ in (BW_, LW_, RW_):
    panelling(CO + a_, CO + b_, h=1.0, color="#4a2c1a", panel=0.85)
    moulding(CO + a_, CO + b_, 1.0, "chair", color="#3a2214")
    moulding(CO + a_, CO + b_, 3.7, "crown", color="#e6d6b8", scale=1.2)
beam_ceiling(CO + V(0.15, -0.4, 0), size=(8.5, 6.6), z=3.7, color="#3e2616", plaster_col="#d9c8a8", spacing=1.25)
arch_window(CO + V(WIN_X, 2.72, 1.05), w=1.3, h=2.25, rot=0, frame="#3a2a1c", glass="#fff1d6", glow=2.0)
drapes(CO + V(WIN_X, 2.58, 3.55), w=2.3, h=3.4, color="#7e1a22", tieback=0.6, open_k=0.32)
light_shaft(CO + V(WIN_X, 2.6, 2.3), CO + V(-1.2, 0.2, 0.02), w=1.05, w2=1.6, strength=0.15)
light("AREA", CO + V(WIN_X, 3.6, 2.6), energy=900, color=(1.0, 0.86, 0.64), radius=1.4, reach=14, rot=(-62, 0, 0), name="window_sun")
light("AREA", CO + V(-0.4, -2.4, 3.3), energy=650, color=(1.0, 0.86, 0.72), radius=3.5, reach=14, rot=(25, 0, 0), name="council_fill")
light("AREA", CO + V(2.6, 0.2, 3.5), energy=120, color=(0.75, 0.82, 1.0), radius=2.5, reach=10, name="council_cool")
banner(CO + V(0.6, 2.6, 1.3), w=0.9, h=2.1, color="#7a1c22", emblem="#d9ac3c")
for sx_ in (-0.4, 1.6):
    sconce(CO + V(sx_, 2.67, 2.05), seed=int(sx_ * 10) + 40)
bookcase(CO + V(3.0, 2.42, 0), w=1.6, h=2.7, seed=33)
bookcase(CO + V(4.15, 0.4, 0), w=1.7, h=2.7, rot=-90, seed=34)
fireplace(CO + V(-4.07, -0.8, 0), rot=90, w=1.6, h=1.35, color="#b9ab95", seed=36)
chandelier(CO + V(0.2, 0.2, 3.7), r=0.7, drop=1.0, energy=120, seed=3)
table(CO + V(0.2, 0.2, 0), w=2.2, d=1.0, color="#4a2a18")
desk_set(CO + V(0.6, 0.15, 0.78), seed=2)
papers(CO + V(-0.3, 0.1, 0.785), n=7, seed=5)
for (x, rot) in ((-1.3, 90), (1.7, -90)):
    chair(CO + V(x, 0.3, 0), rot=rot, color="#4a2a18")
co1 = char("consejero", CO + V(-0.75, 1.05, 0), face=1, expr="worried")
co2 = char("consejero2", CO + V(1.05, 1.15, 0), face=-1, expr="worried")
t_idea = W(2, "idea")
co1.gesture(W(2, "Así"), t_idea - 0.1, "scratch"); co1.expr(W(2, "ciudad"), "determined")
co1.expr(t_idea, "grin"); co1.gesture(t_idea, W(3, "Construyó") + 0.3, "raise"); co1.gag(t_idea, W(3, "Construyó") + 0.3, "exclaim")
co2.gesture(W(2, "Así") + 0.1, W(2, "tuvo"), "shrug")
co2.expr(t_idea + 0.15, "happy"); co2.gesture(t_idea + 0.15, W(3, "Construyó") + 0.3, "point")
co1.say(W(2, "tuvo"), W(3, "Construyó") - 0.1)

# ====================================================================== SG: the market square with the stage
street_set(SG, 40)
STG = SG + V(0, 3.2, 0)
SW, SD, SH = 7.0, 3.6, 1.0
box((SW, SD, SH), STG, PLANK, bevel=0.03, name="stage")
box((SW + 0.2, SD + 0.2, 0.08), STG + V(0, 0, SH - 0.04), DPLANK, bevel=0.02, name="stage_top")
for k in range(3):
    box((1.6, 0.4, 0.33 * (k + 1)), STG + V(-2.2, -SD / 2 - 0.2 - 0.4 * (2 - k), 0), DPLANK, bevel=0.01, name="stage_step")
for sx in (-1, 1):
    box((0.14, 0.14, 3.2), STG + V(sx * (SW / 2 - 0.1), SD / 2 - 0.1, SH), DPLANK, bevel=0.01, name="stage_post")
box((SW, 0.12, 0.5), STG + V(0, SD / 2 - 0.1, SH + 2.9), RED, bevel=0.01, name="stage_banner")
for k in range(9):
    x = -SW / 2 + 0.4 + k * (SW - 0.8) / 8
    ball(0.16, STG + V(x, SD / 2 - 0.25, SH + 2.78), GOLD if k % 2 else CREAMF, squash=(1, 0.6, 1.3), seg=10, name="bunting")
# the stage is built on "Construyó": it grows up out of the square
stage_parts = [o for o in bpy.data.objects if o.name.startswith(("stage", "bunting"))]
t_con = W(3, "Construyó")
stage_g = group(stage_parts, "stage_g", at=STG)
stage_g.scale = (1, 1, 0.001); stage_g.keyframe_insert("scale", frame=max(1, fr(t_con - 0.05)))
stage_g.scale = (1, 1, 1.12); stage_g.keyframe_insert("scale", frame=fr(t_con + 0.45))
stage_g.scale = (1, 1, 1.0); stage_g.keyframe_insert("scale", frame=fr(t_con + 0.65))
# the musicians climb on and play from "contrató músicos" to the end
t_mus = W(3, "contrató")
DRUM = M("#c0392b", "paint")
mus = []
for k, x in enumerate((-1.8, 0.0, 1.8)):
    m_ = char(f"musico_{k + 1:02d}", STG + V(x, 0.2, SH + 0.04), face=(1 if x < 0 else -1), expr="happy")
    window_vis(m_, t_mus, None)
    m_.bounce(t_mus, T.dur, amp=0.04, hz=2.6)
    m_.gesture(t_mus, T.dur, ["hold", "raise", "hold"][k])
    m_.gag(t_mus + 0.1, T.dur, "notes")
    m_.expr(W(4, "bailar"), "laugh")
    mus.append(m_)
drum = group([cyl(0.32, 0.42, STG + V(-1.8, -0.35, SH + 0.55), DRUM, axis="Y", seg=24, origin="center", name="drum"),
              cyl(0.33, 0.04, STG + V(-1.8, -0.57, SH + 0.55), CREAMF, axis="Y", seg=24, origin="center", name="drum_skin")], "drum_g")
show_at(drum, on_cut(t_mus) - PAD, None)
prop_bounce(drum, t_mus, T.dur, amp=0.04, hz=2.6)
# the dancing crowd in front of the stage, Troffea in the middle
SG_SPOTS = crowd_spots(SG + V(0, -3.5, Z), 16, spread=(6.0, 3.2), seed=7, min_gap=1.15)
tro2 = char("troffea", SG + V(0, -1.6, Z), face=1, expr="laugh")
dance(tro2, W(3, "Construyó") - 0.4, T.dur, seed=9, amp=0.1, faces=("laugh",))
tro2.expr(W(4, "todavía"), "dizzy")
for k, p in enumerate(SG_SPOTS):
    if abs(p.x - SG.x) < 1.0 and abs(p.y - (SG.y - 1.6)) < 1.0:
        continue
    c = char(f"crowd_{(k % 16) + 1:02d}", V(p.x, p.y, Z), face=(1 if p.x < SG.x else -1))
    dance(c, W(3, "Construyó") - 0.4 + k * 0.03, T.dur, seed=300 + k, amp=0.07)
    c.expr(W(4, "todavía") + random.Random(k).uniform(0, 0.3), random.choice(["dizzy", "laugh", "shocked"]))

# ====================================================================== the shots
S, I = "golden_hour", "interior"
t_calle = W(0, "calle"); t_l1 = W(1, "En"); t_asi = W(2, "Así"); t_mus = W(3, "contrató"); t_cre = W(4, "Creían")
t_tod = W(4, "todavía")
# 1 hook (0.00): Troffea already dancing, a fast opening push and an arc
c1 = Cam(0.0, t_calle, tro, size="full", height="chest", yaw=20, dist=3.0, pitch=-3, screen=(0.5, 0.5), look=S, name="hook").hook(0.9).arc(-14)
# 2 "una calle de Estrasburgo, y no paró": crane up to show the street, the neighbours and the cathedral spire
c2 = Cam(t_calle, t_l1, ST + V(0, -2.5, 1.2), size="set", yaw=-18, dist=11, pitch=4, look=S, name="street")
c2.crane(16, rise=1.5, dur=2.2, shape="tail")
# 3 "En pocos días, decenas de vecinos bailaban con ella": orbit round the growing dance, fast in, slow out
c3 = Cam(t_l1, t_asi, ST + V(0, -3.5, 1.0), size="wide", height="eye", yaw=35, dist=7.0, look=S, name="neighbours")
c3.orbit(-45, dur=2.6, shape="tail")
# 4 HARD CUT "Así que la ciudad tuvo una idea": the council room, pushing in on the idea
c4 = Cam(t_asi, t_con, CO + V(0.15, 1.1, 1.25), size="medium", height="chest", yaw=-8, dist=3.4, into="cut", look=I, name="council")
c4.push(0.9, at=t_idea - 0.25, dur=0.9, shape="snap")
# 5 "Construyó un escenario": the stage rises in the square, a low wide that cranes up as it grows
c5 = Cam(t_con, t_mus, STG + V(0, 0, 1.0), size="wide", height="high", yaw=-25, dist=10.0, look=S, name="stage")
c5.crane(10, rise=0.8, dur=1.6, shape="tail")
# 6 "y contrató músicos": close on the musicians playing
c6 = Cam(t_mus, t_cre, mus[1], size="medium", height="chest", yaw=15, dist=3.6, look=S, name="musicians").arc(-12)
# 7 "Creían que la cura era bailar": Troffea in the dancing crowd
c7 = Cam(t_cre, t_tod, tro2, size="full", height="eye", yaw=-20, dist=3.4, look=S, name="cure").push(0.5)
# 8 HARD CUT "todavía más": high and pulling back over the whole dancing square, stage and all
c8 = Cam(t_tod, T.dur, SG + V(0, -1.0, 1.0), size="wide", height="high", yaw=8, dist=8.5, into="cut", look=S, name="more")
c8.pull(0.6, dur=1.0, shape="tail")


# ---------------------------------------------------------------- foreground props close to the lens
def fg_put(cam, kind, dist, sx, sy=0.93, seed=0):
    t = 0.5 * (cam.t0 + cam.t1)
    p = cam.point(t, dist, sx, sy); at = V((p.x, p.y, Z))
    if kind == "barrels":
        obs = [barrel(at), barrel(at + V(0.62, 0.25, 0), r=0.28, h=0.75)]
    elif kind == "crates":
        obs = [crate(at, s=0.62, rot=12), crate(at + V(0.08, 0.05, 0.62), s=0.5, rot=-20)]
    else:
        obs = [bush(at, r=0.55, seed=seed)]
    for o_ in obs:
        show_at(o_, cam.t0 - PAD, cam.t1 + PAD)


fg_put(c1, "barrels", 2.6, 0.9, seed=1)
fg_put(c3, "crates", 2.8, 0.1, seed=2)
fg_put(c7, "bush", 2.4, 0.9, seed=3)

# ---------------------------------------------------------------- skylines, lamps, litter, line art
for k_, o_ in enumerate((ST, SG)):
    skyline(o_, seed=500 + k_)
litter(ST + V(0, -4, 0), size=(30, 22), n=1800, seed=41)
litter(SG + V(0, -4, 0), size=(30, 22), n=1800, seed=42)
ink_outlines()

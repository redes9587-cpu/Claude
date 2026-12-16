"""scene.py: "La bomba que rebotaba" (Monstruos del cielo 1): the 1943 bouncing bomb, told at museum level.

14 shots, one per beat of script.md.
Lake shots: a curved stone dam with two towers, a lake in front, a valley with fields behind.
Workshop shots: the barrel-shaped bomb on a stand, spinning backwards, in orange.
Garden shots: Wallis's tub of water, a catapult and a marble skipping (first and last shots rhyme: from behind, toward a dam).
"""
import math

from mathutils import Vector

import bkit as K

Shot = K.Shot

DAM_R = 420.0        # the dam's arc radius (it bulges toward the lake)
DAM_HALF = 130.0     # half its length (metres)
DAM_TOP = 7.0        # top of the wall above the water
DAM_DEEP = -26.0     # foot of the wall (valley floor behind it)
BOMB_R = 0.76
BOMB_L = 1.52
G = 9.8


# ---------------------------------------------------------------- materials
def water_mat(name="Water", hex_color="#27453f", alpha=1.0, ripple=0.25, scale=0.08):
    m = K.mat(name, hex_color, metal=0.0, rough=0.28, alpha=alpha)
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    K._try(nz.inputs["Detail"], "default_value", 6.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = ripple
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


def stone():
    return K.mat("DamStone", "#a29a8c", rough=0.85)


def orange():
    return K.mat("BombOrange", "#f2861e", metal=0.3, rough=0.4)


# ---------------------------------------------------------------- the dam and its lake
def dam_x_to_y(x):
    """front face of the dam (lake side) at this x: an arc that bulges toward the lake (-Y)"""
    return DAM_R - math.sqrt(max(0.0, DAM_R ** 2 - x * x))


def dam(breach=False):
    sm = stone()
    n = 26
    xs = [-DAM_HALF + 2 * DAM_HALF * i / n for i in range(n + 1)]
    for i in range(n):
        if breach and 11 <= i <= 14:
            # the breach: only a broken stub stays at the bottom
            x0, x1 = xs[i], xs[i + 1]
            xm = (x0 + x1) / 2
            K.box(f"Stub{i}", (x1 - x0 + 0.2, 12.0, 6.0), loc=(xm, dam_x_to_y(xm) + 6.0, DAM_DEEP + 3.0), mat=sm,
                  rot=(0, 0, math.degrees(math.atan2(dam_x_to_y(x1) - dam_x_to_y(x0), x1 - x0))))
            continue
        x0, x1 = xs[i], xs[i + 1]
        xm = (x0 + x1) / 2
        ang = math.degrees(math.atan2(dam_x_to_y(x1) - dam_x_to_y(x0), x1 - x0))
        h = DAM_TOP - DAM_DEEP
        # a wall that is thick at the foot: a tall slab plus a buttress slope on the valley side
        K.box(f"Wall{i}", (x1 - x0 + 0.25, 9.0, h), loc=(xm, dam_x_to_y(xm) + 4.5, DAM_DEEP + h / 2), mat=sm, rot=(0, 0, ang))
        K.box(f"Foot{i}", (x1 - x0 + 0.25, 16.0, h * 0.55), loc=(xm, dam_x_to_y(xm) + 12.0, DAM_DEEP + h * 0.27), mat=sm, rot=(0, 0, ang))
        K.box(f"Rail{i}", (x1 - x0 + 0.25, 1.0, 0.9), loc=(xm, dam_x_to_y(xm) + 0.5, DAM_TOP + 0.45), mat=sm, rot=(0, 0, ang))
    roof = K.mat("TowerRoof", "#4e4a48", rough=0.7)
    towers = []
    for k, x in enumerate((-48.0, 48.0)):
        y = dam_x_to_y(x) + 4.5
        t = K.box(f"Tower{k}", (8.0, 9.5, 11.0), loc=(x, y, DAM_TOP + 5.5), mat=sm)
        K.box(f"TowerRoof{k}", (9.0, 10.5, 1.2), loc=(x, y, DAM_TOP + 11.6), mat=roof)
        K.cyl(f"TowerCap{k}", r=3.0, r2=0.3, depth=4.0, loc=(x, y, DAM_TOP + 14.2), mat=roof, segs=4)
        towers.append(Vector((x, y, DAM_TOP + 6)))
    return towers


def lake(ctx, night=False, sun_az=-55, water_alpha=1.0, breach=False, factories=True):
    if night:
        K.dark_world("#1c2d52", 1.0)
        K.sun(rot_deg=(55, 0, 150), energy=2.6, color="#a9bfff")
    else:
        K.sky_sun(az_deg=sun_az)
    wm = water_mat(alpha=water_alpha, hex_color="#14222e" if night else "#1d3a40")
    water = K.mesh_obj("Lake", [(-6000, -9000, 0), (6000, -9000, 0), (6000, 2, 0), (-6000, 2, 0)], [(0, 1, 2, 3)], wm)
    fm = K.fields_mat() if not night else K.mat("NightFields", "#1d2a1f", rough=0.95)
    K.mesh_obj("Valley", [(-6000, 8, DAM_DEEP), (6000, 8, DAM_DEEP), (6000, 9000, DAM_DEEP), (-6000, 9000, DAM_DEEP)], [(0, 1, 2, 3)], fm)
    hill = K.mat("Hills", "#4f6b3a" if not night else "#18241a", rough=0.95)
    for s in (-1, 1):
        # the valley sides the dam is built between (they also hide where the lake meets the valley)
        K.box(f"Shoulder{s}", (3000, 700, 60), loc=(s * (DAM_HALF + 1500 - 4), 250, DAM_TOP - 30 + 6), mat=hill)
        for k in range(6):
            K.sphere(f"Hill{s}{k}", r=180, loc=(s * (DAM_HALF + 160 + 260 * k), -300 - 380 * k, -120 + 18 * k), mat=hill, scale=(1.0, 1.6, 0.8))
    towers = dam(breach)
    if factories and not night:
        brick = K.mat("Brick", "#7b4a36", rough=0.8)
        dark = K.mat("Chimney", "#3a3330", rough=0.8)
        for k in range(9):
            x, y = -260 + 65 * k, 900 + 160 * (k % 3)
            K.box(f"Factory{k}", (40, 26, 14), loc=(x, y, DAM_DEEP + 7), mat=brick)
            K.cyl(f"Stack{k}", r=2.2, depth=46, loc=(x + 12, y + 6, DAM_DEEP + 23), mat=dark, segs=12)
    return water, towers


# ---------------------------------------------------------------- the Lancaster (plain shapes, our own model)
def lancaster(name="Lanc", bomb=True, scale=1.0):
    root = K.empty(name)
    body = K.mat("LancBody", "#59604a", rough=0.55)
    belly = K.mat("LancBelly", "#17181a", rough=0.6)
    glass = K.mat("LancGlass", "#2b3e52", metal=0.2, rough=0.08)
    K.loft(name + "_fus", [(-11.0, 0.25, 0.35, 0.7), (-8.5, 0.75, 0.95, 0.35), (-2.0, 1.0, 1.3, 0.0), (4.0, 1.0, 1.3, 0.0),
                            (7.5, 0.95, 1.2, 0.05), (9.4, 0.75, 0.85, -0.05), (10.4, 0.35, 0.4, -0.1)], mat=body, parent=root)
    K.sphere(name + "_canopy", r=0.8, loc=(0, 6.2, 1.15), mat=glass, parent=root, scale=(1.0, 1.7, 0.75))
    K.sphere(name + "_nose", r=0.55, loc=(0, 10.2, -0.1), mat=glass, parent=root, scale=(1.0, 1.0, 1.0))
    K.sphere(name + "_tailturret", r=0.55, loc=(0, -11.2, 0.7), mat=glass, parent=root)
    K.wing(name + "_wing", span=31.0, chord=4.3, thick=0.5, loc=(0, 0.6, -0.05), mat=body, parent=root)
    K.wing(name + "_tailplane", span=10.0, chord=2.1, thick=0.22, loc=(0, -9.9, 0.7), mat=body, parent=root)
    for s in (-1, 1):
        pts = [(-1.2 + 1.2 * math.cos(a), 1.9 * math.sin(a)) for a in [2 * math.pi * i / 16 for i in range(16)]]
        fin = K.extrude_poly(f"{name}_fin{s}", pts, depth=0.18, plane="YZ", mat=body, parent=root, loc=(s * 5.0, -9.6, 1.1))
    props, blurs = [], []
    pm = K.mat("PropBlack", "#141414", rough=0.5)
    for k, x in enumerate((-8.6, -4.3, 4.3, 8.6)):
        K.cyl(f"{name}_nac{k}", r=0.62, r2=0.5, depth=4.2, axis="Y", loc=(x, 2.0, -0.1), mat=body, parent=root)
        K.cyl(f"{name}_naclow{k}", r=0.45, depth=3.0, axis="Y", loc=(x, 1.2, -0.55), mat=belly, parent=root)
        hub = K.empty(f"{name}_hub{k}", (x, 4.25, -0.1), parent=root)
        pr = K.propeller(f"{name}_prop{k}", radius=1.65, blades=3, mat=pm, parent=hub, chord=0.3, hub_r=0.2)
        bl = K.prop_blur_disc(f"{name}_blur{k}", radius=1.65, parent=hub, alpha=0.12, hex_color="#2a2a2a")
        props.append(pr)
        blurs.append(bl)
    for x in (-11.0, 11.0):
        K.roundel(f"{name}_roundel{x}", size=1.6, plane="XY", parent=root, loc=(x, 0.4, 0.22))
    out = {"root": root, "props": props, "blurs": blurs}
    if bomb:
        steel = K.mat_dark_metal()
        broot = K.empty(name + "_bomb", (0, 0.6, -1.75), parent=root)
        drum(name + "_drum", broot)
        for s in (-1, 1):
            K.strut(f"{name}_arm{s}", (s * 1.05, 1.6, -0.9), (s * 0.85, 0.6, -1.75), r=0.07, mat=steel, parent=root)
            K.strut(f"{name}_arm2{s}", (s * 1.05, -0.4, -0.9), (s * 0.85, 0.6, -1.75), r=0.07, mat=steel, parent=root)
        out["bomb"] = broot
    root.scale = (scale, scale, scale)
    return out


def drum(name, parent, mat_=None):
    """the barrel-shaped bomb, its axis along X; dark bands and end marks make its spin easy to see"""
    om = mat_ or orange()
    dark = K.mat("BombBand", "#2a2523", rough=0.5)
    K.cyl(name, r=BOMB_R, depth=BOMB_L, axis="X", mat=om, parent=parent, segs=48)
    for k in range(4):
        a = k * math.pi / 2
        band = K.box(f"{name}_band{k}", (BOMB_L + 0.01, 0.1, 0.02), loc=(0, BOMB_R * math.cos(a), BOMB_R * math.sin(a)), mat=dark, parent=parent)
        band.rotation_euler = (a + math.pi / 2, 0, 0)
    for s in (-1, 1):
        K.cyl(f"{name}_ring{s}", r=BOMB_R * 1.04, depth=0.1, axis="X", loc=(s * (BOMB_L / 2 - 0.08), 0, 0), mat=dark, parent=parent, segs=48)
        m = K.box(f"{name}_mark{s}", (0.02, 0.12, BOMB_R * 1.6), loc=(s * (BOMB_L / 2 + 0.005), 0, 0), mat=dark, parent=parent)


def spin_props(P, t, fast=True):
    for pr, bl in zip(P["props"], P["blurs"]):
        K.spin(pr, bl, t, 30.0 if fast else 1.2, show_blur=fast, visual_rev_per_s=2.1)


def splash(name, loc, scale=1.0):
    m = K.mat(name + "Mat", "#f4f7f8", rough=0.4, alpha=0.85)
    col = K.cyl(name, r=1.2 * scale, r2=0.2 * scale, depth=1.0, loc=loc, mat=m, segs=20)
    ring = K.torus(name + "_ring", R=1.0, r=0.12, loc=(loc[0], loc[1], 0.05), mat=K.unlit(name + "Ring", "#ffffff", 1.2, alpha=0.8))
    col.scale = (1, 1, 0.001)
    ring.scale = (0.001, 0.001, 0.001)
    return {"col": col, "ring": ring, "loc": Vector(loc), "s": scale}


def set_splash(sp, t, t0, height=8.0, life=1.6):
    a = (t - t0) / life
    if a < 0 or a > 1:
        sp["col"].scale = (1, 1, 0.001)
        sp["ring"].scale = (0.001, 0.001, 0.001)
        return
    h = height * sp["s"] * math.sin(math.pi * min(1.0, a * 1.3)) + 0.001
    sp["col"].scale = (1 + a, 1 + a, h)
    sp["col"].location = (sp["loc"].x, sp["loc"].y, h / 2)
    r = sp["s"] * (1 + 6 * a)
    sp["ring"].scale = (r, r, 1)


def hops(contacts, heights, t_start, t_each):
    """a skipping path: contacts = [(y, z) ...] touch points, heights = arc heights; returns pos(t)->(y, z), touch times"""
    durs = []
    for k in range(len(contacts) - 1):
        durs.append(t_each * (0.55 + 0.45 * (contacts[k + 1][0] - contacts[k][0]) / max(1e-6, contacts[1][0] - contacts[0][0])))
    times = [t_start]
    for d in durs:
        times.append(times[-1] + d)

    def pos(t):
        if t <= times[0]:
            return contacts[0]
        for k in range(len(durs)):
            if times[k] <= t <= times[k + 1]:
                u = (t - times[k]) / durs[k]
                y = K.lerp(contacts[k][0], contacts[k + 1][0], u)
                z = K.lerp(contacts[k][1], contacts[k + 1][1], u) + 4 * heights[k] * u * (1 - u)
                return (y, z)
        return contacts[-1]
    return pos, times


# ---------------------------------------------------------------- the garden: tub, catapult, marble
TUB_L, TUB_W, TUB_H = 2.2, 0.7, 0.42


def garden(ctx, toy_dam=False):
    K.sky_sun(az_deg=-60)
    lawn = K.mat("Lawn", "#5b8a3a", rough=0.95)
    K.mesh_obj("Lawn", [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], lawn)
    fence = K.wood_mat("Fence", light="#9a7350", dark="#6b4b30")
    for k in range(-14, 15):
        K.box(f"Fence{k}", (0.12, 0.06, 1.6), loc=(k * 0.5, 6.0, 0.8), mat=fence)
    K.box("FenceRail", (15, 0.05, 0.1), loc=(0, 5.96, 1.2), mat=fence)
    wood = K.wood_mat("Tub", light="#a8774a", dark="#6e4728", stripes=True)
    hw, hl = TUB_W / 2, TUB_L / 2
    K.box("TubFloor", (TUB_W, TUB_L, 0.05), loc=(0, 0, 0.025), mat=wood)
    for s in (-1, 1):
        K.box(f"TubSide{s}", (0.05, TUB_L + 0.1, TUB_H), loc=(s * (hw + 0.025), 0, TUB_H / 2), mat=wood, bevel_w=0.01)
        K.box(f"TubEnd{s}", (TUB_W + 0.1, 0.05, TUB_H), loc=(0, s * (hl + 0.025), TUB_H / 2), mat=wood, bevel_w=0.01)
    hoop = K.mat_dark_metal()
    for z in (0.08, TUB_H - 0.08):
        for s in (-1, 1):
            K.box(f"HoopS{z}{s}", (0.012, TUB_L + 0.12, 0.03), loc=(s * (hw + 0.055), 0, z), mat=hoop)
    wm = water_mat("TubWater", "#3d6a6a", ripple=0.05, scale=4.0)
    K.mesh_obj("TubWater", [(-hw, -hl, 0), (hw, -hl, 0), (hw, hl, 0), (-hw, hl, 0)], [(0, 1, 2, 3)], wm).location = (0, 0, TUB_H - 0.06)
    # the catapult: a forked stick on a little stand at the near end
    stick = K.wood_mat("Stick", light="#8a6040", dark="#5e3e26")
    base = Vector((0, -hl - 0.35, 0))
    K.strut("CatPost", base, base + Vector((0, 0, 0.46)), r=0.018, mat=stick)
    for s in (-1, 1):
        K.strut(f"CatFork{s}", base + Vector((0, 0, 0.46)), base + Vector((s * 0.07, 0, 0.58)), r=0.012, mat=stick)
    band = K.mat("Band", "#9a3a2a", rough=0.6)
    K.strut("CatBand", base + Vector((-0.07, -0.02, 0.58)), base + Vector((0.07, -0.02, 0.58)), r=0.004, mat=band)
    if toy_dam:
        K.box("ToyDam", (TUB_W - 0.04, 0.04, 0.12), loc=(0, hl - 0.06, TUB_H - 0.03), mat=stone())
        for s in (-1, 1):
            K.box(f"ToyTower{s}", (0.05, 0.05, 0.08), loc=(s * 0.17, hl - 0.06, TUB_H + 0.07), mat=stone())
    marble = K.sphere("Marble", r=0.022, mat=K.mat("Marble", "#f2861e", metal=0.1, rough=0.1, emit="#f2861e", emit_strength=0.4))
    wz = TUB_H - 0.06 + 0.022
    contacts = [(-hl - 0.3, 0.58), (-0.75, wz), (-0.25, wz), (0.15, wz), (0.47, wz), (0.72, wz), (0.9, wz)]
    heights = [0.04, 0.09, 0.07, 0.05, 0.035, 0.02]
    return {"marble": marble, "contacts": contacts, "heights": heights, "wz": wz}


def marble_rings(G_, n=6):
    rm = K.unlit("MarbleRing", "#ffffff", 1.4, alpha=0.75)
    rings = []
    for k in range(n):
        r = K.torus(f"MRing{k}", R=1.0, r=0.06, mat=rm, segs=40, rsegs=6)
        r.scale = (0.001, 0.001, 0.001)
        rings.append(r)
    return rings


def set_marble(Gd, rings, t, t0, t_each=0.3):
    pos, times = hops(Gd["contacts"], Gd["heights"], t0, t_each)
    y, z = pos(t)
    Gd["marble"].location = (0, y, z)
    for k, r in enumerate(rings):
        if k + 1 >= len(times):
            break
        a = (t - times[k + 1]) / 0.8
        cy = Gd["contacts"][k + 1][0]
        if 0 <= a <= 1:
            s = 0.02 + 0.09 * a
            r.location = (0, cy, Gd["wz"] - 0.02)
            r.scale = (s, s, s)
        else:
            r.scale = (0.001, 0.001, 0.001)
    return times


# ---------------------------------------------------------------- shots
def b_pov(ctx):
    water, towers = lake(ctx)
    P = lancaster("Lanc")
    return {"cam": K.Camera([(0, (6, -655, 30), (0, -470, 12), 30), (1, (3, -360, 26), (0, -170, 10), 32)], shake=0.15), "P": P}


def u_pov(st, t, u, ctx):
    y = K.lerp(-620, -320, u)
    st["P"]["root"].location = (0, y, 22)
    st["P"]["root"].rotation_euler = (0, math.radians(3 * math.sin(t * 0.8)), 0)
    spin_props(st["P"], t)
    st["cam"].update(u, t)


def b_year(ctx):
    lake(ctx)
    return {"cam": K.Camera([(0, (-70, -260, 95), (0, 40, -10), 26), (1, (40, -190, 70), (0, 120, -15), 28)], shake=0.2)}


def u_year(st, t, u, ctx):
    st["cam"].update(u, t)


def b_problem(ctx):
    lake(ctx, factories=False)
    P = lancaster("Lanc", bomb=False)
    steel = K.mat("PlainBomb", "#55585c", metal=0.6, rough=0.4)
    b = K.empty("PlainBomb")
    K.sphere("PlainBombBody", r=0.4, parent=b, mat=steel, scale=(1, 2.6, 1))
    for k in range(4):
        fin = K.box(f"PlainFin{k}", (0.02, 0.4, 0.5), loc=(0, -1.0, 0), mat=steel, parent=b)
        fin.rotation_euler = (0, k * math.pi / 2, 0)
    sp = splash("Splash", (0, -150, 0), scale=4.0)
    miss = K.torus("Miss", R=1.0, r=0.06, loc=(0, -150, 0.3), mat=K.unlit("MissRed", "#e8453c", 2.0))
    miss.scale = (0.001, 0.001, 0.001)
    cam = K.Camera([(0, (330, -240, 45), (0, -300, 45), 28), (1, (330, -140, 30), (0, -70, 6), 28)], shake=0.25)
    return {"cam": cam, "P": P, "b": b, "sp": sp, "miss": miss}


def u_problem(st, t, u, ctx):
    t0, t1 = ctx.T.beat("problem"), ctx.T.beat_end("problem")
    v = 62.0
    t_rel = t0 + 0.9
    ty = -360 + v * (t - t0)
    st["P"]["root"].location = (0, ty, 60)
    spin_props(st["P"], t)
    dt = t - t_rel
    land = math.sqrt(2 * 59 / G)
    if dt < 0:
        st["b"].location = (0, ty, 59)
        st["b"].rotation_euler = (0, 0, 0)
    elif dt < land:
        st["b"].location = (0, -360 + v * (t_rel - t0) + v * dt, 59 - 0.5 * G * dt * dt)
        st["b"].rotation_euler = (-math.atan2(G * dt, v), 0, 0)
    else:
        st["b"].location = (0, 0, -50)
    yl = -360 + v * (t_rel - t0) + v * land
    st["sp"]["loc"].y = yl
    st["sp"]["ring"].location.y = yl
    set_splash(st["sp"], t, t_rel + land, height=14)
    a = K.ramp(t, t_rel + land + 0.4, t_rel + land + 0.8)
    st["miss"].location = (0, yl, 0.3)
    s = 0.001 + 16 * a
    st["miss"].scale = (s, s, s)
    st["cam"].update(u, t)


def b_wallis(ctx):
    Gd = garden(ctx)
    rings = marble_rings(Gd)
    cam = K.Camera([(0, (1.9, -2.6, 1.35), (0, -0.3, 0.3), 30), (1, (1.2, -1.9, 0.95), (0, 0.1, 0.32), 32)], shake=0.01)
    return {"cam": cam, "G": Gd, "rings": rings}


def u_wallis(st, t, u, ctx):
    t0, t1 = ctx.T.beat("wallis"), ctx.T.beat_end("wallis")
    set_marble(st["G"], st["rings"], t, t0 + (t1 - t0) * 0.55, t_each=0.32)
    st["cam"].update(u, t)


def b_kids(ctx):
    Gd = garden(ctx)
    rings = marble_rings(Gd)
    cam = K.Camera([(0, (0.55, -0.6, 0.55), (0, 0.25, 0.36), 28), (1, (0.5, -0.2, 0.5), (0, 0.6, 0.36), 28)], shake=0.004)
    return {"cam": cam, "G": Gd, "rings": rings}


def u_kids(st, t, u, ctx):
    t0, t1 = ctx.T.beat("kids"), ctx.T.beat_end("kids")
    set_marble(st["G"], st["rings"], t, t0 - 0.35, t_each=0.3)
    st["cam"].update(u, t)


def workshop_drum():
    K.shed("Shed", size=(9.0, 12.0, 4.2), window="back", win_center=(0.0, 2.05), win_size=(2.4, 1.7))
    steel = K.mat("StandSteel", "#26272a", metal=0.7, rough=0.5)
    zc = 1.55
    for s in (-1, 1):
        K.stand(f"DrumStand{s}", height=zc - 0.05, width=0.35, depth=0.6, loc=(s * 1.15, 0, 0))
        K.cyl(f"Axle{s}", r=0.06, depth=0.45, axis="X", loc=(s * 0.98, 0, zc), mat=K.mat_steel())
    root = K.empty("Drum", (0, 0, zc))
    drum("Upkeep", root)
    return root, zc


def b_shape(ctx):
    root, zc = workshop_drum()
    cam = K.Camera([(0, (3.6, -4.6, 2.5), (0, 0, 1.35), 30), (1, (-2.0, -5.0, 2.1), (0, 0, 1.35), 32)], shake=0.01)
    return {"cam": cam, "drum": root}


def u_shape(st, t, u, ctx):
    st["drum"].rotation_euler = (0.25 * math.sin(t * 0.6), 0, 0)
    st["cam"].update(u, t)


def b_spin(ctx):
    root, zc = workshop_drum()
    am = K.unlit("SpinArrow", "#ffffff", 1.8)
    # a curved arrow beside the drum showing the spin: top goes back (-Y), bottom goes forward (+Y)
    arc = K.torus("Arrow", R=1.15, r=0.035, axis="X", loc=(0.9, 0, zc), mat=am, a0=200, a1=520 - 60, segs=64)
    head = K.cyl("ArrowHead", r=0.11, r2=0.0, depth=0.25, loc=(0, 0, 0), mat=am, segs=16)
    fwd = K.mat("ForwardArrow", "#56c271", rough=0.5)
    K.strut("FlyDir", (-1.9, -1.2, 0.35), (-1.9, 1.4, 0.35), r=0.03, mat=K.unlit("FlyLine", "#ffffff", 1.2, alpha=0.6))
    cam = K.Camera([(0, (4.0, -2.2, 2.1), (0, 0.1, 1.4), 22), (1, (3.9, 1.6, 1.9), (0, -0.1, 1.4), 22)], shake=0.01)
    return {"cam": cam, "drum": root, "arc": arc, "head": head, "zc": zc}


def u_spin(st, t, u, ctx):
    t0 = ctx.T.beat("spin")
    rate = 0.9 * K.smooth(min(1.0, (t - t0) / 1.2))
    ang = 2 * math.pi * 0.9 * max(0.0, (t - t0) - 0.6) if t - t0 > 0.6 else 0.0
    st["drum"].rotation_euler = (ang, 0, 0)
    # the arrow head sits at the end of the arc (angle 460 deg around X), pointing along the turn
    a = math.radians(460)
    st["head"].location = (0.9, 1.15 * math.cos(a), st["zc"] + 1.15 * math.sin(a))
    st["head"].rotation_euler = (a + math.pi, 0, 0)
    st["cam"].update(u, t)


def skip_path():
    contacts = [(-330.0, BOMB_R), (-210.0, BOMB_R), (-120.0, BOMB_R), (-55.0, BOMB_R), (-18.0, BOMB_R), (-BOMB_R - 0.2, BOMB_R + 0.3)]
    heights = [6.0, 4.0, 2.6, 1.4, 0.7]
    return contacts, heights


def b_skip(ctx):
    lake(ctx, factories=False)
    b = K.empty("Bomb")
    drum("SkipDrum", b)
    contacts, heights = skip_path()
    sps = [splash(f"Sp{k}", (0, c[0], 0), scale=0.8) for k, c in enumerate(contacts[1:-1])]
    cam = K.Camera([(0, (8, -12, 2.4), (0, 3, 1.0), 30), (1, (9, -13, 2.8), (0, 4, 1.2), 30)], shake=0.05)
    return {"cam": cam, "b": b, "sps": sps}


def u_skip(st, t, u, ctx):
    t0, t1 = ctx.T.beat("skip"), ctx.T.beat_end("skip")
    contacts, heights = skip_path()
    pos, times = hops(contacts, heights, t0 - 0.2, (t1 - t0 + 1.4) / 4.6)
    y, z = pos(t)
    st["b"].location = (0, y, z)
    st["b"].rotation_euler = (2 * math.pi * 1.4 * t, 0, 0)
    for k, sp in enumerate(st["sps"]):
        set_splash(sp, t, times[k + 1], height=5.0)
    st["cam"].update(u, t)
    st["cam"].ob.location.y += y


def b_wall(ctx):
    lake(ctx, water_alpha=0.62, factories=False)
    b = K.empty("Bomb")
    drum("WallDrum", b)
    sp = splash("WallSplash", (0, -2.0, 0), scale=0.7)
    glow = K.torus("WallRing", R=1.0, r=0.05, axis="Y", loc=(0, -0.2, -20), mat=K.unlit("WallRing", "#f2861e", 2.0))
    glow.scale = (0.001, 0.001, 0.001)
    cam = K.Camera([(0, (13, -17, 4.5), (0, -4, 0.5), 28), (1, (12, -15, 2.0), (0, -1, -9), 28)], shake=0.04)
    return {"cam": cam, "b": b, "sp": sp, "glow": glow}


def u_wall(st, t, u, ctx):
    t0, t1 = ctx.T.beat("wall"), ctx.T.beat_end("wall")
    t_hit = ctx.T.word("muro", beat="wall") - 0.5
    y_wall = -BOMB_R - 0.15
    if t < t_hit:
        a = (t - t0) / max(1e-6, t_hit - t0)
        y = K.lerp(-22, y_wall, a)
        z = BOMB_R + 1.2 * abs(math.sin(math.pi * a))
    else:
        d = t - t_hit
        y = y_wall
        z = BOMB_R + 0.3 - min(DAM_TOP * 0 + 24.0, 0.5 * 3.2 * d * d + 1.5 * d)
    st["b"].location = (0, y, z)
    st["b"].rotation_euler = (2 * math.pi * 1.2 * t, 0, 0)
    set_splash(st["sp"], t, t_hit, height=2.5)
    a = K.ramp(t, t1 - 1.2, t1 - 0.8)
    st["glow"].location = (0, y_wall + 0.2, z)
    s = 0.001 + 1.6 * a
    st["glow"].scale = (s, s, s)
    st["cam"].update(u, t)


def night_plane(ctx, y0=-500):
    water, towers = lake(ctx, night=True, factories=False)
    P = lancaster("Lanc")
    for k, x in enumerate((-0.9, 0.9)):
        pass
    return P


def b_height(ctx):
    P = night_plane(ctx)
    dash = K.unlit("Dash", "#ffffff", 2.0, alpha=0.85)
    ticks = []
    for k in range(9):
        ticks.append(K.box(f"Tick{k}", (0.25, 0.25, 1.2), mat=dash))
    cam = K.Camera([(0, (70, -30, 12), (0, 0, 10), 28), (1, (64, 8, 10), (0, 0, 10), 28)], shake=0.12)
    return {"cam": cam, "P": P, "ticks": ticks}


def u_height(st, t, u, ctx):
    t0 = ctx.T.beat("height")
    y = -380 + 60 * (t - t0)
    st["P"]["root"].location = (0, y, 18 + 1.8)
    spin_props(st["P"], t)
    show = K.ramp(t, ctx.T.word("18") - 0.2, ctx.T.word("18") + 0.3)
    for k, tk in enumerate(st["ticks"]):
        z = 0.8 + k * 2.0
        tk.location = (3.5, y + 0.6, z)
        tk.scale = (1, 1, show if k / 9 < show else 0.001)
    # camera rides alongside
    st["cam"].update(u, t)
    st["cam"].ob.location.y += y


def beam(name, mat):
    ob = K.cyl(name, r=0.12, r2=1.4, depth=1.0, mat=mat, segs=24, cap=False)
    ob.rotation_mode = "QUATERNION"
    return ob


def place_beam(ob, p0, p1):
    d = p1 - p0
    ob.location = (p0 + p1) / 2
    ob.scale = (1, 1, d.length)
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())


LAMP_A, LAMP_B, MEET_Y, GOOD_H = Vector((0, 8.0, -1.0)), Vector((0, -3.0, -1.2)), 2.0, 18.0


def lamp_spots(h):
    """where the two beams hit the water when the plane's centre is h metres up (they meet at GOOD_H)"""
    out = []
    for L in (LAMP_A, LAMP_B):
        drop = h + L.z
        good = GOOD_H + L.z
        out.append(L.y + (MEET_Y - L.y) * drop / good)
    return out


def b_lights(ctx):
    P = night_plane(ctx)
    bm = K.unlit("Beam", "#fff3c8", 1.2, alpha=0.22)
    beams = [beam("BeamA", bm), beam("BeamB", bm)]
    spm = K.unlit("Spot", "#fff6d6", 4.0, alpha=0.9)
    spots = [K.cyl(f"Spot{k}", r=1.4, depth=0.02, mat=spm, segs=32) for k in range(2)]
    ok = K.torus("OkRing", R=3.4, r=0.16, mat=K.unlit("OkGreen", "#56c271", 3.0))
    bad = K.torus("BadRing", R=3.4, r=0.16, mat=K.unlit("BadRed", "#e8453c", 2.4))
    for k in range(2):
        K.cyl(f"Lamp{k}", r=0.22, depth=0.3, loc=(LAMP_A if k == 0 else LAMP_B), mat=K.unlit(f"LampGlow{k}", "#fff3c8", 6.0), parent=P["root"])
    cam = K.Camera([(0, (46, -34, 7), (0, 0, 12), 26), (1, (38, -24, 5), (0, 2, 9), 26)], shake=0.08)
    return {"cam": cam, "P": P, "beams": beams, "spots": spots, "ok": ok, "bad": bad}


def u_lights(st, t, u, ctx):
    t0, t1 = ctx.T.beat("lights"), ctx.T.beat_end("lights")
    t_ok = ctx.T.word("tocaban", beat="lights")
    a = K.smooth(K.ramp(t, t0 + 0.6, t_ok))
    h = K.lerp(34.0, GOOD_H, a)
    y = -300 + 58 * (t - t0)
    root = st["P"]["root"]
    root.location = (0, y, h)
    spin_props(st["P"], t)
    ys = lamp_spots(h)
    centre = Vector((0, y + MEET_Y, 0.05))
    for L, yy, bm, sp in zip((LAMP_A, LAMP_B), ys, st["beams"], st["spots"]):
        p0 = Vector((0, y + L.y, h + L.z))
        p1 = Vector((0, y + yy, 0.05))
        place_beam(bm, p0, p1)
        sp.location = p1
    good = t >= t_ok
    st["ok"].location = centre
    st["bad"].location = centre
    st["ok"].hide_render = not good
    st["bad"].hide_render = good
    rr = 1.0 + 1.4 * abs(ys[0] - ys[1]) / 12
    st["bad"].scale = (rr, rr, 1)
    st["cam"].update(u, t)
    st["cam"].ob.location.y += y
    tgt = st["cam"].ob.location.copy()


def b_raid(ctx):
    lake(ctx, night=True, factories=False)
    planes = [lancaster(f"L{k}") for k in range(3)]
    cam = K.Camera([(0, (22, 0, 5), (0, -230, 24), 48), (1, (22, 0, 5), (0, -30, 30), 32)], shake=0.12)
    return {"cam": cam, "planes": planes}


def u_raid(st, t, u, ctx):
    t0 = ctx.T.beat("raid")
    offs = [(0, 0, 0), (-34, -70, 6), (34, -130, 10)]
    for P, (ox, oy, oz) in zip(st["planes"], offs):
        y = -300 + 50 * (t - t0) + oy * 0.6
        P["root"].location = (ox, y, 22 + oz + 1.5 * math.sin(t * 0.7 + ox))
        P["root"].rotation_euler = (0, math.radians(4 * math.sin(t * 0.5 + oy)), 0)
        spin_props(P, t)
    st["cam"].update(u, t)


def b_result(ctx):
    lake(ctx, sun_az=-120, breach=True)
    foam = K.mat("Foam", "#e9f0f2", rough=0.35)
    flow = K.mat("Flow", "#a9c9cc", rough=0.2)
    xs = [-DAM_HALF + 2 * DAM_HALF * i / 26 for i in range(27)]
    xa, xb = xs[11], xs[15]
    w = xb - xa
    # the escaping water: a slope from the lake down into the valley, with foam blocks racing down it
    ramp_len = 70.0
    slope = math.atan2(-DAM_DEEP + 1, ramp_len)
    K.box("Outflow", (w, ramp_len, 1.0), loc=(0, dam_x_to_y(0) + ramp_len / 2 + 2, (DAM_DEEP + 1) / 2), mat=flow, rot=(-math.degrees(slope), 0, 0))
    K.box("FloodPool", (w * 6, 500, 1.0), loc=(0, ramp_len + 250, DAM_DEEP + 0.6), mat=flow)
    blobs = [K.sphere(f"Foam{k}", r=1.0 + 0.3 * (k % 3), mat=foam, scale=(0.7, 3.2, 0.3)) for k in range(48)]
    cam = K.Camera([(0, (-120, 260, 60), (0, 20, -6), 30), (1, (-70, 200, 40), (0, 10, -8), 32)], shake=0.2)
    return {"cam": cam, "blobs": blobs, "w": w, "len": ramp_len, "slope": slope}


def u_result(st, t, u, ctx):
    n = len(st["blobs"])
    for k, b in enumerate(st["blobs"]):
        ph = ((t * 0.45) + k / n) % 1.0
        x = (((k * 37) % 11) / 10 - 0.5) * st["w"] * 0.8
        y = 4 + ph * (st["len"] + 60)
        z = max(DAM_DEEP + 1.5, -ph * (st["len"]) * math.tan(st["slope"]) + 1.0) if y < st["len"] + 4 else DAM_DEEP + 1.4
        b.location = (x, y, z)
    st["cam"].update(u, t)


def b_kick(ctx):
    Gd = garden(ctx, toy_dam=True)
    rings = marble_rings(Gd)
    cam = K.Camera([(0, (0.12, -1.75, 0.72), (0, 0.4, 0.38), 30), (1, (0.08, -1.2, 0.62), (0, 0.9, 0.38), 32)], shake=0.006)
    return {"cam": cam, "G": Gd, "rings": rings}


def u_kick(st, t, u, ctx):
    t0, t1 = ctx.T.beat("kick"), ctx.T.beat_end("kick")
    set_marble(st["G"], st["rings"], t, t0 + 0.3, t_each=0.36)
    st["cam"].update(u, t)


def shots(T):
    return [
        Shot("pov", 0.0, b_pov, u_pov),
        Shot("year", T.beat("year"), b_year, u_year),
        Shot("problem", T.beat("problem"), b_problem, u_problem),
        Shot("wallis", T.beat("wallis"), b_wallis, u_wallis),
        Shot("kids", T.beat("kids"), b_kids, u_kids),
        Shot("shape", T.beat("shape"), b_shape, u_shape, world="dark"),
        Shot("spin", T.beat("spin"), b_spin, u_spin, world="dark"),
        Shot("skip", T.beat("skip"), b_skip, u_skip),
        Shot("wall", T.beat("wall"), b_wall, u_wall),
        Shot("height", T.beat("height"), b_height, u_height, world="dark"),
        Shot("lights", T.beat("lights"), b_lights, u_lights, world="dark"),
        Shot("raid", T.beat("raid"), b_raid, u_raid, world="dark"),
        Shot("result", T.beat("result"), b_result, u_result),
        Shot("kick", T.beat("kick"), b_kick, u_kick),
    ]

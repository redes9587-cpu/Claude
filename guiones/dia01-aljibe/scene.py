"""Cómo un hoyo en tu jardín se convierte en un aljibe: the 3D scene, keyed to the Spanish narration (T).
A box tank cut open at the section (y = 0), fed by the house downpipe through a first-flush diverter,
with a calmed inlet, a floating extractor to a pump, an overflow to a gravel soakaway, and a 1000 L tote for the litres fact."""
import math, random

R = random.Random(7)
SX, SY, SZ = 3.2, 2.6, 2.4                                   # the pit (x width, y depth back from the cut, z depth)
PROF = [(-SX / 2, -SZ), (SX / 2, -SZ), (SX / 2, 1.0), (-SX / 2, 1.0)]   # pit section, top above the lawn
TOP = -0.18                                                   # tank rim (just under the backfill)
WALL = 0.1
FLOOR = -SZ + WALL                                            # inside floor of the tank
FULL = -0.55                                                  # working water level
STORM = -0.42                                                 # level when the overflow runs
F = (0.0, 1.0, -1.0)                                          # camera focus: middle of the tank section
DP = (6.0, 9.68)                                              # downpipe on the house front, x / y
DIV = (2.45, 0.02)                                            # first-flush chamber at the cut face, x / y
INLET = (1.0, 0.42)                                           # where the feed pipe drops into the tank
FLOAT = (-0.75, 0.5)                                          # floating extractor


def build(W, T):
    W.yard()
    s = lambda k: T[k]["start"]
    e = lambda k: T[k]["end"]
    wd = T.word
    shots = []
    tank_m = W.plastic_mat("tank_green", (0.10, 0.20, 0.11), 0.5)
    pvc_grey = W.plastic_mat("pvc_grey", (0.55, 0.56, 0.58), 0.35)
    clear_m = W.flat("diverter_clear", (0.80, 0.86, 0.90), rough=0.08, alpha=0.35, transmission=0.6)
    dirty_m = W.flat("dirty_water", (0.30, 0.22, 0.12), rough=0.15, alpha=0.85)
    speck_m = W.flat("mud_speck", (0.28, 0.19, 0.10), rough=0.8)
    sun_m = W.flat("sun_ray", (1.0, 0.86, 0.35), rough=0.3, alpha=0.85, emit=0.8)

    # ---- open: dig, then the downpipe pours roof water into the hole ------------------------------------------
    cut = W.hole("pit", ("box", (SX, SY, SZ)), loc=(0, 0, 0), t0=0.0, t1=1.7,
                 extra=dict(pile=(-4.2, 2.2), pile_size=1.0, clods=26, start=0.5, arc=1.3))
    down = W.pipe("downpipe", [(DP[0], DP[1], 6.05), (DP[0], DP[1], 0.35), (DP[0], DP[1] - 0.25, 0.1)], 0.055, pvc_grey)
    feed0 = W.pipe("feed_first", [(DP[0], DP[1] - 0.25, 0.1), (2.2, 2.0, 0.09), (1.5, 1.2, 0.3)], 0.055, pvc_grey, t0=1.3, t1=1.9)
    W.flow("pour_first", [(1.5, 1.2, 0.3), (1.35, 1.2, 0.05), (1.2, 1.2, -1.6)], 1.9, s("leak") + 0.8, n=12, size=0.035)
    pond, _ = W.liquid("pit_water", PROF, SY, W.M("water"),
                       [(1.9, -SZ - 0.05), (3.6, -0.7), (s("leak") + 0.5, -0.7), (s("leak") + 2.8, -SZ - 0.05)])
    W.sfx("pour", 1.9, 0.4, dur=2.0)
    for i in range(40):                                      # loose clods on the pit floor until the tank goes in
        c = W.sphere(f"floor_clod_{i}", 0.05 + 0.06 * R.random(), (-1.45 + 2.9 * R.random(), 0.15 + 2.3 * R.random(), -SZ + 0.03),
                     "soil", squash=0.6, noise=0.7, seg=10)
        W.hide_from(c, wd("tank", "depósito") - 0.3)
    shots += [W.view("wide", F, 0.0, 1.9, push=0.22, slide=0.6), W.view("left", F, 1.9, e("open") + 0.05, push=0.18, slide=-0.4)]

    # ---- leak: the soil drinks the water ------------------------------------------------------------------------
    wet = W.overlay("wet_soil", (-3.2, 3.2, -SZ - 1.2, -0.05), W.M("wet"), s("leak") + 0.4, s("leak") + 2.6, how="down", cut=cut)
    W.arrows("soak", [(-1.75, -0.2, -1.2), (1.75, -0.2, -1.2), (0.0, -0.2, -SZ - 0.1)], (0, 0, -1), s("leak") + 0.5, e("leak"), length=0.6)
    W.vanish(wet, wd("tank", "depósito") + 0.6, "pop", 0.4)
    W.vanish(feed0, wd("tank", "depósito") - 0.2, "pop", 0.3)
    shots += [W.view("section", F, s("leak"), s("leak") + 2.2, push=0.12, slide=0.4),
              W.view("close", (0.0, 0.8, -1.6), s("leak") + 2.2, e("leak") + 0.05, push=0.15, slide=-0.3)]

    # ---- tank: a buried plastic tank, filled from the gutter -------------------------------------------------------
    t_tank = wd("tank", "depósito")
    tank = W.lining("tank", PROF, SY, WALL, tank_m, top=TOP, t=t_tank - 0.3, how="drop")
    inner = W.inset(PROF, WALL)
    water, _ = W.liquid("tank_water", [(u, min(z, 1.0)) for u, z in inner], SY - WALL, W.M("water"),
                        [(wd("tank", "canalón"), FLOOR - 0.05), (s("dirty") + 1.0, FULL),
                         (wd("storm", "llena") - 0.4, FULL), (wd("storm", "llena") + 1.4, STORM), (T.end, STORM)])
    backfill = W.box("backfill", (SX + 0.02, SY, 0.17), (0, SY / 2, TOP), "soil")
    turf = W.box("backfill_turf", (SX + 0.02, SY, 0.012), (0, SY / 2, -0.012), "grass")
    for o in (backfill, turf): W.appear(o, t_tank + 0.5, "drop", 0.5, dist=1.5)
    riser = W.cyl("riser", 0.32, 0.26, (0.0, 1.5, TOP), tank_m, verts=48)
    lid = W.cyl("riser_lid", 0.36, 0.05, (0.0, 1.5, TOP + 0.26), W.M("green_plastic"), verts=48)
    W.appear(riser, t_tank + 0.6, "rise", 0.4); W.appear(lid, t_tank + 0.7, "drop", 0.4, dist=1.0)
    t_c = wd("tank", "canalón")
    feed_a = W.pipe("feed_lawn", [(DP[0], DP[1] - 0.25, 0.1), (DIV[0] + 0.2, 0.9, 0.09), (DIV[0], DIV[1] + 0.12, 0.12)], 0.055, pvc_grey, t0=t_c - 0.4, t1=t_c + 0.3)
    feed_b = W.pipe("feed_tank", [(DIV[0], DIV[1] + 0.12, 0.12), (DIV[0] - 0.4, INLET[1], 0.1), (INLET[0], INLET[1], 0.1), (INLET[0], INLET[1], TOP - 0.25)],
                    0.055, pvc_grey, t0=t_c + 0.3, t1=t_c + 0.7)
    col_in = W.cyl("inlet_collar", 0.085, 0.1, (INLET[0], INLET[1], TOP - 0.06), pvc_grey)
    W.appear(col_in, t_c + 0.6, "pop", 0.3)
    W.flow("pour_tank", [(INLET[0], INLET[1], TOP - 0.25), (INLET[0], INLET[1], FLOOR + 0.1)], t_c + 0.7, wd("calm", "despacio"), n=12, size=0.03)
    W.sfx("thud", t_tank + 0.3, 0.6); W.sfx("pour", t_c + 0.7, 0.3, dur=2.5)
    shots += [W.view("high", F, s("tank"), t_c - 0.2, push=0.15, slide=0.4),
              W.view("wide", F, t_c - 0.2, e("tank") + 0.05, push=0.12, slide=-0.5)]

    # ---- dirty: the first rain carries the roof's dirt ----------------------------------------------------------------
    t_d = wd("dirty", "primeros")
    W.rain(s("dirty"), e("flush"), area=((-10, 10), (3.0, 16)), n=200)
    W.flow("dirty_run", [(DP[0], DP[1], 5.8), (DP[0], DP[1], 0.3), (DIV[0] + 0.2, 0.9, 0.12), (DIV[0], DIV[1] + 0.12, 0.12)],
           t_d, wd("flush", "limpia"), n=16, size=0.04, mat=dirty_m)
    shots += [W.view("house", (3.5, 2.0, 0.0), s("dirty"), s("dirty") + 2.4, push=0.1, slide=0.5),
              W.view("right", (2.0, 0.6, -0.6), s("dirty") + 2.4, e("dirty") + 0.05, push=0.14, slide=-0.4)]

    # ---- flush: the first-flush diverter fills with the dirty water, then lets the clean water through --------------------
    t_tubo = wd("flush", "tubo")
    chamber = W.cyl("diverter", 0.13, 1.35, (DIV[0], DIV[1], -1.3), clear_m, verts=40)
    cap = W.cyl("diverter_cap", 0.15, 0.06, (DIV[0], DIV[1], -1.34), pvc_grey, verts=40)
    tee = W.cyl("diverter_tee", 0.1, 0.16, (DIV[0], DIV[1] + 0.12, 0.04), pvc_grey, verts=32)
    for o in (chamber, cap, tee): W.appear(o, t_tubo - 0.2, "rise", 0.5, dist=1.2)
    muck = W.cyl("diverter_muck", 0.115, 1.25, (DIV[0], DIV[1], -1.28), dirty_m, verts=32)
    t_l = wd("flush", "limpia")
    W.level(muck, [(t_tubo + 0.1, 0.0), (t_l - 0.3, 1.0)])
    ball = W.sphere("diverter_ball", 0.1, (DIV[0], DIV[1], -1.15), W.M("white"), seg=24)
    W.appear(ball, t_tubo, "pop", 0.3)
    W.move(ball, t_tubo + 0.1, t_l - 0.3, loc=(DIV[0], DIV[1], 0.0))
    W.flow("clean_run", [(DIV[0], DIV[1] + 0.12, 0.14), (DIV[0] - 0.4, INLET[1], 0.12), (INLET[0], INLET[1], 0.12)],
           t_l, e("flush") + 0.3, n=8, size=0.035)
    W.sfx("click", t_l - 0.3, 0.5)
    shots += [W.view("close", (DIV[0], 0.3, -0.7), s("flush"), t_l - 0.1, push=0.18, slide=0.3),
              W.view("section", (1.4, 0.8, -0.8), t_l - 0.1, wd("flush", "desviador") - 0.2, push=0.12, slide=-0.4),
              W.view("right", (1.6, 0.6, -0.6), wd("flush", "desviador") - 0.2, e("flush") + 0.05, push=0.15, slide=0.4)]

    # ---- mud: each splash stirs the sediment ------------------------------------------------------------------------------
    sludge = W.box("sludge", (SX - 2 * WALL - 0.02, SY - WALL - 0.02, 0.1), (0, (SY - WALL) / 2, FLOOR), "mud")
    W.level(sludge, [(s("tank") + 1.0, 0.0), (s("mud"), 1.0)])
    t_b = wd("mud", "barro")
    W.swarm("stirred", (INLET[0] - 0.3, 0.5, FLOOR + 0.45), t_b - 0.2, wd("calm", "despacio"), n=34, radius=0.75, mat=speck_m, size=0.022)
    W.key_value(W.M("water"), "ALGAE", [(t_b - 0.3, 0.0), (t_b + 0.5, 0.35), (wd("calm", "despacio") - 0.2, 0.35), (wd("calm", "despacio") + 0.6, 0.02)])
    W.bubbles("splash_bubbles", (INLET[0], 0.45, FLOOR + 0.1), t_b - 0.3, wd("calm", "despacio"), n=10, rise=0.9, spread=0.4)
    shots += [W.view("close", (0.6, 0.6, -1.7), s("mud"), t_b + 0.3, push=0.18, slide=-0.3),
              W.view("section", F, t_b + 0.3, e("mud") + 0.05, push=0.12, slide=0.4)]

    # ---- calm: the inlet goes down to the floor and turns up ----------------------------------------------------------------
    t_cu = wd("calm", "curva")
    calm = W.pipe("calmed_inlet", [(INLET[0], INLET[1], TOP - 0.25), (INLET[0], INLET[1], FLOOR + 0.42), (INLET[0] - 0.05, INLET[1], FLOOR + 0.3),
                                   (INLET[0] - 0.4, INLET[1], FLOOR + 0.3), (INLET[0] - 0.45, INLET[1], FLOOR + 0.42), (INLET[0] - 0.45, INLET[1], FLOOR + 0.62)],
                  0.055, pvc_grey, t0=t_cu - 0.6, t1=t_cu + 0.4)
    W.arrows("calm_up", [(INLET[0] - 0.45, 0.2, FLOOR + 0.75)], (0, 0, 1), wd("calm", "despacio") - 0.2, e("calm"), length=0.45, mat="arrow_blue", width=0.22)
    W.sfx("whoosh", t_cu - 0.5, 0.35)
    shots += [W.view("close", (0.7, 0.6, -1.6), s("calm"), t_cu + 0.6, push=0.16, slide=0.3),
              W.view("low", (0.6, 0.6, -1.7), t_cu + 0.6, wd("calm", "tranquilizador") - 0.3, push=0.12, slide=-0.3),
              W.view("section", F, wd("calm", "tranquilizador") - 0.3, e("calm") + 0.05, push=0.15, slide=0.4)]

    # ---- pump: a floating extractor draws from near the surface -------------------------------------------------------------
    t_p = wd("pump", "bomba")
    pump = W.box("pump", (0.5, 0.42, 0.42), (-2.2, 2.3, 0.0), W.plastic_mat("pump_blue", (0.08, 0.25, 0.62), 0.35), bevel=0.04)
    W.appear(pump, t_p - 0.3, "drop", 0.5, dist=1.5)
    t_by = wd("pump", "boya")
    buoy = W.sphere("buoy", 0.13, (FLOAT[0], FLOAT[1], FULL + 0.02), W.M("orange"), squash=0.7, seg=28)
    W.appear(buoy, t_by - 0.2, "pop", 0.35)
    hose = W.pipe("suction_hose", [(FLOAT[0], FLOAT[1], FULL - 0.05), (FLOAT[0] - 0.25, FLOAT[1], FULL - 0.12), (-1.15, 0.8, FULL),
                                   (-1.15, 0.8, 0.12), (-1.9, 2.0, 0.12), (-2.0, 2.3, 0.2)], 0.035, "black_rubber", t0=t_by - 0.1, t1=t_by + 0.5)
    W.arrows("draw", [(FLOAT[0] + 0.15, 0.2, FULL - 0.5), (FLOAT[0] - 0.2, 0.2, FULL - 0.55)], (0, 0, 1), t_by + 0.4, e("pump"), length=0.35, mat="arrow_blue", width=0.2)
    W.flow("pump_draw", [(FLOAT[0], FLOAT[1], FULL - 0.05), (-1.15, 0.8, FULL), (-1.15, 0.8, 0.12), (-2.0, 2.3, 0.2)], t_by + 0.5, e("pump") + 0.2, n=10, size=0.03)
    W.sfx("hum", t_p, 0.25, dur=e("pump") - t_p)
    shots += [W.view("left", F, s("pump"), t_by - 0.1, push=0.14, slide=-0.4),
              W.view("close", (-0.8, 0.6, -0.8), t_by - 0.1, wd("pump", "aspiración") - 0.3, push=0.18, slide=0.3),
              W.view("high", (-0.9, 1.0, -0.6), wd("pump", "aspiración") - 0.3, e("pump") + 0.05, push=0.14, slide=-0.3)]

    # ---- green: light gets in, algae grow; lid back on, dark again ----------------------------------------------------------
    t_v = wd("green", "verde")
    W.move(lid, s("green") - 0.1, s("green") + 0.5, loc=(0.75, 1.5, TOP + 0.26))
    W.arrows("sun_in", [(0.0, 1.5, 1.6), (-0.15, 1.35, 1.8), (0.15, 1.65, 1.7)], (0, 0, -1), s("green") + 0.4, wd("green", "oscuras"), length=0.9, mat=sun_m, width=0.26)
    W.key_value(W.M("water"), "ALGAE", [(s("green") + 0.6, 0.02), (t_v + 0.4, 0.9), (wd("green", "oscuras") + 0.2, 0.9), (e("green") - 0.2, 0.03)])
    W.move(lid, wd("green", "oscuras") - 0.4, wd("green", "oscuras") + 0.1, loc=(0.0, 1.5, TOP + 0.26))
    W.sfx("click", wd("green", "oscuras") + 0.1, 0.5)
    shots += [W.view("high", (0.0, 1.3, -0.3), s("green"), t_v + 0.5, push=0.16, slide=0.3),
              W.view("section", F, t_v + 0.5, wd("green", "oscuras") - 0.2, push=0.12, slide=-0.4),
              W.view("wide", F, wd("green", "oscuras") - 0.2, e("green") + 0.05, push=0.1, slide=0.4)]

    # ---- storm: rain, the tank fills to the top ------------------------------------------------------------------------------
    t_st = wd("storm", "tormenta")
    W.rain(t_st - 0.2, e("over"), area=((-10, 10), (3.0, 16)), n=320)
    W.flow("storm_run", [(DP[0], DP[1], 5.8), (DP[0], DP[1], 0.3), (DIV[0] + 0.2, 0.9, 0.12), (DIV[0], DIV[1] + 0.12, 0.12),
                         (DIV[0] - 0.4, INLET[1], 0.12), (INLET[0], INLET[1], 0.12)], t_st, e("over"), n=18, size=0.035)
    t_ll = wd("storm", "llena")
    W.arrows("rising", [(-0.4, -0.2, FULL - 0.35), (0.4, -0.2, FULL - 0.35)], (0, 0, 1), t_ll - 0.2, e("storm"), length=0.4, mat="arrow_blue", width=0.22)
    W.sfx("whoosh", t_st, 0.4)
    shots += [W.view("house", (1.0, 3.0, 0.0), s("storm"), t_ll - 0.3, push=0.1, slide=-0.4),
              W.view("section", F, t_ll - 0.3, e("storm") + 0.05, push=0.14, slide=0.4)]

    # ---- over: an overflow pipe up high takes the excess to a gravel soakaway -------------------------------------------------
    t_o = s("over")
    trench_cut = W.hole("soakaway", ("box", (1.4, 1.1, 1.45)), loc=(-3.35, 0.0, -0.32), t0=t_o, t1=t_o + 0.8, extra=dict(pile=(-4.6, 2.0), clods=8, arc=0.8))
    stones = W.gravel("soakaway_gravel", ((-4.05, -2.65), (0.0, 1.1), (-1.77, -0.36)), t=wd("over", "grava") - 0.3)
    cap_soil = W.box("soakaway_cap", (1.42, 1.1, 0.32), (-3.35, 0.55, -0.33), "soil")
    cap_turf = W.box("soakaway_turf", (1.42, 1.1, 0.012), (-3.35, 0.55, -0.012), "grass")
    for o in (cap_soil, cap_turf): W.appear(o, wd("over", "grava") + 0.3, "drop", 0.4, dist=1.0)
    over_pipe = W.pipe("overflow", [(-SX / 2 + 0.05, 0.02, STORM + 0.02), (-2.2, 0.02, STORM - 0.05), (-2.75, 0.02, STORM - 0.18)], 0.055, pvc_grey,
                       t0=t_o + 0.6, t1=t_o + 1.2)
    col_o = W.cyl("overflow_collar", 0.085, 0.12, (-SX / 2 - 0.02, 0.02, STORM + 0.02), pvc_grey, axis="X", origin="center")
    W.appear(col_o, t_o + 0.6, "pop", 0.3)
    W.flow("overflow_run", [(-SX / 2 + 0.05, 0.02, STORM + 0.02), (-2.2, 0.02, STORM - 0.05), (-2.75, 0.02, STORM - 0.18)],
           wd("over", "rebosadero") - 0.8, e("over") + 0.4, n=10, size=0.035)
    W.arrows("soak_away", [(-3.6, -0.25, -0.9), (-3.0, -0.25, -0.95)], (0, 0, -1), wd("over", "grava"), e("over") + 0.3, length=0.45, mat="arrow_blue", width=0.22)
    W.sfx("splash", wd("over", "grava"), 0.35)
    shots += [W.view("left", (-2.0, 0.8, -0.8), t_o, wd("over", "grava") + 0.2, push=0.15, slide=-0.3),
              W.view("close", (-2.6, 0.6, -0.9), wd("over", "grava") + 0.2, e("over") + 0.05, push=0.18, slide=0.3)]

    # ---- liters: 1 mm on 1 m2 = 1 litre; 1 cm on 100 m2 = a 1000 L tote -----------------------------------------------------------
    t_mm = wd("liters", "milímetro")
    tile = W.box("square_metre", (1.0, 1.0, 0.012), (3.6, 2.6, 0.004), "arrow_blue")
    W.appear(tile, t_mm - 0.3, "pop", 0.4)
    W.rain(t_mm - 0.2, wd("liters", "litro") + 0.3, area=((3.1, 4.1), (2.1, 3.1)), n=30)
    bottle = W.cyl("litre_bottle", 0.06, 0.26, (4.3, 2.4, 0.0), W.M("glass"), verts=24)
    bwater = W.cyl("litre_water", 0.052, 0.24, (4.3, 2.4, 0.005), "flow", verts=24)
    W.appear(bottle, wd("liters", "litro") - 0.2, "pop", 0.3)
    W.level(bwater, [(wd("liters", "litro") - 0.1, 0.0), (wd("liters", "litro") + 0.5, 1.0)])
    t_m = wd("liters", "mil")
    tote = W.box("tote_shell", (1.0, 1.0, 1.0), (3.6, 2.6, 0.02), W.M("glass"))
    totew = W.box("tote_water", (0.96, 0.96, 0.95), (3.6, 2.6, 0.03), "flow")
    cage = []
    for k, (dx, dy) in enumerate(((-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5))):
        cage.append(W.box(f"tote_post_{k}", (0.03, 0.03, 1.02), (3.6 + dx, 2.6 + dy, 0.02), "steel"))
    for k, z in enumerate((0.04, 0.52, 1.02)):
        cage.append(W.box(f"tote_ring_f{k}", (1.03, 0.03, 0.03), (3.6, 2.1, z), "steel"))
        cage.append(W.box(f"tote_ring_b{k}", (1.03, 0.03, 0.03), (3.6, 3.1, z), "steel"))
        cage.append(W.box(f"tote_ring_l{k}", (0.03, 1.03, 0.03), (3.1, 2.6, z), "steel"))
        cage.append(W.box(f"tote_ring_r{k}", (0.03, 1.03, 0.03), (4.1, 2.6, z), "steel"))
    W.vanish(tile, t_m - 0.6, "pop", 0.3); W.vanish(bottle, t_m - 0.6, "pop", 0.3); W.vanish(bwater, t_m - 0.6, "pop", 0.3)
    for o in [tote] + cage: W.appear(o, t_m - 0.5, "drop", 0.5, dist=2.0)
    W.level(totew, [(t_m - 0.1, 0.0), (t_m + 1.2, 1.0)])
    W.sfx("thud", t_m - 0.05, 0.6); W.sfx("pour", t_m, 0.35, dur=1.4)
    for o in [tote, totew] + cage: W.vanish(o, s("end") + 0.2, "pop", 0.4)
    shots += [W.view("high", (3.6, 2.6, 0.0), s("liters"), wd("liters", "litro") + 0.6, push=0.15, slide=0.3),
              W.view("right", (3.4, 2.4, 0.3), wd("liters", "litro") + 0.6, t_m - 0.6, push=0.12, slide=-0.4),
              W.view("wide", (2.6, 1.6, 0.0), t_m - 0.6, e("liters") + 0.05, push=0.15, slide=0.4)]

    # ---- end: a hose from the pump waters the vegetable bed ------------------------------------------------------------------------
    bed = W.box("veg_bed", (2.2, 1.4, 0.32), (-4.6, 4.2, 0.0), "wood", bevel=0.02)
    bed_soil = W.box("veg_bed_soil", (2.06, 1.26, 0.03), (-4.6, 4.2, 0.3), "mud")
    for o in (bed, bed_soil): W.appear(o, s("end") - 0.2, "rise", 0.5)
    plants = []
    for k in range(6):
        p = W.instance("nettle_plant", (-5.4 + 0.33 * k, 4.0 + 0.35 * (k % 2), 0.32), 0.55 + 0.15 * R.random(), R.random() * 6.3, name=f"veg_{k}")
        W.appear(p, s("end") + 0.1 + 0.08 * k, "pop", 0.35); plants.append(p)
    t_h = wd("end", "manguera")
    ghose = W.pipe("garden_hose", [(-2.25, 2.3, 0.2), (-3.0, 2.9, 0.04), (-3.5, 3.4, 0.04), (-3.6, 3.7, 0.6)], 0.035,
                   W.flat("hose_m", (0.1, 0.45, 0.15), rough=0.4), t0=t_h - 0.4, t1=t_h + 0.2)
    W.flow("watering", [(-3.6, 3.7, 0.6), (-3.85, 3.9, 0.62), (-4.2, 4.1, 0.34)], t_h + 0.2, T.end, n=12, size=0.03)
    W.sfx("pour", t_h + 0.2, 0.3, dur=T.end - t_h - 0.2)
    t_f = wd("end", "felicidades")
    W.sfx("chime", t_f, 0.35)
    shots += [W.view("left", (-2.6, 2.0, -0.2), s("end"), t_f - 0.1, push=0.14, slide=-0.4),
              dict(t0=t_f - 0.1, t1=T.end, a=((-0.4, -15.5, 5.6), (-0.6, 4.5, 0.2)), b=((-0.5, -9.5, 2.8), (-0.4, 3.0, -0.6)), lens=34)]
    return shots

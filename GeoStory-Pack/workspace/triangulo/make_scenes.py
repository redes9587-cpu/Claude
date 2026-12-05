"""El Triangulo Dorado de Mexico - scene script (9:16, Spanish voiceover, 65 s). Beats locked to words.json (ElevenLabs timestamps).
Colour code: MEXICO gold | USA royal blue | SINALOA emerald | DURANGO amber | CHIHUAHUA rose | JALISCO champagne | poppy fields red."""
import sys, json
sys.path.insert(0, '../../engine'); sys.path.insert(0, '.')
from geostory.helpers import *

GOLD = [255, 196, 70]; USA = [70, 125, 255]; SIN = [48, 200, 130]; DUR = [255, 150, 60]; CHI = [235, 64, 112]; JAL = [240, 214, 160]
WARM = [255, 226, 160]; POP = [232, 58, 66]; IVORY = [240, 232, 214]
BAD = [-107.55, 25.36]; CUL = [-107.39, 24.80]; MAZ = [-106.42, 23.22]; GDL = [-103.35, 20.67]
TIJ = [-117.02, 32.50]; NOG = [-110.94, 31.30]; JUA = [-106.44, 31.70]
TA, TB, TC = [-108.0, 25.35], [-105.75, 25.05], [-106.95, 27.25]          # triangle vertices: Sinaloa / Durango / Chihuahua
CEN = [(TA[0] + TB[0] + TC[0]) / 3, (TA[1] + TB[1] + TC[1]) / 3]
ST = json.load(open('mx_states.json'))
MX, SI = G('mex'), G('sin')
st = Story(); shots = st.shots; S = st.S

def ZF(polys=None, regions=None, color=GOLD, t0=0, t1=1e9, fill_a=.5, **kw):
    d = {"type": "zonefill", "color": color, "t0": t0, "t1": t1, "fill_a": fill_a}
    if polys: d['polygons'] = polys
    if regions: d['regions'] = regions
    d.update(kw); return d
def state(name, color, t0, t1=1e9, **kw): return ZF(polys=ST[name], color=color, t0=t0, t1=t1, fill_a=kw.pop('fill_a', .5), **kw)
def held(z): z = dict(z); z.update(fill_s=.05, out_s=.05, sweep=False); return z
def lab(ll, text, t0, t1, dy=70, size=32): return {"type": "label", "lonlat": ll, "text": text, "t0": t0, "t1": t1, "dy": dy, "size": size}
def mark(ll, t0, t1, label=None, dy=95, color=WARM):
    d = {"type": "marker", "lonlat": ll, "t0": t0, "t1": t1, "color": color}
    if label: d['label'] = label; d['label_dy'] = dy
    return d
def rip(ll, t0, r, color=WARM, dur=1.5, rings=3): return {"type": "ripple", "lonlat": ll, "t0": t0, "dur": dur, "radius_km": r, "rings": rings, "color": color}
def chip(text, t0, t1, pos=(.5, .2), size=40): return {"type": "text", "text": text, "pos": list(pos), "size": size, "t0": t0, "t1": t1}
def tri(t0, t1, dur=.9, closed=True, color=WARM, width=5):
    pts = [TA, TB, TC, TA] if closed else [TB, TA, TC]
    return {"type": "route", "points": pts, "color": color, "dash": 0, "width": width, "t0": t0, "t1": t0 + dur, "hold": t1}
def mb(ll, icon, t0, t1, dx=.0, dy=-.14, r=.075, tail=(0, 1)): return {"type": "mbubble", "lonlat": ll, "icon": icon, "dx": dx, "dy": dy, "r": r, "tail": list(tail), "t0": t0, "t1": t1}

# ============================================================ 1  0-4.35  "En el mapa de Mexico hay un triangulo que no sale en los libros"
shots.append({"type": "map", "t0": 0, "t1": 4.35, "plate": "mex", "sat": [[0, .8], [4.35, .9]],
 "camera": [cam(0, [-102.0, 23.5], 1350, -.12, .42, .08), cam(2.2, [-104.5, 24.8], 1000, .02, .5, -.04), cam(4.35, [-106.6, 25.8], 720, .1, .55, .05)],
 "clouds": [{"t0": 0, "t1": 1.6, "seed": 12, "cover": .5}],
 "layers": [ZF(regions=['Mexico'], color=GOLD, t0=.75, fill_a=.28, land_only=False), lab([-102.0, 23.0], "MÉXICO", .85, 1.75, 60, 36),
            tri(1.8, 4.35, 1.0), mb(CEN, "book", 3.3, 4.3, dy=-.13)],
 "fx": [rip(CEN, 1.85, 260, WARM, 1.4, 2)]})
S(0.0, 'whoosh_big', .4); S(.8, 'sparkle', .3); S(1.85, 'slice', .4); S(3.35, 'pop', .3)

# ============================================================ 2  4.35-12.25  vertices Sinaloa / Durango / Chihuahua, Sierra Madre Occidental in the centre
SM = [[-108.6, 28.4], [-107.6, 27.0], [-106.8, 25.8], [-105.9, 24.4], [-105.0, 23.2]]
shots.append({"type": "map", "t0": 4.35, "t1": 12.25, "plate": "sin", "sat": .85,
 "camera": [cam(4.35, [-106.9, 26.1], 420, -.2, .45, .08), cam(7.8, [-106.9, 26.0], 380, .05, .5, -.04), cam(10.3, [-106.95, 26.0], 330, .12, .58, .06), cam(12.25, [-106.9, 25.9], 280, .25, .62, -.05)],
 "spotlight": [{"t0": 10.4, "ramp": .9, "target": {"polyline": SM, "width_km": 90}, "dim": .7, "boost": 1.18}],
 "layers": [held(tri(4.35, 12.25, .05)),
            state('Sinaloa', SIN, 5.85, fill_a=.38), lab([-107.9, 24.85], "SINALOA", 5.95, 12.2, 55, 30),
            state('Durango', DUR, 6.75, fill_a=.38), lab([-105.4, 24.65], "DURANGO", 6.85, 12.2, 55, 30),
            state('Chihuahua', CHI, 7.65, fill_a=.38), lab([-106.6, 27.75], "CHIHUAHUA", 7.75, 12.2, 55, 30),
            lab(CEN, "SIERRA MADRE", 10.45, 12.2, 60, 32)],
 "fx": [rip(TA, 5.9, 45, SIN, 1.1, 2), rip(TB, 6.8, 45, DUR, 1.1, 2), rip(TC, 7.7, 45, CHI, 1.1, 2), {"type": "beam", "lonlat": CEN, "t0": 10.45, "t1": 12.25}]})
S(4.4, 'whoosh', .35); S(5.9, 'pop', .3); S(6.8, 'pop', .3); S(7.7, 'pop', .3); S(10.45, 'riser', .3)

# ============================================================ 3  12.25-17.85  canyons, villages without roads, poppy climate
VIL = [SI.land(-107.15, 25.95, 3), SI.land(-106.75, 26.2, 3), SI.land(-106.95, 25.65, 3)]
FLD = [[-107.05, 26.05], [-106.85, 25.85], [-106.7, 26.0], [-106.95, 26.25]]
shots.append({"type": "map", "t0": 12.25, "t1": 17.85, "plate": "sin", "sat": .95,
 "camera": [cam(12.25, [-107.1, 25.7], 200, -.35, .64, .12), cam(14.8, [-106.95, 25.95], 165, -.1, .62, -.1), cam(17.85, [-106.88, 26.0], 140, .15, .6, .08)],
 "layers": [lab([-107.2, 25.6], "BARRANCAS", 12.35, 13.85, 40, 30)] + [mark(v, 13.9 + .2 * i, 17.85) for i, v in enumerate(VIL)] +
           [mb([-106.86, 26.05], "asset:poppy", 16.95, 17.85, dy=-.15, r=.085)],
 "actors": [char("fa", "farmer", 20, [K(14.4, VIL[0]), K(16.6, [VIL[0][0] + .05, VIL[0][1] + .03], ease='io')], show=[14.4, 17.9], states=[{"t": 14.4, "state": "idle"}, {"t": 16.9, "state": "smile"}])],
 "fx": [rip([-107.15, 25.7], 12.35, 25, WARM, 1.4, 3)] +
       [{"type": "zone", "lonlat": f, "radius_km": 5, "t0": 16.9 + .12 * i, "t1": 17.85, "fill_a": .35, "color": POP} for i, f in enumerate(FLD)]})
S(12.3, 'whoosh', .35); S(13.95, 'pop', .25); S(14.4, 'steps', .25); S(16.95, 'pluck', .35)

# ============================================================ 4  17.85-24.25  "Se cuenta que inmigrantes chinos trajeron la flor a Sinaloa a finales del siglo XIX"
sea0 = MX.sea(-113.5, 20.6, 60); seaM = MX.sea(-106.75, 22.95, 12); landM = MX.land(-106.2, 23.45, 6); inl = MX.land(-106.9, 24.6, 20)
boat_k = [K(18.0, sea0), K(20.3, seaM, ease='out')]
shots.append({"type": "map", "t0": 17.85, "t1": 24.25, "plate": "mex", "sat": [[17.85, .7], [24.25, .75]],
 "camera": [cam(17.85, [-110.0, 21.8], 900, -.25, .5, .1), cam(20.5, [-107.2, 23.2], 620, -.05, .55, -.06), cam(24.25, [-107.0, 24.0], 560, .12, .52, .05)],
 "layers": [chip("SE CUENTA", 18.0, 19.8, (.5, .2)), state('Sinaloa', SIN, 21.05, fill_a=.45), lab([-107.9, 25.4], "SINALOA", 21.15, 24.2, 50, 32),
            date(21.9, 24.2, "SIGLO XIX"), mb(landM, "asset:poppy", 20.6, 23.0, dx=.05, dy=-.15, r=.07)],
 "actors": [veh("bt", "boat", 85, boat_k, show=[18.0, 20.9], wake=True),
            char("mg", "migrant", 70, [K(20.4, landM), K(23.4, inl, ease='io')], show=[20.4, 24.3], states=[{"t": 20.4, "state": "idle"}, {"t": 21.0, "state": "march"}, {"t": 23.4, "state": "smile"}])],
 "fx": [rip(landM, 20.45, 60, WARM, 1.2, 2)]})
S(17.9, 'whoosh', .35); S(18.05, 'paper', .3); S(20.45, 'splash', .25); S(21.1, 'sparkle', .3); S(21.95, 'tick', .3)

# ============================================================ 5  24.25-29.05  env: farmers learn to grow it next to marijuana
shots.append({"type": "env", "t0": 24.25, "t1": 29.05, "env": "cabana", "view": "main", "camera": {"push": [1.0, 1.1]},
 "characters": [{"id": "farmer", "height_m": 1.0, "at": [-0.35, -0.5], "enter": {"from": [-2.6, -0.2], "t0": 24.3, "t1": 25.6},
                 "script": [{"t": 25.7, "state": "talk"}, {"t": 26.8, "state": "point"}, {"t": 28.1, "state": "smile"}]}],
 "layers": [{"type": "bubble", "icon": "asset:poppy", "pos": [.36, .36], "r": .085, "tail": [1, 1], "t0": 26.8, "t1": 29.0},
            {"type": "bubble", "icon": "asset:leaf", "pos": [.66, .36], "r": .085, "tail": [-1, 1], "t0": 28.1, "t1": 29.0}]})
S(24.35, 'steps', .3); S(26.85, 'pop', .3); S(28.15, 'pop', .3)

# ============================================================ 6  29.05-35.05  planes carry the gum down to Culiacan and on to the border
SIE = MX.land(-106.9, 25.95, 10); CULm = MX.land(*CUL, 6)
plane_k = [K(29.4, SIE), K(31.9, CULm, ease='io'), K(32.4, CULm)]
shots.append({"type": "map", "t0": 29.05, "t1": 35.05, "plate": "mex", "sat": .85,
 "camera": [cam(29.05, [-107.2, 25.4], 560, .2, .5, .08), cam(32.3, [-107.6, 25.6], 650, .02, .5, -.05), cam(35.05, [-110.0, 28.6], 1250, -.15, .45, .06)],
 "layers": [held(state('Sinaloa', SIN, 29.05, fill_a=.3)), mark(CUL, 32.3, 35.05, "CULIACÁN", 95),
            {"type": "route", "points": [CULm, MX.land(-112.0, 29.5, 10), MX.land(*TIJ, 5)], "color": IVORY, "dash": 22, "width": 4, "t0": 33.1, "t1": 34.4, "hold": 35.05},
            {"type": "route", "points": [CULm, MX.land(*NOG, 5)], "color": IVORY, "dash": 22, "width": 4, "t0": 33.3, "t1": 34.5, "hold": 35.05},
            {"type": "route", "points": [CULm, MX.land(-107.6, 28.6, 10), MX.land(*JUA, 5)], "color": IVORY, "dash": 22, "width": 4, "t0": 33.5, "t1": 34.6, "hold": 35.05},
            ZF(regions=['United States of America'], color=USA, t0=34.0, fill_a=.4, land_only=False), lab([-110.5, 33.4], "FRONTERA", 34.05, 35.0, 40, 32)],
 "actors": [veh("av", "plane", 70, plane_k, show=[29.4, 33.2], label="GOMA", label_show=[30.6, 32.2], label_k=1.0, label_size=28)],
 "fx": [{"type": "trail", "actor": "av", "style": "contrail", "len": 1.0, "t0": 29.4, "t1": 32.4}, rip(CUL, 32.35, 60, SIN, 1.2, 2)]})
S(29.1, 'whoosh', .35); S(29.45, 'jet', .3); S(32.35, 'pop', .35); S(33.15, 'swish', .3); S(34.05, 'ding', .3)

# ============================================================ 7  35.05-43.75  Badiraguato: Fonseca, Caro Quintero, El Chapo
BADs = SI.land(*BAD, 2)
P1, P2, P3 = [BAD[0] - .14, BAD[1] - .04], [BAD[0], BAD[1] - .02], [BAD[0] + .14, BAD[1] - .04]
shots.append({"type": "map", "t0": 35.05, "t1": 43.75, "plate": "sin", "sat": [[35.05, .85], [36.6, .7]],
 "camera": [cam(35.05, [-107.4, 25.6], 300, -.25, .5, .1), cam(37.0, [-107.55, 25.42], 170, -.05, .56, -.05), cam(40.5, [-107.53, 25.4], 140, .08, .58, .05), cam(43.75, [-107.52, 25.38], 125, .2, .6, -.04)],
 "spotlight": [{"t0": 36.6, "ramp": .8, "target": {"point": BAD, "radius_km": 45}, "dim": .64, "boost": 1.18}],
 "layers": [held(state('Sinaloa', SIN, 35.05, fill_a=.25)), mark(BAD, 36.7, 43.75, "BADIRAGUATO", 110),
            chip("Ernesto Fonseca", 38.5, 39.85, (.5, .2), 38), chip("Rafael Caro Quintero", 39.9, 41.65, (.5, .2), 38), chip("Joaquín Guzmán", 41.7, 43.7, (.5, .2), 38)],
 "actors": [char("c1", "capo1", 18, [K(38.45, SI.land(*P1, 1))], show=[38.45, 43.8], states=[{"t": 38.45, "state": "idle"}, {"t": 38.6, "state": "talk"}, {"t": 39.9, "state": "idle"}], dust=False),
            char("c2", "capo2", 18, [K(39.85, SI.land(*P2, 1))], show=[39.85, 43.8], states=[{"t": 39.85, "state": "smile"}, {"t": 41.7, "state": "idle"}], dust=False),
            char("c3", "capo3", 18, [K(41.65, SI.land(*P3, 1))], show=[41.65, 43.8], states=[{"t": 41.65, "state": "smile"}, {"t": 43.0, "state": "point"}], dust=False)],
 "fx": [{"type": "zone", "lonlat": BAD, "radius_km": 30, "t0": 35.6, "t1": 43.75, "fill_a": .14, "color": WARM}, rip(BAD, 36.75, 40, WARM, 1.3, 2)]})
S(35.1, 'whoosh_big', .4); S(35.65, 'sonar', .25); S(36.75, 'pop', .35); S(38.5, 'pluck', .3); S(39.9, 'pluck', .3); S(41.7, 'pluck', .35)

# ============================================================ 8  43.75-51.15  1970s: army + DEA, Operacion Condor, aerial spraying
FL = [[-107.05, 25.95], [-106.8, 25.75], [-106.65, 26.1], [-106.95, 26.3]]
SO = [SI.land(-107.35 + .07 * i, 25.55 + .02 * i, 2) for i in range(4)]
hk1 = [K(48.6, [-107.4, 25.7], ease='lin'), K(51.15, [-106.55, 26.15], ease='lin')]
hk2 = [K(48.8, [-107.3, 25.95], ease='lin'), K(51.15, [-106.5, 25.75], ease='lin')]
shots.append({"type": "map", "t0": 43.75, "t1": 51.15, "plate": "sin", "sat": [[43.75, .8], [49.5, .8], [51.15, .55]],
 "camera": [cam(43.75, [-107.1, 25.8], 240, .3, .55, .08), cam(47.4, [-107.0, 25.9], 200, .1, .6, -.06), cam(51.15, [-106.85, 25.98], 180, -.12, .6, .05)],
 "layers": [date(43.85, 51.1, "AÑOS 70"), chip("OPERACIÓN CÓNDOR", 47.4, 50.0, (.5, .2), 38)] +
           [held(state("Sinaloa", SIN, 43.75, fill_a=.22)), held(state("Durango", DUR, 43.75, fill_a=.22))],
 "actors": [char(f"s{i}", "soldier", 16, [K(45.4 + .1 * i, p), K(48.4 + .1 * i, [p[0] + .12, p[1] + .1], ease='io')], show=[45.4 + .1 * i, 51.2], states=[{"t": 45.4, "state": "march"}]) for i, p in enumerate(SO)] +
           [char("ag", "agent", 17, [K(46.3, SI.land(-107.42, 25.42, 2))], show=[46.3, 51.2], states=[{"t": 46.3, "state": "point"}], label="DEA", label_show=[46.35, 48.5], label_k=1.0, label_size=26),
            veh("h1", "heli", 16, hk1, show=[48.6, 51.2], wake=False, rotor=[48.6, 48.9], rotor_k=.6, alt_keys=[[48.6, .55], [51.15, .55]]),
            veh("h2", "heli", 16, hk2, show=[48.8, 51.2], wake=False, rotor=[48.8, 49.1], rotor_k=.6, alt_keys=[[48.8, .55], [51.15, .55]])],
 "fx": [{"type": "zone", "lonlat": f, "radius_km": 7, "t0": 43.8 + .1 * i, "t1": 49.7 + .15 * i, "fill_a": .4, "color": POP} for i, f in enumerate(FL)] + [{"type": "trail", "actor": "h1", "style": "smoke", "len": 1.4, "t0": 48.8, "t1": 51.15}, {"type": "trail", "actor": "h2", "style": "smoke", "len": 1.4, "t0": 49.0, "t1": 51.15}] +
       [{"type": "ash", "polygons": [[[f[0] - .06, f[1] - .05], [f[0] + .06, f[1] - .05], [f[0] + .06, f[1] + .05], [f[0] - .06, f[1] + .05]]], "t0": 49.6 + .15 * i, "dur": 1.2, "count": 60, "seed": i + 2, "drift_km": 10, "color": [255, 120, 110]} for i, f in enumerate(FL)]})
S(43.8, 'drum_roll', .3); S(45.45, 'steps', .3); S(46.35, 'pop', .3); S(47.45, 'thud', .35); S(48.65, 'wind_gust', .3); S(49.65, 'slice', .3)

# ============================================================ 9  51.15-58.2  the capos come down to Guadalajara and found the first big cartel
BADm = MX.land(*BAD, 6); GDLm = MX.land(*GDL, 6)
shots.append({"type": "map", "t0": 51.15, "t1": 58.2, "plate": "mex", "sat": .85,
 "camera": [cam(51.15, [-107.0, 24.6], 700, -.2, .5, .08), cam(54.2, [-105.0, 22.6], 820, .02, .5, -.05), cam(58.2, [-103.8, 21.2], 600, .18, .55, .05)],
 "layers": [held(state('Sinaloa', SIN, 51.15, fill_a=.3)), state('Jalisco', JAL, 54.15, fill_a=.5), mark(GDL, 54.2, 58.2, "GUADALAJARA", 95),
            {"type": "route", "points": [BADm, GDLm], "via": [-105.6, 23.6], "color": IVORY, "dash": 22, "width": 4, "t0": 53.4, "t1": 55.0, "hold": 58.2},
            mb(GDLm, "crown", 56.6, 58.15, dx=.08, dy=-.17)],
 "actors": [char(f"k{i}", c, 85, [K(52.0 + .1 * i, [BADm[0] + (i - 1) * .25, BADm[1]]), K(55.3 + .1 * i, [GDLm[0] + (i - 1) * .3, GDLm[1] + .15], via=[-105.6 + (i - 1) * .2, 23.6], ease='io')],
                 show=[51.2, 58.25], states=[{"t": 51.2, "state": "idle"}, {"t": 52.0, "state": "march"}, {"t": 55.6, "state": "smile"}]) for i, c in enumerate(["capo1", "capo2", "capo3"])],
 "fx": [rip(GDL, 54.25, 90, JAL, 1.4, 2)]})
S(51.2, 'whoosh', .35); S(52.05, 'steps', .3); S(54.25, 'chime', .35); S(56.65, 'pop', .35)

# ============================================================ 10  58.2-63.1  env side: today, labs where flowers used to be
shots.append({"type": "env", "t0": 58.2, "t1": 63.1, "env": "cabana", "view": "side", "camera": {"push": [1.08, 1.0]},
 "characters": [{"id": "cook", "height_m": 1.0, "at": [0.3, -0.5], "script": [{"t": 58.25, "state": "idle"}, {"t": 60.3, "state": "worried"}, {"t": 62.2, "state": "think"}]}],
 "layers": [date(58.3, 63.0, "HOY"), {"type": "bubble", "icon": "flask", "pos": [.4, .36], "r": .085, "tail": [1, 1], "t0": 60.3, "t1": 63.0},
            {"type": "bubble", "icon": "asset:poppy", "pos": [.7, .3], "r": .06, "tail": [-1, 1], "t0": 61.8, "t1": 63.0}]})
S(58.3, 'tick', .3); S(60.35, 'pop', .3); S(61.85, 'pluck', .25)

# ============================================================ 11  63.1-66.3  "El triangulo nunca se cerro"
shots.append({"type": "map", "t0": 63.1, "t1": 66.5, "plate": "sin", "sat": [[63.1, .7], [66.5, .55]],
 "camera": [cam(63.1, [-106.95, 26.15], 330, .12, .45, -.05), cam(64.8, [-106.95, 26.2], 380, .04, .42, .03), cam(66.5, [-106.95, 26.25], 440, -.04, .38, -.02)],
 "spotlight": [{"t0": 63.1, "ramp": .6, "target": {"point": CEN, "radius_km": 170}, "dim": .66, "boost": 1.12}],
 "layers": [held(state('Sinaloa', SIN, 63.1, fill_a=.3)), held(state('Durango', DUR, 63.1, fill_a=.3)), held(state('Chihuahua', CHI, 63.1, fill_a=.3)),
            tri(63.35, 66.5, 1.0, closed=False, width=6)],
 "fx": [rip([(TC[0] + TB[0]) / 2, (TC[1] + TB[1]) / 2], 64.65, 90, WARM, 1.4, 3)]})
S(63.15, 'whoosh', .3); S(63.4, 'slice', .35); S(64.7, 'cello', .4)

st.transitions = [{"t": 4.35, "type": "zoom"}, {"t": 12.25, "type": "whip", "dir": 1}, {"t": 17.85, "type": "zoom"}, {"t": 24.25, "type": "dip"}, {"t": 29.05, "type": "whip", "dir": -1},
                  {"t": 35.05, "type": "zoom"}, {"t": 43.75, "type": "flash"}, {"t": 51.15, "type": "whip", "dir": 1}, {"t": 58.2, "type": "dip"}, {"t": 63.1, "type": "zoom"}]
st.grade = [{"t0": 17.85, "t1": 24.2, "type": "sepia", "amt": .35}, {"t0": 43.75, "t1": 51.1, "type": "warm", "amt": .25}, {"t0": 58.2, "t1": 63.05, "type": "cold", "amt": .3}]
st.save('scenes.json', fmt='9x16', exposure=1.15, tail=1.2, voice='voiceover.wav', bloom={"thr": 170, "amt": .28, "sigma": 14}, ssaa=2.0)
print('ok', len(shots))

"""Guadalajara Cartel - scene script (16:9, Spanish voiceover). Beats are locked to words.json (ElevenLabs character timestamps).
Colour code (area highlights, same colour all video): MEXICO gold | USA royal blue | COLOMBIA teal | HONDURAS violet | COSTA RICA ice cyan
SINALOA emerald | DURANGO amber | CHIHUAHUA / JUAREZ rose | BAJA CALIFORNIA / TIJUANA crimson | MICHOACAN muted lavender | JALISCO champagne."""
import sys, json
sys.path.insert(0, '../../engine'); sys.path.insert(0, '.')
from geostory.helpers import *

GOLD = [255, 196, 70]; USA = [70, 125, 255]; COL = [30, 190, 200]; HON = [172, 112, 255]; CRC = [70, 225, 245]
SIN = [48, 200, 130]; DUR = [255, 150, 60]; CHI = [235, 64, 112]; BCN = [230, 60, 70]; MIC = [170, 160, 205]; JAL = [240, 214, 160]
WARM = [255, 226, 160]
GDL = [-103.35, 20.67]; CUL = [-107.39, 24.80]; BUF = [-105.40, 26.93]; ZAM = [-102.28, 19.98]; TIJ = [-117.02, 32.50]; JUA = [-106.44, 31.70]
CRI = [-84.21, 10.02]; TEG = [-87.19, 14.07]; MED = [-75.56, 6.25]; MIA = [-80.19, 25.76]; BKN = [-73.95, 40.68]; PG = [-103.16, 20.57]; NOG = [-110.94, 31.30]
ST = json.load(open('mx_states.json'))
AM, MX, SI, GD, BD = G('amer'), G('mex'), G('sin'), G('gdl'), G('bdr')
st = Story(); shots = st.shots; S = st.S

def ZF(polys=None, regions=None, color=GOLD, t0=0, t1=1e9, fill_a=.5, **kw):
    d = {"type": "zonefill", "color": color, "t0": t0, "t1": t1, "fill_a": fill_a}
    if polys: d['polygons'] = polys
    if regions: d['regions'] = regions
    d.update(kw); return d
def state(name, color, t0, t1=1e9, **kw): return ZF(polys=ST[name], color=color, t0=t0, t1=t1, fill_a=kw.pop('fill_a', .55), **kw)
def held(z): z = dict(z); z.update(fill_s=.05, out_s=.05, sweep=False); return z   # an area that is already highlighted (instant)
def lab(ll, text, t0, t1, dy=70, size=32): return {"type": "label", "lonlat": ll, "text": text, "t0": t0, "t1": t1, "dy": dy, "size": size}
def mark(ll, t0, t1, label=None, dy=95, color=WARM):
    d = {"type": "marker", "lonlat": ll, "t0": t0, "t1": t1, "color": color}
    if label: d['label'] = label; d['label_dy'] = dy
    return d
def rip(ll, t0, r, color=WARM, dur=1.5, rings=3): return {"type": "ripple", "lonlat": ll, "t0": t0, "dur": dur, "radius_km": r, "rings": rings, "color": color}
def stat(t0, t1, to, label, suffix='', prefix='', pos=(.5, .3), dur=1.6, size=80): return {"type": "stat", "from": 0, "to": to, "suffix": suffix, "prefix": prefix, "label": label, "dur": dur, "pos": list(pos), "t0": t0, "t1": t1, "size": size, "weight": "ui_bold"}
def name_chip(text, t0, t1, pos=(.5, .14)): return {"type": "text", "text": text, "pos": list(pos), "size": 38, "t0": t0, "t1": t1}
def box(c, d): return [[c[0] - d, c[1] - d * .8], [c[0] + d, c[1] - d * .8], [c[0] + d, c[1] + d * .8], [c[0] - d, c[1] + d * .8]]

# ============================================================ 1  0-7.75  "El 15 de noviembre de 2026 ... murio en Guadalajara, Mexico"
shots.append({"type": "map", "t0": 0, "t1": 7.75, "plate": "mex", "sat": [[0, .75], [6.6, .8], [7.75, 1.0]],
 "camera": [cam(0, [-100.5, 23.5], 1700, -.38, .56, .1), cam(3.4, [-102.4, 22.0], 1250, -.12, .5, -.06), cam(7.75, [-103.2, 21.2], 760, .14, .46, .05)],
 "clouds": [{"t0": 0, "t1": 3.4, "seed": 31, "cover": .55}],
 "spotlight": [{"t0": 5.6, "ramp": 1, "target": {"point": GDL, "radius_km": 260}, "dim": .7, "boost": 1.15}],
 "layers": [date(.3, 4.6, "15 NOV 2026"),
            stat(3.3, 5.5, 80, "AÑOS", pos=(.5, .3), dur=1.1),
            mark(GDL, 5.75, 7.75, "GUADALAJARA"),
            ZF(regions=['Mexico'], color=GOLD, t0=6.75, fill_a=.32, land_only=False)],
 "fx": [rip(GDL, 5.8, 120, WARM, 1.6)]})
S(0.0, 'whoosh_big', .45); S(3.35, 'tick', .3); S(4.3, 'church_bell', .25); S(5.78, 'pop', .35); S(6.8, 'sparkle', .35)

# ============================================================ 2  7.75-13.4  env: "Se llamaba Miguel Angel Felix Gallardo ... dirigio la red"
shots.append({"type": "env", "t0": 7.75, "t1": 13.4, "env": "office", "view": "main", "camera": {"push": [1.0, 1.1]},
 "characters": [{"id": "boss", "height_m": 1.3, "at": [-0.5, -0.5], "enter": {"from": [-3.3, 0.2], "t0": 7.85, "t1": 9.2},
                 "script": [{"t": 9.3, "state": "idle"}, {"t": 9.6, "state": "talk"}, {"t": 12.3, "state": "point"}]}],
 "layers": [name_chip("Félix Gallardo", 9.5, 12.0), {"type": "bubble", "icon": "crown", "pos": [.43, .3], "r": .09, "tail": [-1, 1], "t0": 12.3, "t1": 13.35}]})
S(7.9, 'steps', .3); S(9.5, 'pluck', .35); S(12.3, 'pop', .35)

# ============================================================ 3  13.4-18.1  "...se partio en algunos de los carteles mas poderosos del planeta"
shots.append({"type": "map", "t0": 13.4, "t1": 18.1, "plate": "mex", "sat": .7,
 "camera": [cam(13.4, [-105.5, 26.0], 1450, .3, .5, .1), cam(15.6, [-108.0, 27.5], 1650, .08, .5, -.05), cam(18.1, [-107.5, 27.0], 1350, -.12, .52, .06)],
 "layers": [ZF(regions=['Mexico'], color=GOLD, t0=13.4, fill_a=.22, land_only=False, fill_s=.05, sweep=False),
            state('Baja California', BCN, 14.2, fill_s=.7), state('Chihuahua', CHI, 14.4, fill_s=.7), state('Sinaloa', SIN, 14.6, fill_s=.7)],
 "fx": [rip([-115.8, 31.0], 14.2, 160, BCN, 1.3, 2), rip([-106.2, 29.0], 14.4, 160, CHI, 1.3, 2), rip([-107.6, 25.2], 14.6, 160, SIN, 1.3, 2),
        {"type": "ash", "polygons": [box([-104.0, 23.0], 1.3)], "t0": 14.15, "dur": 1.2, "count": 120, "seed": 4, "drift_km": 120, "color": [255, 208, 120]}]})
S(13.4, 'whoosh', .35); S(14.2, 'slice', .5); S(14.4, 'slice', .45); S(14.6, 'slice', .45); S(16.2, 'cello', .35)

# ============================================================ 4  18.1-22.8  "Su historia empieza en Sinaloa, cerca de Culiacan"
CULs = SI.land(*CUL, 3)
shots.append({"type": "map", "t0": 18.1, "t1": 22.8, "plate": "sin", "sat": .95,
 "camera": [cam(18.1, [-106.8, 26.0], 380, -.35, .55, .1), cam(20.4, [-107.2, 25.3], 300, -.1, .5, -.05), cam(22.8, [-107.35, 24.95], 230, .15, .46, .05)],
 "spotlight": [{"t0": 19.5, "ramp": .8, "target": {"point": CUL, "radius_km": 160}, "dim": .66, "boost": 1.15}],
 "layers": [state('Sinaloa', SIN, 19.5, fill_a=.34), lab([-107.9, 25.9], "SINALOA", 19.7, 22.7, 60, 34), mark(CUL, 21.7, 22.8, "CULIACÁN", 100)],
 "actors": [char("b1", "boss", 24, [K(21.75, CULs)], show=[21.75, 22.85], states=[{"t": 21.75, "state": "smile"}], dust=False)],
 "fx": [rip(CUL, 21.75, 40, SIN, 1.2)]})
S(18.1, 'whoosh_big', .4); S(19.55, 'riser', .3); S(21.75, 'pop', .35)

# ============================================================ 5  22.8-30.7  Golden Triangle: Sinaloa, Durango, Chihuahua -> poppies and marijuana
F = SI.rand_land([-107.3, 25.4, -106.2, 26.6], 4, 7, depth=20, mind=28)
shots.append({"type": "map", "t0": 22.8, "t1": 30.7, "plate": "sin", "sat": .9,
 "camera": [cam(22.8, [-107.0, 25.4], 330, .35, .55, .1), cam(26.0, [-106.6, 26.0], 390, .1, .55, -.06), cam(28.2, [-106.8, 25.9], 290, -.12, .58, .05), cam(30.7, [-106.8, 25.95], 260, -.25, .55, -.04)],
 "layers": [held(state('Sinaloa', SIN, 22.8, fill_a=.42)), state('Durango', DUR, 25.4, fill_a=.3), state('Chihuahua', CHI, 26.2, fill_a=.3),
            lab([-107.6, 25.75], "SINALOA", 24.6, 27.4, 50, 30), lab([-105.6, 25.75], "DURANGO", 25.45, 27.4, 50, 30), lab([-106.3, 27.3], "CHIHUAHUA", 26.25, 27.4, 50, 30),
            lab(F[0], "AMAPOLA", 28.7, 30.65, 75, 30), lab(F[2], "MARIHUANA", 29.6, 30.65, 75, 30)],
 "actors": [char(f"f{i}", "farmer", 26, [K(27.35 + .12 * i, p), K(28.6 + .12 * i, [p[0] + .05, p[1] - .03], ease='io')], show=[27.35 + .12 * i, 30.75], states=[{"t": 27.4, "state": "idle"}, {"t": 28.7, "state": "smile"}], flip=i % 2 == 1) for i, p in enumerate(F)],
 "fx": [rip([-106.8, 25.95], 24.15, 150, WARM, 1.6, 3)] + [{"type": "zone", "lonlat": p, "radius_km": 12, "t0": 28.0 + .2 * i, "t1": 30.7, "fill_a": .22, "color": [120, 210, 120]} for i, p in enumerate(F)]})
S(22.8, 'whoosh', .35); S(24.6, 'pop', .3); S(25.45, 'pop', .3); S(26.25, 'pop', .3); S(27.4, 'steps', .25); S(28.75, 'pluck', .3); S(29.6, 'pluck', .3)

# ============================================================ 6  30.7-33.4  env side: "Felix Gallardo habia sido policia"
shots.append({"type": "env", "t0": 30.7, "t1": 33.4, "env": "office", "view": "side", "camera": {"push": [1.08, 1.0]},
 "characters": [{"id": "boss", "height_m": 1.3, "at": [0.2, -0.4], "script": [{"t": 30.75, "state": "idle"}, {"t": 31.6, "state": "talk"}, {"t": 32.4, "state": "salute"}]}],
 "layers": []})
S(32.45, 'pop', .35)

# ============================================================ 7  33.4-40.6  1977: army sweeps the mountains with US support
SOLD = [SI.land(-107.55 + .06 * i, 24.95 + .04 * i, 6) for i in range(6)]
heli_keys1 = [K(35.6, SI.land(-107.6, 24.9, 2), ease='lin'), K(37.4, [-106.95, 25.65], ease='io'), K(40.6, [-106.6, 25.95], ease='out')]
heli_keys2 = [K(35.9, SI.land(-107.3, 24.7, 2), ease='lin'), K(37.7, [-106.6, 25.4], ease='io'), K(40.6, [-106.3, 25.6], ease='out')]
FIELDS = [[-106.95, 25.85], [-106.55, 25.55], [-106.7, 26.15]]
shots.append({"type": "map", "t0": 33.4, "t1": 40.6, "plate": "sin", "sat": [[33.4, .85], [38.8, .85], [40.6, .65]],
 "camera": [cam(33.4, [-107.3, 25.2], 300, -.35, .5, .1), cam(36.6, follow="h1", off=[0, 0], km=250, rot=-.05, pitch=.55, yaw=-.05), cam(40.6, [-106.75, 25.85], 230, .25, .52, .06)],
 "layers": [date(33.5, 40.5, "1977"), held(state('Sinaloa', SIN, 33.4, fill_a=.3)), held(state('Durango', DUR, 33.4, fill_a=.3))],
 "actors": [veh("h1", "heli", 26, heli_keys1, show=[35.6, 40.65], wake=False, rotor=[35.6, 36.0], rotor_k=.6, alt_keys=[[35.6, .3], [36.4, .6], [40.6, .6]]),
            veh("h2", "heli", 26, heli_keys2, show=[35.9, 40.65], wake=False, rotor=[35.9, 36.3], rotor_k=.6, alt_keys=[[35.9, .3], [36.7, .6], [40.6, .6]])] +
           [char(f"s{i}", "soldier", 20, [K(35.7 + .1 * i, p), K(38.6 + .1 * i, [p[0] + .35, p[1] + .35], ease='io')], show=[35.7 + .1 * i, 40.65], states=[{"t": 35.7, "state": "march"}]) for i, p in enumerate(SOLD)],
 "fx": [{"type": "explosion", "lonlat": f, "t0": 38.85 + .25 * i, "dur": 1.2, "size_km": 14, "seed": i + 3, "style": "dust"} for i, f in enumerate(FIELDS)] +
       [{"type": "smoke", "lonlat": f, "t0": 39.0 + .25 * i, "t1": 40.6, "size_km": 16} for i, f in enumerate(FIELDS)] +
       [{"type": "downwash", "actor": "h1", "radius_km": 18, "t0": 36.0, "t1": 40.6}]})
S(33.45, 'drum_roll', .3); S(35.65, 'wind_gust', .3); S(35.8, 'steps', .3); S(38.9, 'explode_small', .35); S(39.15, 'explode_small', .3); S(39.4, 'explode_small', .3)

# ============================================================ 8  40.6-47.2  "...con apoyo de Estados Unidos. Muchos traficantes ... se mudaron al sur, a Guadalajara"
WALK = [MX.land(-107.4 + dx, 24.85 + dy, 8) for dx, dy in ((0, 0), (.45, .25), (-.3, .35), (.25, -.3))]
GDLm = MX.land(*GDL, 8)
shots.append({"type": "map", "t0": 40.6, "t1": 47.2, "plate": "mex", "sat": .85,
 "camera": [cam(40.6, [-103.0, 30.5], 1650, -.25, .48, .08), cam(43.0, [-106.0, 24.5], 1050, .05, .52, -.05), cam(45.2, [-105.2, 22.9], 820, .2, .5, .06), cam(47.2, [-104.0, 21.6], 720, .3, .47, -.04)],
 "layers": [ZF(regions=['United States of America'], color=USA, t0=40.8, t1=43.6, fill_a=.4, land_only=False, out_s=.8), lab([-101.0, 33.4], "EE. UU.", 40.9, 43.4, 60, 34),
            held(state('Sinaloa', SIN, 40.6, fill_a=.35)), state('Jalisco', JAL, 45.9, fill_a=.5), mark(GDL, 45.9, 47.2, "GUADALAJARA", 100)],
 "actors": [char(f"t{i}", ["grower", "boss", "farmer", "supplier"][i] if i != 3 else "farmer", 85, [K(44.6 + .08 * i, p), K(46.6 + .08 * i, [GDLm[0] + (-.35, .35, -.2, .25)[i], GDLm[1] + (.25, .2, -.15, -.2)[i]], via=[-104.9, 23.3], ease='io')],
                 show=[42.2 + .1 * i, 47.25], states=[{"t": 42.2, "state": "angry" if i == 0 else "idle"}, {"t": 44.6, "state": "march"}, {"t": 46.7, "state": "smile"}], flip=False) for i, p in enumerate(WALK)],
 "fx": [rip([-98, 33], 40.85, 500, USA, 1.4, 2), rip(GDL, 45.95, 90, JAL, 1.4)]})
S(40.85, 'riser', .3); S(42.2, 'pop', .3); S(44.6, 'steps', .35); S(45.95, 'chime', .35)

# ============================================================ 9  47.2-54.1  Honduran link -> Colombian cocaine
MEDa = AM.land(*MED, 10); TEGa = AM.land(*TEG, 10); GDLa = AM.land(*GDL, 10)
plane1 = [K(50.6, MEDa), K(52.3, TEGa, ease='io'), K(54.1, [-99.5, 18.0], ease='in')]
shots.append({"type": "map", "t0": 47.2, "t1": 54.1, "plate": "amer", "sat": .85,
 "camera": [cam(47.2, [-96.0, 19.0], 2400, .3, .5, .1), cam(49.6, [-88.5, 14.5], 2000, .08, .52, -.06), cam(52.0, [-78.5, 10.0], 2400, -.1, .5, .05), cam(54.1, [-90.0, 14.5], 2600, -.25, .48, -.04)],
 "layers": [ZF(regions=['Honduras'], color=HON, t0=48.6, fill_a=.6, land_only=False), lab(TEG, "HONDURAS", 48.65, 54.0, 70, 32),
            ZF(regions=['Colombia'], color=COL, t0=52.2, fill_a=.55, land_only=False), lab([-74.5, 8.2], "COLOMBIA", 52.3, 54.0, 60, 32),
            {"type": "route", "points": [MEDa, TEGa, GDLa], "color": [240, 232, 214], "dash": 22, "width": 4, "t0": 50.6, "t1": 52.2}],
 "actors": [char("sup", "supplier", 230, [K(51.5, MEDa)], show=[51.5, 54.15], states=[{"t": 51.5, "state": "smile"}, {"t": 52.9, "state": "talk"}], dust=False),
            char("b2", "boss", 230, [K(49.5, GDLa)], show=[49.5, 54.15], states=[{"t": 49.5, "state": "talk"}, {"t": 50.7, "state": "point"}], dust=False),
            veh("p1", "plane", 240, plane1, show=[50.6, 54.15], label="COCAÍNA", label_show=[53.0, 54.05], label_k=1.0, label_size=28)],
 "fx": [rip(TEG, 48.65, 220, HON, 1.3, 2), rip(MED, 52.25, 260, COL, 1.3, 2), {"type": "trail", "actor": "p1", "style": "contrail", "len": 1.2, "t0": 50.6, "t1": 54.1}]})
S(47.2, 'whoosh_big', .4); S(48.65, 'pop', .3); S(49.5, 'pop', .3); S(50.65, 'jet', .3); S(52.25, 'pop', .3); S(53.0, 'ding', .3)

# ============================================================ 10  54.1-61.65  Caribbean route squeezed -> Mexico becomes the new road north
MIAa = AM.sea(*MIA, 25); CAR = [-75.5, 18.6]
boat_k = [K(54.2, AM.sea(-75.0, 11.6, 30)), K(55.3, AM.sea(-77.5, 18.0, 40), ease='lin'), K(55.9, AM.sea(-78.6, 21.0, 40), ease='out'), K(57.0, AM.sea(-77.0, 17.0, 40), ease='io')]
plane2 = [K(59.1, MEDa), K(60.3, AM.land(-100.8, 19.3, 10), via=[-90, 9], ease='io'), K(61.65, AM.land(-106.4, 31.0, 10), ease='in')]
shots.append({"type": "map", "t0": 54.1, "t1": 61.65, "plate": "amer", "sat": .85,
 "camera": [cam(54.1, [-80.0, 17.0], 2700, -.3, .5, .1), cam(56.6, [-80.5, 20.5], 2300, -.05, .52, -.05), cam(58.6, [-92.0, 20.0], 2900, .15, .5, .05), cam(61.65, [-97.0, 21.0], 3100, .3, .48, -.04)],
 "layers": [{"type": "route", "points": [MEDa, AM.sea(-76.5, 15.0, 30), MIAa], "color": [200, 200, 210], "dash": 22, "width": 4, "t0": 54.2, "t1": 55.8},
            ZF(regions=['United States of America'], color=USA, t0=55.3, t1=58.4, fill_a=.42, land_only=False, out_s=.6), lab([-81.3, 27.8], "FLORIDA", 57.7, 58.4, 60, 30),
            ZF(regions=['Mexico'], color=GOLD, t0=58.55, fill_a=.5, land_only=False), lab([-102.0, 23.5], "MÉXICO", 58.6, 61.6, 60, 34),
            {"type": "route", "points": [MEDa, AM.sea(-90, 9, 60), AM.land(-100.8, 19.3, 10), AM.land(-106.4, 31.0, 10)], "color": GOLD, "dash": 22, "width": 4, "t0": 59.1, "t1": 60.7}],
 "actors": [veh("bt", "cargo", 170, boat_k, show=[54.2, 57.8]), veh("p2", "plane", 240, plane2, show=[59.1, 61.7])],
 "fx": [rip(MIA, 55.35, 260, USA, 1.4, 3), {"type": "zone", "lonlat": AM.sea(-79.0, 23.0, 20), "radius_km": 260, "t0": 55.35, "t1": 58.3, "fill_a": .18, "color": USA},
        {"type": "trail", "actor": "p2", "style": "contrail", "len": .5, "t0": 59.1, "t1": 61.65}, rip([-102, 23], 58.6, 400, GOLD, 1.5, 3)]})
S(54.15, 'whoosh', .35); S(54.3, 'horn', .25); S(55.35, 'sonar', .4); S(57.0, 'splash', .25); S(58.6, 'riser', .35); S(59.15, 'jet', .3)

# ============================================================ 11  61.65-64.95  env: "...y algunos policias cobraban de la red"
shots.append({"type": "env", "t0": 61.65, "t1": 64.95, "env": "office", "view": "main", "camera": {"push": [1.1, 1.02]},
 "characters": [{"id": "boss", "height_m": 1.3, "at": [0.8, -0.3], "script": [{"t": 61.7, "state": "smile"}, {"t": 63.0, "state": "talk"}]},
                {"id": "cop", "height_m": 1.3, "at": [-0.7, -0.2], "enter": {"from": [-3.3, 0.4], "t0": 61.7, "t1": 62.7}, "script": [{"t": 62.8, "state": "smile"}, {"t": 63.6, "state": "cheer"}]}],
 "layers": [{"type": "bubble", "icon": "coin", "pos": [.37, .3], "r": .09, "tail": [1, 1], "t0": 62.9, "t1": 64.9}]})
S(61.8, 'steps', .3); S(62.9, 'pop', .35); S(63.0, 'chime', .3)

# ============================================================ 12  64.95-71.25  Caro Quintero grows marijuana on a huge scale (Chihuahua desert)
BUFs = SI.land(*BUF, 3)
shots.append({"type": "map", "t0": 64.95, "t1": 71.25, "plate": "sin", "sat": .95,
 "camera": [cam(64.95, [-105.9, 26.3], 360, -.3, .55, .1), cam(67.6, [-105.45, 26.85], 250, .0, .52, -.06), cam(71.25, [-105.35, 26.95], 300, .25, .5, .05)],
 "layers": [ZF(polys=[box(BUF, .14)], color=[110, 200, 110], t0=67.8, t1=70.0, fill_a=.45, out_s=.2), ZF(polys=[box([BUF[0] + .05, BUF[1] - .02], .42)], color=[110, 200, 110], t0=70.0, fill_a=.45)],
 "actors": [char("gr", "grower", 28, [K(65.9, [BUFs[0] - .25, BUFs[1] - .2]), K(67.2, BUFs, ease='io')], show=[65.9, 71.3], states=[{"t": 65.9, "state": "march"}, {"t": 67.25, "state": "smile"}, {"t": 70.0, "state": "cheer"}],
                 label="Rafael Caro Quintero", label_show=[66.0, 69.6], label_k=1.05, label_size=28)],
 "fx": [rip(BUF, 67.85, 30, [120, 220, 120], 1.3, 2), rip(BUF, 70.05, 70, [120, 220, 120], 1.5, 3)]})
S(64.95, 'whoosh', .35); S(65.95, 'steps', .3); S(67.85, 'pluck', .35); S(70.05, 'sparkle', .35)

# ============================================================ 13  71.25-81.95  1984: soldiers raid El Bufalo, Chihuahua -> thousands of tons
SOL2 = [SI.land(BUF[0] - .55 + .05 * i, BUF[1] - .35 + .03 * i, 3) for i in range(5)]
hk = [K(74.8, SI.land(-105.9, 26.5, 2)), K(76.4, [BUF[0] - .08, BUF[1] + .06], ease='io'), K(81.95, [BUF[0] - .1, BUF[1] + .08], ease='out')]
SM = [[BUF[0] + .1, BUF[1] - .05], [BUF[0] - .12, BUF[1] + .1], [BUF[0] + .22, BUF[1] + .12]]
shots.append({"type": "map", "t0": 71.25, "t1": 81.95, "plate": "sin", "sat": .9,
 "camera": [cam(71.25, [-105.6, 26.6], 340, .35, .52, .1), cam(75.4, [-105.5, 26.85], 230, .1, .55, -.05), cam(78.4, [-105.6, 27.3], 420, -.1, .4, .04), cam(81.95, [-105.38, 26.95], 250, -.3, .5, -.05)],
 "layers": [date(71.35, 81.9, "NOV 1984"), held(ZF(polys=[box([BUF[0] + .05, BUF[1] - .02], .42)], color=[110, 200, 110], t0=71.25, fill_a=.4)),
            lab(BUF, "EL BÚFALO", 77.5, 80.2, 95, 32), state('Chihuahua', CHI, 78.5, fill_a=.35), lab([BUF[0], BUF[1] - .3], "MILES DE TONELADAS", 80.3, 81.9, 70, 30)],
 "actors": [veh("h3", "heli", 24, hk, show=[74.8, 82.0], wake=False, rotor=[74.8, 75.2], rotor_k=.6, alt_keys=[[74.8, .5], [76.4, .5], [77.2, .15]])] +
           [char(f"r{i}", "soldier", 20, [K(74.85 + .1 * i, p), K(76.6 + .1 * i, [BUF[0] - .2 + .1 * i, BUF[1] - .12], ease='io')], show=[74.85 + .1 * i, 82.0], states=[{"t": 74.85, "state": "march"}, {"t": 79.6, "state": "point"}]) for i, p in enumerate(SOL2)] +
           [char("gr2", "grower", 22, [K(71.3, [BUF[0] + .25, BUF[1] + .05])], show=[71.3, 82.0], states=[{"t": 71.3, "state": "smile"}, {"t": 75.7, "state": "worried"}, {"t": 79.6, "state": "shock"}], shakes=[{"t": 79.7, "dur": .8}], flip=True)],
 "fx": [{"type": "downwash", "actor": "h3", "radius_km": 16, "t0": 75.6, "t1": 78.0}] + [{"type": "smoke", "lonlat": p, "t0": 79.6 + .25 * i, "t1": 81.95, "size_km": 18} for i, p in enumerate(SM)] +
       [rip(BUF, 78.55, 140, CHI, 1.4, 2)]})
S(71.3, 'whoosh_big', .4); S(74.85, 'wind_gust', .3); S(75.0, 'steps', .3); S(77.5, 'pop', .3); S(78.55, 'riser', .3); S(79.65, 'thud', .4); S(80.35, 'ding', .3)

# ============================================================ 14  81.95-88.45  env: the tip came from DEA agent Enrique "Kiki" Camarena
shots.append({"type": "env", "t0": 81.95, "t1": 88.45, "env": "office", "view": "side", "camera": {"push": [1.0, 1.1]},
 "characters": [{"id": "agent", "height_m": 1.3, "at": [0.1, -0.4], "enter": {"from": [-3.3, 0.4], "t0": 82.0, "t1": 83.2}, "script": [{"t": 83.3, "state": "idle"}, {"t": 83.6, "state": "talk"}, {"t": 86.2, "state": "smile"}]}],
 "layers": [{"type": "bubble", "icon": "binoc", "pos": [.42, .28], "r": .09, "tail": [-1, 1], "t0": 82.4, "t1": 84.8}, name_chip("Kiki Camarena", 85.3, 88.3)]})
S(82.05, 'steps', .3); S(82.45, 'pop', .35); S(85.35, 'pluck', .35)

# ============================================================ 15  88.45-98.4  7 Feb 1985: Camarena taken from a Guadalajara street, near the US consulate
AG = GD.land(GDL[0] - .05, GDL[1] + .02, 2); CONS = [GDL[0] - .06, GDL[1] + .06]
shots.append({"type": "map", "t0": 88.45, "t1": 98.4, "plate": "gdl", "sat": [[88.45, .95], [92.7, .95], [93.6, .6], [98.4, .6]],
 "camera": [cam(88.45, [-103.0, 21.1], 260, .35, .55, .1), cam(91.6, [-103.3, 20.75], 150, .1, .52, -.05), cam(94.6, [-103.37, 20.7], 110, -.1, .55, .05), cam(98.4, [-103.38, 20.72], 125, -.28, .5, -.04)],
 "layers": [date(88.55, 98.3, "7 FEB 1985"), held(state('Jalisco', JAL, 88.45, fill_a=.25)), mark(GDL, 89.0, 96.1, "GUADALAJARA", 110),
            {"type": "mbubble", "lonlat": AG, "icon": "qmark", "dx": .03, "dy": -.16, "r": .07, "tail": [0, 1], "t0": 93.6, "t1": 96.1},
            mark(CONS, 96.25, 98.4, "CONSULADO EE. UU.", 80, color=[200, 215, 255])],
 "actors": [char("ag", "agent", 12, [K(90.5, [AG[0] - .12, AG[1] - .04]), K(92.4, AG, ease='io')], show=[90.5, 93.5], states=[{"t": 90.5, "state": "march"}, {"t": 92.45, "state": "idle"}, {"t": 92.8, "state": "shock"}], shakes=[{"t": 92.85, "dur": .6}])],
 "fx": [rip(AG, 92.85, 18, [235, 120, 140], 1.4, 3), rip(CONS, 96.3, 10, [200, 215, 255], 1.3, 2)]})
S(88.5, 'whoosh', .35); S(89.05, 'pop', .3); S(90.6, 'steps', .3); S(92.85, 'thud', .45); S(93.0, 'cello', .4); S(96.3, 'pop', .3)

# ============================================================ 16  98.4-102.25  a month later he was found dead in Michoacan (respectful: light pillar)
ZAMg = GD.land(*ZAM, 2)
shots.append({"type": "map", "t0": 98.4, "t1": 102.25, "plate": "gdl", "sat": .45,
 "camera": [cam(98.4, [-103.2, 20.6], 160, -.25, .5, .08), cam(100.3, [-102.6, 20.2], 220, .0, .48, -.05), cam(102.25, [-102.35, 20.05], 180, .2, .5, .05)],
 "layers": [date(98.5, 102.2, "MARZO 1985"), state('Michoacán', MIC, 100.9, fill_a=.4), lab(ZAM, "MICHOACÁN", 101.0, 102.2, 140, 32)],
 "fx": [{"type": "beam", "lonlat": ZAMg, "t0": 100.4, "t1": 102.25}, rip(ZAMg, 100.45, 30, [220, 220, 235], 1.6, 2)]})
S(98.45, 'whoosh', .3); S(100.45, 'cello', .45); S(101.0, 'church_bell', .2)

# ============================================================ 17  102.25-109.4  US response: every car searched at the border, traffic almost stops
CROSS = [BD.land(-117.03, 32.53, 3), BD.land(-110.94, 31.33, 3), BD.land(-106.45, 31.75, 3)]
Q = []
for ci, c in enumerate(CROSS):
    for k in range(4): Q.append((ci, k, BD.land(c[0] + .05 * (k - 1.5), c[1] - .22 - .13 * k, 2)))
shots.append({"type": "map", "t0": 102.25, "t1": 109.4, "plate": "bdr", "sat": .85,
 "camera": [cam(102.25, [-111.5, 30.8], 800, -.3, .52, .1), cam(104.6, [-111.8, 31.5], 700, -.05, .55, -.05), cam(107.0, [-109.0, 31.3], 640, .15, .55, .05), cam(109.4, [-107.5, 31.4], 520, .3, .52, -.04)],
 "layers": [ZF(regions=['United States of America'], color=USA, t0=103.75, fill_a=.35, land_only=False), lab([-111.0, 32.6], "EE. UU.", 103.8, 109.3, 60, 34),
            ZF(regions=['Mexico'], color=GOLD, t0=103.75, fill_a=.3, land_only=False, sweep=False), lab([-108.6, 30.3], "MÉXICO", 103.9, 109.3, 60, 32)],
 "actors": [char(f"cu{i}", "customs", 70, [K(104.45 + .15 * i, c)], show=[104.45 + .15 * i, 109.45], states=[{"t": 104.45, "state": "point"}, {"t": 107.6, "state": "angry"}]) for i, c in enumerate(CROSS)] +
           [char(f"q{ci}{k}", ["farmer", "supplier", "grower", "farmer"][k], 50, [K(105.2 + .1 * k, [p[0], p[1] - .3]), K(106.5 + .1 * k, p, ease='out')], show=[105.2 + .1 * k, 109.45], states=[{"t": 105.2, "state": "march"}, {"t": 106.6, "state": "idle"}, {"t": 107.65, "state": "worried"}], dust=False) for ci, k, p in Q],
 "fx": [{"type": "zone", "lonlat": c, "radius_km": 30, "t0": 104.5 + .15 * i, "t1": 109.4, "fill_a": .14, "color": USA} for i, c in enumerate(CROSS)]})
S(102.25, 'whoosh_big', .4); S(103.8, 'riser', .3); S(104.5, 'horn', .3); S(105.3, 'steps', .3); S(107.65, 'thud', .35)

# ============================================================ 18  109.4-113.65  April 1985: Caro Quintero caught in Costa Rica
CRa = AM.land(*CRI, 8)
shots.append({"type": "map", "t0": 109.4, "t1": 113.65, "plate": "amer", "sat": .85,
 "camera": [cam(109.4, [-97.0, 17.5], 2600, -.3, .5, .1), cam(111.4, [-90.0, 13.5], 1800, -.05, .52, -.05), cam(113.65, [-85.5, 10.8], 1250, .2, .5, .05)],
 "layers": [date(109.5, 113.6, "ABRIL 1985"), {"type": "route", "points": [GDLa, AM.sea(-95, 13, 60), CRa], "color": [235, 120, 140], "dash": 22, "width": 4, "t0": 110.4, "t1": 112.0},
            ZF(regions=['Costa Rica'], color=CRC, t0=112.55, fill_a=.65, land_only=False), lab([-84.0, 9.6], "COSTA RICA", 112.6, 113.6, 120, 32)],
 "actors": [char("gr3", "grower", 120, [K(110.45, GDLa), K(111.9, CRa, via=[-93, 14.8], ease='io')], show=[110.45, 113.7], states=[{"t": 110.45, "state": "worried"}, {"t": 111.75, "state": "hands_up"}], dust=False),
            char("so1", "soldier", 105, [K(111.75, [CRa[0] - .9, CRa[1] + .2])], show=[111.75, 113.7], states=[{"t": 111.75, "state": "point"}], dust=False)],
 "fx": [rip(CRa, 111.8, 160, CRC, 1.3, 3)]})
S(109.45, 'whoosh', .35); S(110.5, 'steps', .3); S(111.8, 'thud', .4); S(112.6, 'pop', .3)

# ============================================================ 19  113.65-119.65  April 1989: Felix Gallardo arrested in Guadalajara
BG = GD.land(GDL[0] + .02, GDL[1] - .01, 3)
SR = [GD.land(BG[0] + .2 * dx, BG[1] + .15 * dy, 2) for dx, dy in ((-1, .4), (1, .4), (-.7, -.8), (.7, -.8))]
shots.append({"type": "map", "t0": 113.65, "t1": 119.65, "plate": "gdl", "sat": .9,
 "camera": [cam(113.65, [-103.6, 21.0], 250, .3, .52, .1), cam(116.4, [-103.38, 20.72], 140, .05, .56, -.05), cam(119.65, [-103.33, 20.66], 115, -.25, .54, .05)],
 "layers": [date(113.75, 119.6, "ABRIL 1989"), held(state('Jalisco', JAL, 113.65, fill_a=.25)), mark(GDL, 118.3, 119.65, "GUADALAJARA", 110)],
 "actors": [char("b3", "boss", 14, [K(114.0, BG)], show=[114.0, 119.7], states=[{"t": 114.0, "state": "smile"}, {"t": 117.0, "state": "worried"}, {"t": 117.6, "state": "hands_up"}])] +
           [char(f"ar{i}", "soldier" if i < 2 else "cop", 13, [K(116.3 + .1 * i, [p[0] + (p[0] - BG[0]) * 1.5, p[1] + (p[1] - BG[1]) * 1.5]), K(117.4 + .1 * i, p, ease='out')], show=[116.3 + .1 * i, 119.7], states=[{"t": 116.3, "state": "march"}, {"t": 117.5, "state": "point"}], flip=p[0] > BG[0]) for i, p in enumerate(SR)],
 "fx": [rip(BG, 117.6, 14, [235, 120, 140], 1.3, 3)]})
S(113.7, 'whoosh', .35); S(116.35, 'steps', .35); S(117.6, 'thud', .45); S(118.35, 'pop', .3)

# ============================================================ 20  119.65-127.5  from prison he split his empire -> Tijuana to the Arellano Felix family
PGm = MX.land(*PG, 8); TIJm = MX.land(*TIJ, 6); JUAm = MX.land(*JUA, 6); CULm = MX.land(*CUL, 6)
shots.append({"type": "map", "t0": 119.65, "t1": 127.5, "plate": "mex", "sat": .8,
 "camera": [cam(119.65, [-103.3, 21.4], 800, .3, .5, .1), cam(122.4, [-106.5, 24.5], 1400, .05, .5, -.05), cam(124.8, [-114.3, 30.8], 1150, -.15, .5, .05), cam(127.5, [-114.8, 31.2], 980, -.3, .48, -.04)],
 "layers": [{"type": "mbubble", "lonlat": PGm, "icon": "crown", "dx": .09, "dy": -.2, "r": .07, "tail": [-1, 1], "t0": 121.1, "t1": 123.0},
            {"type": "route", "points": [PGm, TIJm], "via": [-110, 27], "color": BCN, "dash": 22, "width": 4, "t0": 122.6, "t1": 124.2},
            {"type": "route", "points": [PGm, JUAm], "color": CHI, "dash": 22, "width": 4, "t0": 122.8, "t1": 124.4},
            {"type": "route", "points": [PGm, CULm], "color": SIN, "dash": 22, "width": 4, "t0": 123.0, "t1": 124.6},
            state('Baja California', BCN, 124.3, fill_a=.6), lab(TIJm, "TIJUANA", 124.4, 127.4, 90, 32)],
 "actors": [char("b4", "boss", 110, [K(119.8, PGm)], show=[119.8, 127.55], states=[{"t": 119.8, "state": "think"}, {"t": 122.4, "state": "point"}], dust=False),
            char("htj", "heir_tj", 90, [K(124.4, MX.land(-116.6, 32.2, 10))], show=[124.4, 127.55], states=[{"t": 124.4, "state": "smile"}, {"t": 126.0, "state": "cheer"}],
                 label="Arellano Félix", label_show=[126.0, 127.45], label_k=1.05, label_size=28, dust=False)],
 "fx": [rip(PGm, 121.1, 90, WARM, 1.3, 2), rip(TIJm, 124.4, 160, BCN, 1.3, 3)]})
S(119.7, 'whoosh', .35); S(121.1, 'pop', .3); S(122.6, 'scroll', .35); S(124.4, 'slice', .5); S(126.05, 'pluck', .3)

# ============================================================ 21  127.5-135.85  Ciudad Juarez -> Carrillo Fuentes, Sinaloa -> younger men like Joaquin Guzman
shots.append({"type": "map", "t0": 127.5, "t1": 135.85, "plate": "mex", "sat": .8,
 "camera": [cam(127.5, [-108.5, 31.0], 1100, .3, .48, .1), cam(130.4, [-106.5, 31.0], 950, .1, .48, -.05), cam(132.3, [-107.2, 26.5], 1050, -.1, .5, .05), cam(135.85, [-107.5, 25.3], 900, -.3, .5, -.04)],
 "layers": [held(state('Baja California', BCN, 127.5, fill_a=.55)), {"type": "route", "points": [PGm, JUAm], "color": CHI, "dash": 22, "width": 4, "t0": 127.5, "t1": 129.1}, {"type": "route", "points": [PGm, CULm], "color": SIN, "dash": 22, "width": 4, "t0": 127.5, "t1": 129.1},
            state('Chihuahua', CHI, 127.55, fill_a=.55), lab(JUAm, "CIUDAD JUÁREZ", 127.6, 130.1, 90, 32),
            state('Sinaloa', SIN, 131.6, fill_a=.6), lab(CULm, "SINALOA", 131.65, 135.8, 90, 32)],
 "actors": [char("hjz", "heir_jz", 85, [K(127.6, MX.land(-106.0, 30.4, 10))], show=[127.6, 135.9], states=[{"t": 127.6, "state": "smile"}, {"t": 130.2, "state": "point"}], label="Carrillo Fuentes", label_show=[130.2, 131.55], label_k=1.05, label_size=28, dust=False),
            char("hsn", "heir_sin", 85, [K(131.65, MX.land(-107.2, 25.4, 10))], show=[131.65, 135.9], states=[{"t": 131.65, "state": "smile"}, {"t": 134.4, "state": "cheer"}], label="Joaquín Guzmán", label_show=[134.4, 135.8], label_k=1.05, label_size=28, dust=False)],
 "fx": [rip(JUAm, 127.6, 160, CHI, 1.3, 3), rip(CULm, 131.65, 160, SIN, 1.3, 3)]})
S(127.55, 'slice', .5); S(130.25, 'pluck', .3); S(131.65, 'slice', .5); S(134.45, 'pluck', .3)

# ============================================================ 22  135.85-141.65  three rival cartels turn on each other
FRONT = [MX.land(-110.8, 29.6, 10), MX.land(-107.6, 27.6, 10), MX.land(-106.0, 26.2, 10)]
shots.append({"type": "map", "t0": 135.85, "t1": 141.65, "plate": "mex", "sat": [[135.85, .8], [141.65, .55]],
 "camera": [cam(135.85, [-110.0, 28.5], 1700, -.3, .5, .1), cam(138.6, [-109.0, 28.2], 1450, .0, .55, -.05), cam(141.65, [-108.4, 27.8], 1250, .25, .52, .05)],
 "layers": [held(state('Baja California', BCN, 135.85, fill_a=.55)), held(state('Chihuahua', CHI, 135.85, fill_a=.55)), held(state('Sinaloa', SIN, 135.85, fill_a=.55)),
            stat(137.6, 141.5, 3, "CÁRTELES RIVALES", pos=(.76, .8), dur=.5, size=84)],
 "actors": [char("x1", "heir_tj", 110, [K(135.9, MX.land(-115.9, 31.0, 10))], show=[135.9, 141.7], states=[{"t": 135.9, "state": "idle"}, {"t": 139.9, "state": "angry"}], shakes=[{"t": 139.95, "dur": .9}], dust=False),
            char("x2", "heir_jz", 110, [K(135.9, MX.land(-105.8, 29.6, 10))], show=[135.9, 141.7], states=[{"t": 135.9, "state": "idle"}, {"t": 139.9, "state": "angry"}], shakes=[{"t": 140.0, "dur": .9}], dust=False, flip=True),
            char("x3", "heir_sin", 110, [K(135.9, MX.land(-107.6, 25.0, 10))], show=[135.9, 141.7], states=[{"t": 135.9, "state": "idle"}, {"t": 139.9, "state": "angry"}], shakes=[{"t": 140.05, "dur": .9}], dust=False)],
 "fx": [{"type": "muzzle", "lonlat": p, "t0": 139.9 + .2 * i, "count": 5, "per": .18, "size_km": 22, "spread": .9} for i, p in enumerate(FRONT)] +
       [rip(p, 139.95 + .2 * i, 120, [235, 120, 140], 1.2, 2) for i, p in enumerate(FRONT)]})
S(135.9, 'whoosh', .35); S(137.65, 'tick', .3); S(139.95, 'rifle', .25); S(140.2, 'rifle', .22); S(140.45, 'rifle', .22); S(140.7, 'cello', .4)

# ============================================================ 23  141.65-146.05  env side: Felix Gallardo always denied any role
shots.append({"type": "env", "t0": 141.65, "t1": 146.05, "env": "office", "view": "side", "camera": {"push": [1.1, 1.0]},
 "characters": [{"id": "boss", "height_m": 1.3, "at": [0.2, -0.4], "script": [{"t": 141.7, "state": "talk"}, {"t": 143.0, "state": "angry"}, {"t": 143.05, "shake": .8}, {"t": 144.6, "state": "worried"}]}],
 "layers": [{"type": "bubble", "icon": "cross", "pos": [.37, .28], "r": .09, "tail": [1, 1], "t0": 143.05, "t1": 145.9}]}
)
S(143.05, 'pop', .35)

# ============================================================ 24  146.05-156.2  today his old partner faces trial in Brooklyn, 40+ years later
BKa = AM.land(*BKN, 6)
shots.append({"type": "map", "t0": 146.05, "t1": 156.2, "plate": "amer", "sat": [[146.05, .9], [153.5, .9], [156.2, .7]],
 "camera": [cam(146.05, [-100.0, 26.0], 2600, -.3, .5, .1), cam(148.6, [-86.0, 34.0], 2900, -.05, .5, -.05), cam(151.0, [-76.5, 39.0], 1600, .15, .52, .05), cam(156.2, [-88.0, 30.0], 3400, .3, .46, -.04)],
 "layers": [date(146.15, 150.2, "2026"), {"type": "route", "points": [GDLa, BKa], "via": [-90, 33], "color": [240, 232, 214], "dash": 22, "width": 4, "t0": 147.5, "t1": 149.1},
            ZF(regions=['United States of America'], color=USA, t0=149.25, fill_a=.3, land_only=False), mark(BKa, 149.3, 156.2, "BROOKLYN", 105, color=[200, 215, 255]),
            ZF(regions=['Mexico'], color=GOLD, t0=146.1, fill_a=.3, land_only=False, sweep=False),
            stat(150.5, 155.8, 40, "AÑOS", prefix="+", pos=(.3, .32), dur=1.1)],
 "actors": [char("gr4", "grower", 230, [K(147.45, GDLa), K(149.2, BKa, via=[-90, 33], ease='io')], show=[147.45, 156.25], states=[{"t": 147.45, "state": "march"}, {"t": 149.25, "state": "worried"}], dust=False)],
 "fx": [rip(BKa, 149.3, 260, USA, 1.4, 3), rip(GDLa, 152.3, 260, [235, 120, 140], 1.6, 2)]})
S(146.1, 'whoosh_big', .4); S(147.5, 'steps', .3); S(149.3, 'pop', .35); S(150.55, 'clock', .3); S(152.3, 'cello', .5); S(154.5, 'church_bell', .2)

# ============================================================ transitions + overlays
st.transitions = [{"t": 7.75, "type": "dip"}, {"t": 13.4, "type": "zoom"}, {"t": 18.1, "type": "whip", "dir": 1}, {"t": 30.7, "type": "whip", "dir": -1}, {"t": 33.4, "type": "zoom"},
                  {"t": 40.6, "type": "whip", "dir": 1}, {"t": 47.2, "type": "zoom"}, {"t": 61.65, "type": "whip", "dir": -1}, {"t": 64.95, "type": "zoom"}, {"t": 81.95, "type": "whip", "dir": 1},
                  {"t": 88.45, "type": "dip"}, {"t": 98.4, "type": "zoom"}, {"t": 102.25, "type": "flash"}, {"t": 109.4, "type": "whip", "dir": -1}, {"t": 113.65, "type": "zoom"},
                  {"t": 119.65, "type": "whip", "dir": 1}, {"t": 135.85, "type": "zoom"}, {"t": 141.65, "type": "dip"}, {"t": 146.05, "type": "whip", "dir": -1}]
st.grade = [{"t0": 92.7, "t1": 102.2, "type": "cold", "amt": .45}, {"t0": 0, "t1": 7.7, "type": "cold", "amt": .2}]
TL = {"type": "timeline", "t0": .6, "t1": 155.6, "span": [1975, 2027], "events": [1977, 1985, 1989, 2026], "y": .955, "x": [.13, .87],
      "key": [[.3, 2026], [7.6, 2026], [8.2, 1980], [33.0, 1980], [33.5, 1977], [40.4, 1977], [41.0, 1980], [71.0, 1980], [71.4, 1984], [88.2, 1984], [88.6, 1985], [113.5, 1985], [113.8, 1989], [145.8, 1989], [146.4, 2026], [156, 2026]]}
st.save('scenes.json', fmt='16x9', exposure=1.15, tail=1.2, voice='voiceover.wav', overlays=[TL], bloom={"thr": 170, "amt": .28, "sigma": 14}, ssaa=2.0)

"""Max: everything that is only his. Face shape, own sculpted offsets, half smile, brows, loose hair with short uneven bangs, fair clean-shaven skin, tunic details.
Called from build_couple.py when WHO=him. All shapes and textures are made here from scratch."""
from common import *
import hair as HR, bmesh, face_him as F5
from PIL import Image, ImageDraw, ImageFilter
unit = HR.unit; rng = np.random.default_rng(11)

# ---------------------------------------------------------------- morph targets ("@" = both sides)
FACE = {"head-oval": .42, "head-round": .22, "head-scale-depth-incr": .17, "head-scale-horiz-decr": .03, "head-scale-vert-decr": .07, "head-square": .34, "forehead-scale-vert-incr": .24,
 "nose-base-down": .056, "nose-curve-convex": .08, "nose-hump-incr": .06, "nose-nostrils-angle-down": .20, "nose-nostrils-width-incr": .15, "nose-point-up": .235, "nose-point-width-decr": .03, "nose-scale-depth-decr": .15, "nose-scale-horiz-incr": .057, "nose-septumangle-decr": .30, "nose-trans-down": .03, "nose-volume-decr": .10, "nose-width2-incr": .05, "nose-width3-incr": .06,
 "mouth-angles-up": .12, "mouth-lowerlip-height-decr": .20, "mouth-lowerlip-width-incr": .05, "mouth-scale-depth-incr": .22, "mouth-scale-horiz-incr": .22, "mouth-scale-vert-decr": .18, "mouth-trans-up": .33, "mouth-upperlip-height-incr": .16, "mouth-upperlip-volume-incr": .22, "mouth-upperlip-width-incr": .17, "mouth-cupidsbow-incr": .15, "mouth-laugh-lines-in": .22,
 "chin-bones-incr": .25, "chin-height-decr": .20, "chin-jaw-drop-decr": .12, "chin-prominent-incr": .28, "chin-triangle": .20, "chin-cleft-incr": .06,
 "eye-eyefold-angle-up@": .06, "eye-eyefold-down@": .30, "eye-push1-out@": .20, "eye-push2-out@": 1., "eye-scale-incr@": .27, "eye-bag-incr@": .10, "eyebrows-angle-down": .06, "eyebrows-trans-forward": .22, "eyebrows-trans-down": .10,
 "cheek-volume-incr@": .14, "ear-scale-depth-incr@": .07, "ear-scale-incr@": .27, "ear-trans-forward@": .20, "ear-wing-incr@": .10,
 # build: lean, natural shoulders
 "measure-shoulder-dist-decr": 1., "upperarm-shoulder-muscle-decr@": .75, "upperarm-muscle-decr@": .30, "upperarm-fat-decr@": .30, "torso-scale-horiz-decr": .55, "neck-scale-horiz-decr": .42, "neck-scale-depth-decr": .10, "torso-scale-depth-decr": .15}
MACRO = dict(gender=1., age=.60, muscle=.52, weight=.44, height=.58, proportions=.68, race=dict(asian=0., caucasian=1., african=0.))
def targets():
    out = {}
    for k, w in FACE.items():
        if k.endswith("@"): out["l-" + k[:-1]] = w; out["r-" + k[:-1]] = w
        else: out[k] = w
    return out

# ---------------------------------------------------------------- sculpting on top of the targets, in millimetres: centre, radii, push
GROW = 1.04   # the head is this much larger than the first fit
SCULPT = [((43, -148, 1729.5), (13, 12, 6), (0, -1.3, -1.6)),     # heavier outer brow, lids sit deeper
 ((0, -178, 1682), (9, 9, 7), (0, -.6, .5)), ((13.5, -163, 1679.5), (5, 7, 5), (1.2, -.8, -.2)), ((0, -165, 1700), (6, 9, 12), (0, -.6, 0)),   # rounder tip and wings
 ((41, -134, 1696), (15, 16, 13), (.6, -1.6, .6)),                 # cheek apples
 ((22, -148, 1679), (4.5, 7, 6), (0, .7, 0)), ((27, -144, 1668), (4.5, 7, 6), (0, .9, 0)), ((31, -139, 1657), (4.5, 7, 6), (0, .8, 0)),       # smile fold
 ((0, -160, 1622), (20, 14, 13), (0, 1.0, 0)), ((62, -88, 1642), (18, 26, 18), (-1.6, 0, .6)),   # softer chin and jaw corner
 ((28, -156, 1731), (20, 12, 7), (0, -1.5, -.5)),                  # brow ridge: deep-set eyes
 ((50, -118, 1667), (13, 20, 14), (-1.7, 1.0, 0)), ((38, -132, 1641), (15, 15, 12), (-1.0, 1.3, .3)), ((58, -118, 1700), (12, 16, 7), (.9, -.5, 0)),   # cheek hollow, no jowl, cheekbone
 ((60, -40, 1795), (26, 50, 30), (2.4, 0, 1.6)),
 ((0, -160, 1658.2), (22, 12, 2.6), (0, 0, -.55)), ((0, -160, 1652.6), (22, 12, 2.6), (0, 0, .55))]   # lips meet
def grown(c): return np.array([c[0] * GROW, c[1] * GROW + 2.2, 1712 + (c[2] - 1712) * GROW])
def sculpt(V, mask):
    V = V.copy(); P = V * 1000; D = np.zeros_like(V)
    for c, r, d in SCULPT:
        for sg in ((1, -1) if c[0] else (1,)):
            w = np.exp(-(((P - grown(c) * [sg, 1, 1]) / np.array(r) / GROW) ** 2).sum(1)); D += w[:, None] * np.array(d) * [sg, 1, 1]
    V[mask] += D[mask] / 1000; return V

# ---------------------------------------------------------------- hairline as elevation over azimuth, seen from the middle of the skull
HC = np.array([0, -.070, 1.738]); AZ = [0, 10, 20, 29, 36, 45, 57.5, 70, 76, 79, 82, 85, 89, 95, 106, 118, 134, 150, 180]; EL = [44.8, 44.9, 44.8, 43.2, 39.2, 33.2, 26.4, 17.2, 7.4, -1.0, -6.5, -14, -18, -14.5, -17, -31.5, -41, -44, -43]      # seen from the front: broad and high, square corners, the edge then runs almost straight down the temples
def hairline(p):   # degrees above the hairline (negative on bare skin), azimuth, elevation
    q = p - HC; sa = np.degrees(np.arctan2(q[:, 0], -q[:, 1])); el = np.degrees(np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1]))); az = abs(sa); sd = np.sign(sa); az = az + smooth(48, 60, az) * smooth(92, 84, az) * smooth(-4, 6, el) * (2.1 * np.sin(el * .42 + 1.7 * sd) + 1.5 * np.sin(el * .93 + 2.6 * sd + 1) + .8 * np.sin(el * 2.1 - sd))      # down the temples the edge wanders in and out as well
    wob = 1.3 * np.sin(sa * .13 + .8) + 1.2 * np.sin(sa * .29 + 2.4) + .9 * np.sin(sa * .71 + 1) + .7 * np.sin(sa * 1.33 + 4) + .5 * np.sin(sa * 2.3)
    for c, w_, a in ((-52, 2.6, 2.6), (-46, 2.8, -4.4), (-39, 3.2, 4.6), (-31, 2.6, -4.2), (-24, 2.4, 3.2), (-17, 2.6, -4.6), (-9, 3.0, 2.8), (11, 2.6, -2.6), (17, 1.8, 1.6), (25, 3.8, 4.4), (33, 2.0, -1.4), (41, 3.0, -3.2), (50, 3.2, 2.2)): wob = wob + a * np.exp(-((sa - c) / w_) ** 2)      # small dips and points, no two alike
    wob = wob * smooth(68, 54, az)
    return el - np.interp(az, AZ, EL) - wob, az, el
def burn(p):   # sideburns: long and dark in front of the ear, of one width down to its lobe, thinning out to the front and over the last centimetre
    x, y, z = p.T; f = -.0838 + .0030 * smooth(1.752, 1.728, z) + .0045 * smooth(1.722, 1.676, z) + .0011 * np.sin(z * 900 + 2 * np.sign(x)) + .0007 * np.sin(z * 2300 + np.sign(x)); return smooth(.050, .056, abs(x)) * smooth(f - .0078, f + .0085, y) * smooth(-.0655, -.0705, y) * smooth(1.6920, 1.7130, z - .45 * (y + .078)) * smooth(1.756, 1.744, z)
BURN_ROOTS = .46      # how dark the skin between the roots of the sideburns is painted
def scalp_masks(p, earT):   # how densely hair grows, and how dark the skin between the roots is painted
    d, az, el = hairline(p); ne = smooth(.0015, .006, earT.query(p)[0]); front = smooth(66, 40, az)
    dens = smooth(-1.2, 1.6, d) * (1 + 2.4 * smooth(14, 5, d)) * front + smooth(-1.5, 3.5, d) * (1 - front); return np.maximum(dens * (1 + 1.2 * smooth(.030, .012, earT.query(p)[0])), burn(p) * 5.) * ne, np.maximum(.86 * (smooth(-2.0, 6.5, d) * front + smooth(-1.5, 8.5, inside(p)[0]) * (1 - front)) + .14 * smooth(4, 8, d), BURN_ROOTS * burn(p)) * ne

# ---------------------------------------------------------------- brows: dark, low, flat on top as far as the outer third, full and dense at the inner end, then falling gently outwards
BX = [9, 12, 18, 26, 34, 40, 45, 50, 55, 60]; BT = [7.6, 9.1, 10.8, 12.2, 13.2, 13.4, 13.0, 11.9, 10.1, 7.9]; BL = [4.3, 3.5, 3.2, 3.5, 4.2, 4.8, 5.2, 5.3, 5.1, 5.0]   # mm from the middle and above the pupils, read off two front views: top edge, bottom edge. A straight, low bar, then it falls outwards
def brow_field(p, ez):      # read off the finished head
    p = np.asarray(p); x, z = abs(p[:, 0]) * 1000, (p[:, 2] - ez) * 1000; t, b = np.interp(x, BX, BT), np.interp(x, BX, BL); c, h = (t + b) / 2, (t - b) / 2 + .1; v = (z - c) / h
    return smooth(1.30, .30, abs(v)) * smooth(6.5, 21., x) * smooth(61.5, 49., x) * smooth(-.092, -.106, p[:, 1]), v, (x - 9) / 51
def brow_dir(ez):
    def f(p, n): _, v, u = brow_field(p, ez); s = np.sign(p[:, 0]); up = .26 * (1 - np.clip(u * 3.6, 0, 1)) ** 1.2; return np.c_[s * (.25 + np.clip(u, 0, 1) ** .5), 0 * u, up + .24 * smooth(.15, .45, u) - 1.35 * smooth(.52, .95, u) - .50 * v * smooth(.1, .5, u)]
    return f

# ---------------------------------------------------------------- hair: loose waves that fall forward and sideways from the crown, short uneven bangs placed by hand
# Bangs, read off one front view after levelling the eyes. Unit: distance between the pupils; x to HIS left, y up from the eye line (hairline 1.42 in the middle, top of the brows .26).
# Each lock: path from the hairline to its tip | number of hairs | how far behind the hairline it starts (mm) | how far to the side that root lies (mm, so that locks cross) | wave (mm) and its length (mm).
# Nothing is even: roots, depths, lengths, gaps, curves and directions are all their own. His left: a loose, wavy, tangled piece over the corner of the temple. His right: open, a few fine strands.
# the bangs, hand-placed: path from the hairline to the tip (x to HIS left, height above the pupils, both in distances between the eyes), hairs, how far behind the hairline the lock starts (mm), sideways offset of the root (mm), wave (mm), its length (mm)
# hairs is the true number of hairs that show; a path may turn back on itself: half loops
BANGS = [      # his left, over the corner of the temple: loose curls and half loops with skin between them, every tip at its own height
         (((.47, 1.41), (.56, 1.25), (.52, 1.08), (.57, .92), (.69, .85), (.78, .92)), 20, 40, 5, 1.0, 27),
         (((.58, 1.38), (.70, 1.22), (.68, 1.03), (.76, .86), (.90, .78), (.93, .66)), 34, 48, -5, 1.2, 30),
         (((.70, 1.32), (.82, 1.15), (.93, 1.00), (.88, .82), (.77, .70), (.80, .54)), 26, 30, 6, 1.2, 28),
         (((.79, 1.25), (.90, 1.08), (.88, .92), (.98, .78), (1.06, .66), (1.02, .50), (.94, .46)), 34, 44, -5, 1.1, 31),
         (((.88, 1.15), (1.00, 1.00), (1.05, .84), (1.02, .68), (1.07, .55)), 28, 26, 4, 1.0, 27),
         (((.95, 1.03), (1.05, .88), (1.08, .72), (1.02, .60), (.93, .63), (.90, .72)), 14, 18, 4, .8, 26),
         (((.64, 1.35), (.82, 1.25), (.96, 1.11), (.95, .97), (.84, .92), (.76, .99)), 13, 36, -8, .8, 28),
         (((.75, 1.28), (.72, 1.12), (.62, .99), (.60, .84), (.66, .73)), 12, 28, 6, .9, 27),
         (((.53, 1.39), (.63, 1.27), (.77, 1.16), (.79, 1.04), (.72, .97)), 12, 22, -6, .7, 29),
         (((.84, 1.20), (.80, 1.02), (.85, .86), (.80, .72), (.71, .66)), 9, 34, 3, .8, 26),
         (((.60, 1.37), (.80, 1.14), (1.00, .94), (1.13, .82), (1.15, .67)), 3, 40, -6, .4, 30),
         (((.68, 1.33), (.66, 1.06), (.55, .80), (.53, .60)), 2, 30, 4, .5, 33),
         # the middle: one dark lock of joined strands left of the centre, a shorter one across it, open skin on both sides
         (((-.10, 1.43), (-.15, 1.25), (-.23, 1.05), (-.34, .84), (-.43, .68), (-.46, .59)), 10.5, 44, 4, .30, 46),
         (((-.27, 1.41), (-.25, 1.26), (-.18, 1.10), (-.09, 1.01)), 6.5, 34, 7, .35, 40),
         (((.10, 1.42), (.05, 1.31), (-.03, 1.23)), 7, 26, 4, .4, 30),
         (((.32, 1.41), (.26, 1.30), (.19, 1.19), (.13, 1.09)), 4, 38, 5, .5, 33),
         (((.38, 1.41), (.40, 1.27), (.37, 1.16)), 8, 24, -4, .5, 28),
         # his right: clearly separate locks with wide and narrow gaps, no two of one length
         (((-.33, 1.40), (-.38, 1.31), (-.45, 1.26)), 4, 22, 3, .3, 28),
         (((-.50, 1.38), (-.57, 1.20), (-.69, 1.02), (-.77, .88)), 9.5, 40, 5, .5, 38),
         (((-.58, 1.35), (-.65, 1.25), (-.76, 1.18)), 7, 26, 5, .4, 30),
         (((-.84, 1.18), (-.92, 1.02), (-1.03, .86), (-1.05, .72)), 11, 30, 4, .6, 30),
         (((-.90, 1.10), (-.96, 1.01), (-1.03, .95)), 6, 16, 2, .3, 26),
         (((-.72, 1.29), (-.80, 1.13), (-.86, .94), (-.95, .82)), 2, 34, 3, .4, 36),
         (((-.20, 1.41), (-.28, 1.28), (-.38, 1.15)), 2, 26, 4, .4, 30),
         # his left, short ones at the edge over and between the long ones
         (((.55, 1.39), (.60, 1.24), (.68, 1.12)), 16, 28, 5, .6, 27), (((.66, 1.34), (.69, 1.18), (.66, 1.02)), 18, 24, -5, .6, 29), (((.76, 1.28), (.84, 1.12), (.95, 1.02)), 18, 30, 4, .6, 28), (((.86, 1.18), (.92, 1.02), (.90, .88)), 18, 22, -4, .6, 26), (((.50, 1.40), (.60, 1.19), (.58, 1.00), (.67, .78), (.65, .62)), 26, 46, 4, 1.0, 29)]
# Long locks read off the same front view, tilt and perspective undone: name, hairs, path from the root to the tip in mm (x to HIS left, y back, z above the eye line), and further copies of it: (how far back in mm, length, hairs), every copy bent its own way.
# a: his right, swept from the parting over the corner, loose down the temple and out into open curls at the height of the ear. b: his left, tighter loops with sky inside. n: the lock beside the neck. t: single hairs on top.
LOCKS = [('a1', 13, [(28,-95,103),(11,-96,111),(-4,-97,112),(-19,-98,109),(-32,-95,103),(-45,-93,94),(-57,-90,84),(-66,-86,74),(-76,-82,64),(-88,-78,53)], [(14, 0.95, 8), (31, 1.05, 8), (50, 0.9, 8)]),
         ('a2', 20, [(24,-105,99),(6,-106,103),(-12,-107,102),(-29,-106,97),(-42,-99,88),(-54,-93,77),(-66,-86,66),(-75,-78,56),(-83,-71,45),(-84,-67,32),(-92,-64,24),(-103,-60,17),(-111,-58,10),(-114,-55,2)], [(15, 0.85, 9), (33, 1.0, 10), (52, 0.9, 9), (70, 0.8, 8)]),
         ('a3', 24, [(14,-112,98),(-4,-111,100),(-22,-110,97),(-35,-109,89),(-47,-107,78),(-58,-102,67),(-69,-98,56),(-77,-93,45),(-80,-88,29),(-89,-83,23),(-101,-79,16),(-110,-74,10),(-119,-70,3),(-124,-68,-2),(-125,-65,-10),(-121,-63,-16),(-115,-59,-20),(-112,-56,-26),(-114,-53,-32),(-120,-50,-34)], [(6, 0.92, 8), (19, 0.75, 8), (42, 0.9, 6)]),
         ('a4', 18, [(-5,-112,96),(-22,-110,93),(-36,-107,84),(-48,-105,73),(-59,-101,61),(-70,-96,49),(-77,-90,37),(-81,-85,27),(-91,-80,22),(-104,-76,14),(-115,-71,6),(-125,-67,0),(-129,-64,-7),(-126,-60,-15),(-121,-57,-20),(-120,-53,-27),(-125,-50,-33),(-132,-46,-34)], [(-5, 0.9, 7), (22, 0.8, 7), (48, 0.85, 7)]),
         ('a5', 7, [(-43,-98,87),(-55,-93,76),(-66,-88,64),(-74,-83,51),(-80,-78,38),(-84,-73,27),(-94,-69,19),(-103,-66,12),(-99,-63,7),(-93,-63,2),(-86,-63,-2),(-82,-64,-2)], [(9, 0.8, 3)]),
         ('a6', 4, [(-64,-84,56),(-73,-80,43),(-79,-75,29),(-86,-70,22),(-94,-66,18),(-103,-62,12),(-102,-59,3),(-102,-58,-4),(-101,-56,-9)], [(16, 0.9, 2)]),
         ('a7', 0, [(-52,-90,87),(-61,-86,77),(-72,-82,64),(-84,-79,59),(-96,-75,60),(-103,-71,67),(-103,-69,77),(-98,-68,81),(-91,-66,82)], [(13, 0.8, 2)]),
         ('a8', 0, [(-56,-88,83),(-70,-83,69),(-88,-79,59),(-100,-74,51),(-112,-69,40),(-123,-65,26),(-129,-60,14),(-130,-57,5),(-128,-55,-3),(-124,-52,-12)], []),
         ('a9', 2, [(-32,-92,106),(-43,-89,104),(-53,-86,98),(-65,-83,90),(-72,-80,87),(-75,-78,84)], [(12, 1.1, 2), (30, 1.3, 3)]),
         ('a10', 9, [(-40,-90,101),(-54,-86,88),(-66,-82,75),(-76,-78,62),(-83,-75,53),(-90,-72,48)], [(11, 0.9, 5), (27, 1.1, 6)]),
         ('a11', 9, [(-58,-88,70),(-68,-83,60),(-78,-79,52),(-85,-74,45),(-85,-71,38),(-84,-69,32),(-88,-66,26)], [(13, 1.1, 5), (30, 1.0, 6), (49, 1.1, 6)]),
         ('a12', 3, [(-66,-80,63),(-77,-76,52),(-85,-72,45),(-91,-70,39),(-96,-68,33)], [(18, 1.2, 2)]),
         ('a13', 2, [(-77,-78,27),(-83,-75,21),(-86,-72,14),(-84,-73,5),(-82,-74,-1)], []),
         ('a14', 7, [(-81,-66,36),(-88,-63,28),(-99,-59,22),(-109,-56,17),(-113,-53,9),(-112,-51,2),(-116,-48,-3)], [(17, 0.8, 4)]),
         ('n1', 9, [(-79,8,-58),(-72,5,-79),(-67,2,-97),(-72,-1,-103),(-77,-4,-111),(-79,-7,-118),(-79,-10,-126)], [(14, 0.8, 5)]),
         ('n2', 7, [(-77,12,-58),(-70,9,-78),(-66,6,-97),(-71,3,-105),(-72,0,-113),(-71,-3,-120),(-68,-5,-126)], []),
         ('n3', 5, [(-74,16,-58),(-68,13,-80),(-65,10,-99),(-66,7,-110),(-67,4,-119),(-70,2,-126),(-71,0,-132)], []),
         ('b1', 9, [(42,-108,92),(51,-105,81),(60,-102,78),(71,-98,73),(78,-94,65),(79,-90,56),(75,-88,49),(68,-87,47),(65,-86,50)], [(9, 0.9, 5), (22, 0.9, 5)]),
         ('b2', 16, [(40,-106,97),(49,-103,89),(59,-101,83),(69,-98,81),(78,-93,76),(83,-89,67),(85,-84,57),(82,-81,46),(77,-79,39),(71,-76,35)], [(13, 0.95, 8), (28, 0.9, 6), (45, 1.0, 6)]),
         ('b3', 0, [(54,-100,86),(66,-96,80),(77,-92,77),(84,-88,71),(89,-84,60),(90,-80,48),(89,-76,37),(84,-75,30),(79,-75,28),(72,-74,29)], [(15, 0.85, 4), (34, 0.8, 3)]),
         ('b4', 0, [(61,-94,81),(73,-90,77),(82,-86,72),(86,-82,58),(87,-79,43),(82,-77,33),(77,-74,31)], [(17, 0.9, 3)]),
         ('b5', 2, [(70,-84,52),(75,-81,44),(82,-78,39),(88,-75,34),(89,-73,26),(86,-71,19),(82,-70,16),(79,-68,20)], [(12, 0.9, 2)]),
         ('b6', 0, [(71,-80,37),(74,-77,26),(76,-73,14),(79,-70,3),(82,-67,5),(87,-65,11),(95,-62,19)], [(18, 0.8, 2)]),
         ('b7', 7, [(73,-84,46),(74,-80,32),(75,-76,19),(76,-71,8),(78,-67,2),(79,-65,-3)], [(13, 0.8, 6), (28, 1.0, 7), (46, 0.9, 7)]),
         ('b8', 5, [(75,-78,38),(77,-74,22),(80,-69,10),(82,-65,1),(83,-62,-6)], [(15, 0.9, 4), (33, 1.05, 4)]),
         ('b9', 8, [(73,-86,57),(75,-83,42),(74,-81,27),(73,-78,14),(74,-75,6),(75,-73,1)], [(14, 0.85, 6), (30, 1.0, 7), (50, 1.0, 7)]),
         ('b12', 12, [(58,-82,92),(65,-77,82),(71,-71,69),(75,-65,55),(77,-59,41),(78,-54,27),(77,-49,15)], [(8, 0.9, 9), (-8, 0.85, 9), (17, .8, 7)]),
         ('b10', 0, [(51,-88,98),(59,-85,100),(66,-82,97),(70,-80,91),(70,-79,83),(66,-78,78)], []),
         ('b11', 6, [(37,-112,101),(46,-114,92),(54,-115,83),(58,-115,72),(57,-114,61),(53,-112,53)], [(-6, 0.7, 4), (12, 1.0, 6), (28, 1.0, 6)]),
         ('t1', 1, [(32,-70,98),(33,-69,107),(31,-67,118),(28,-66,127),(22,-65,133),(15,-63,135),(9,-62,133)], []),
         ('t2', 5, [(35,-82,99),(29,-81,107),(26,-79,114),(24,-78,123)], [(16, 0.8, 4)]),
         ('t3', 3, [(52,-84,81),(51,-81,91),(53,-79,99),(54,-78,106)], [(-14, 0.8, 2)]),
         ('t4', 3, [(34,-96,106),(42,-94,104),(49,-92,98),(53,-90,90),(59,-88,89)], [(20, 0.9, 3)]),
         ('t5', 1, [(46,-70,97),(46,-69,105),(43,-67,112),(38,-66,114)], [])]
BACK = [(-62,0.5,12),(-70,0.72,-8),(-78,0.42,-22),(-86,0.8,-14),(-94,0.55,-40),(-101,0.9,-58),(-108,0.36,-30),(-114,0.7,-72),(-121,0.95,-62),(-127,0.45,-88),(-134,0.75,-54),(-141,0.3,-72),(-147,0.88,-112),(-154,0.55,-66),(-161,0.95,-66),(-168,0.4,-58),(-175,0.72,-118),(178,0.25,-70),(171,0.9,-52),(163,0.5,-108),(156,0.8,-74),(148,0.35,-56),(141,0.92,-62),(133,0.62,-68),(126,0.42,-88),(119,0.86,-60),(112,0.55,-76),(104,0.78,-44),(96,0.38,-28),(89,0.66,-20),(81,0.9,-6),(73,0.52,6),(64,0.7,16),(-150,1.15,-90),(-118,1.2,-94),(152,1.2,-98),(124,1.15,-82),(-172,1.25,-78),(170,0.15,-40),(-130,0.15,-34),(110,0.15,-20),(-90,0.12,4),(140,0.1,-30),(-160,0.1,-46),(-55,0.08,0),(-40,0.22,0),(-28,0.05,0),(-14,0.3,0),(0,0.12,0),(12,0.34,0),(22,0.06,0),(35,0.24,0),(48,0.1,0),(58,0.3,0),(-50,0.42,0),(42,0.45,0),(-5,0.55,0),(18,0.6,0),(-30,0.62,0),(-100,-0.35,-20),(-150,-0.42,-40),(165,-0.3,-50),(125,-0.45,-36),(80,-0.36,-6),(30,-0.4,0),(-20,-0.34,0),(-65,-0.44,4),(145,-0.25,-60),(-125,-0.28,-30),(100,-0.5,-24),(-175,-0.38,-44),(55,-0.22,0),(-45,-0.26,0),(-112,1.05,-74),(-126,1.0,-78),(-137,1.15,-96),(-147,1.0,-92),(-157,1.2,-114),(-166,1.05,-100),(-178,1.1,-92),(174,1.2,-124),(164,1.0,-104),(157,1.15,-90),(146,1.05,-100),(136,1.1,-86),(128,1.0,-78),(116,1.1,-70)]
BH, BB = 1.42, .26      # hairline and top of the brows in that view
WHORL = unit(np.array([.012, .092, .070])); PART = .016      # the crown everything grows away from, and where the front falls to either side
EAR = np.array([-.0543, 1.6804]); ERY, ERZ = .0185, .0200      # the bare part of the ears: middle (y, z) and half size; hair falls over the top of them and tucks in behind
def lock_texture(path, W=1024, H=512, cols=8):
    """eight strips, root at the top: 0-1 full locks, 2 a looser one, 3 a wisp of some seven hairs, 4 the full lock in shadow, 5 the loose one in shadow, 6 four hairs, 7 two hairs. Every hair ends in a point at its own length"""
    s = 3; A = Image.new("L", (W * s, H * s), 0); C = Image.new("L", (W * s, H * s), 105); da, dc = ImageDraw.Draw(A), ImageDraw.Draw(C); r = np.random.default_rng(4); cw = W * s / cols; t = np.linspace(0, 1, 70)
    for k, (cnt, w0, conv) in enumerate(((40, 9.5, .62), (34, 9.5, .50), (24, 9, .72), (9, 11, .85), (38, 9.5, .60), (24, 9, .72), (4, 23, 1.0), (2, 38, 1.0))):
        for i in range(cnt):
            x0 = r.uniform(.08, .92) if cnt > 7 else (i + .5) / cnt * .66 + .17 + r.normal(0, .05); x1 = .5 + (x0 - .5) * (1 - conv * r.uniform(.6, 1.2)) + r.normal(0, .05); amp = r.uniform(.008, .040); ph = r.uniform(0, 6.3); end = 1 - (.64 * r.random() ** 1.6 if cnt > 7 else .30 * r.random() ** 2); u = t * end; x = (x0 + (x1 - x0) * u ** 1.2 + amp * np.sin(u * r.uniform(4, 8) + ph)).clip(.04, .96)
            w = r.uniform(.72, 1.2) * w0 * np.minimum(1, (1.0 - t) * (2.6 if cnt > 7 else 3.2) + .05) ** .9 * (.55 + .45 * smooth(0, .1, t)); v = int(np.clip(r.normal(92, 46), 8, 255)); st = r.uniform(0, .04); q = np.c_[(k + x) * cw, (st + u * (.995 - st)) * H * s]
            for a, b, wi in zip(q[:-1], q[1:], w): da.line((*a, *b), fill=255, width=max(2, int(round(wi)))); dc.line((*a, *b), fill=v, width=max(3, int(round(wi))) + 1)
    A = np.asarray(A.resize((W, H), Image.LANCZOS)); C = np.asarray(C.resize((W, H), Image.LANCZOS), float)[..., None] / 255; C[:, W // 2:W * 3 // 4] *= .68; C = (np.array([.0030, .0021, .0016]) + C * np.array([.0262, .0174, .0122])) ** (1 / 2.2) * 255; Image.fromarray(np.dstack([C.round().astype(np.uint8), A])).save(path); return path
def along(G, u):   # G (m, k, 3) read at the parameters u (m, j) in 0..1
    k = G.shape[1] - 1; x = np.clip(u, 0, 1) * k; i = np.minimum(x.astype(int), k - 1); f = (x - i)[..., None]; m = np.arange(len(G))[:, None]; return G[m, i] * (1 - f) + G[m, i + 1] * f
class Skull:
    """the head without its ears as a smooth surface: where a point lies on it, which way is out"""
    def __init__(s, V, N, ids): s.V, s.N, s.t = V[ids], N[ids], HR.cKDTree(V[ids])
    def at(s, q):
        sh = q.shape; q = q.reshape(-1, 3); d, i = s.t.query(q, k=9); w = 1 / (d ** 2 + 9e-6); w /= w.sum(1, keepdims=True); n = unit((s.N[i] * w[..., None]).sum(1)); h = (((q[:, None] - s.V[i]) * s.N[i]).sum(-1) * w).sum(1); return (q - n * h[:, None]).reshape(sh), n.reshape(sh), h.reshape(sh[:-1])
def low(p, seed, size):   # a slow random field, about -1..1
    r = np.random.default_rng(seed); k = unit(r.normal(0, 1, (6, 3))) * r.uniform(.6, 1.5, (6, 1)) / size; return np.sin(p @ k.T * 6.283 + r.uniform(0, 6.3, 6)).sum(-1) / 2.6
SWEEP = [1.]      # 0: straight forward, as the roots of the bangs run
def flow(p, n, ez, turn=0.):   # away from the crown: forwards on top, to both sides in front, down over the temples and the back, round the ears
    r = unit(p - HC); x, y, z = p.T; o_ = np.ones(len(p)); c = r @ WHORL; t = -(WHORL - c[:, None] * r); a = np.arccos(np.clip(c, -1, 1)); t = unit(t); t = t + np.cross(r, t) * (.42 * np.exp(-(a / .42) ** 2) * smooth(-.075, -.030, y))[:, None]
    fw = smooth(-.085, -.128, y) * smooth(ez + .020, ez + .060, z); t = unit(t); sd = smooth(-.050, -.105, y) * smooth(ez + .030, ez + .066, z); t[:, 0] += (fw * np.where(x > PART, .60, .85) * (1 - SWEEP[0]) + sd * np.where(x > PART, .62, .85) * (1 - .82 * smooth(-.075, -.108, y)) * SWEEP[0]) * np.tanh((x - PART) / .030); sw = smooth(ez + .080, ez + .028, z) * smooth(-.128, -.108, y)
    t = t * (1 - sw)[:, None] + np.c_[.10 * np.sign(x) * smooth(.06, .02, abs(x)) * 0, .24 * smooth(.02, -.03, y) + .0 * o_, -o_] * sw[:, None]
    q = np.c_[(y - EAR[0]) / ERY, (z - EAR[1]) / ERZ]; rr = np.hypot(*q.T).clip(.2); tg = np.c_[0 * o_, q[:, 1] / rr, -q[:, 0] / rr] + np.c_[0 * o_, q / rr[:, None]] * .75 * smooth(1.35, 1., rr)[:, None]; w = smooth(2.0, 1.2, rr) * (abs(x) > .045) * smooth(-.9, -.2, q[:, 0]) * smooth(-1.15, -.45, q[:, 1]) * .8; t = unit(t) * (1 - w)[:, None] + tg * w[:, None]
    t = unit(t - n * (t * n).sum(1, keepdims=True)); b = np.cross(n, t); return t * np.cos(turn)[:, None] + b * np.sin(turn)[:, None]
def walk(K, P, ez, turn, steps=44, ds=.003, sign=1.):   # along the skin with the flow
    x, n, _ = K.at(P); G = [x]
    for k in range(steps): x, n, _ = K.at(x + flow(x, n, ez, turn + .30 * low(x, 5, .10)) * ds * sign); G.append(x)
    return np.stack(G, 1)
def drape(S1, G, gap=.0022):   # hair that crosses the top of an ear lies on it, not in it
    if not hasattr(S1, "rim"): e = S1.V[S1.earT.query(S1.V)[0] < .0025]; S1.rim = (HR.cKDTree(e[:, 1:]), abs(e[:, 0]))
    q = G.reshape(-1, 3).copy(); m = np.nonzero((abs(q[:, 0]) > .045) & (abs(q[:, 1] + .0535) < .034) & (abs(q[:, 2] - 1.7014) < .042))[0]
    if len(m): d, i = S1.rim[0].query(q[m][:, 1:], k=24); need = (S1.rim[1][i] + gap - np.maximum(d - .0015, 0) * 1.6).max(1); a = abs(q[m, 0]); q[m, 0] = np.sign(q[m, 0]) * (a + np.maximum(need - a, 0) * smooth(1.6884, 1.6974, q[m, 2]) * smooth(-.034, -.047, q[m, 1]))      # further back it tucks in behind
    return q.reshape(G.shape)
def soft(Q, n=3):
    for _ in range(n): Q[:, 1:-1] = (Q[:, :-2] + 2 * Q[:, 1:-1] + Q[:, 2:]) / 4
    return Q
def thin(P, gap, n):   # keep points at least gap apart
    keep = []; cell = {}
    for i, (p, g) in enumerate(zip(P, gap)):
        k = tuple((p // .012).astype(int)); near = [j for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for j in cell.get((k[0] + a, k[1] + b, k[2] + c), ())]
        if all(((P[j] - p) ** 2).sum() > g * g for j in near): keep.append(i); cell.setdefault(k, []).append(i)
        if len(keep) >= n: break
    return np.array(keep)
def inside(P):   # the same distance, but measured square to the hairline where that runs steeply down the temples
    d, az, _ = hairline(P); return d / np.hypot(1, .9 * np.interp(az, AZ, np.gradient(np.array(EL, float), np.array(AZ, float)))), az
SIDE_UP = .0052      # the hair stands this much fuller from the temples to the tops of the ears (m)
def height(P, ez):   # how full the hair is at a place (m): most on top, less over the temples and at the nape, falling to the skin in front of the hairline
    x, y, z = P.reshape(-1, 3).T; d, az, _ = hairline(P.reshape(-1, 3)); lf = smooth(0, .03, x); x = abs(x); top = smooth(ez + .030, ez + .085, z)
    h = .0084 + .0104 * top + .0052 * top * smooth(.050, .0, abs(P.reshape(-1, 3)[:, 0] - .010)) + .0060 * top * smooth(.052, .010, x) * np.exp(-((y + .072) / .040) ** 2) - .0058 * smooth(.038, .062, x) * smooth(ez + .055, ez + .080, z) + .0030 * smooth(ez + .075, ez + .045, z) * smooth(ez - .030, ez + .005, z) * smooth(-.09, -.05, y) - .0020 * smooth(ez - .02, ez - .06, z); h = h + SIDE_UP * (1 - .85 * lf) * smooth(.030, .058, x) * smooth(ez - .020, ez + .004, z) * smooth(ez + .100, ez + .062, z) * smooth(-.112, -.086, y) * smooth(.060, .020, y); h = h - .0046 * smooth(.034, .060, x) * smooth(ez + .024, ez + .062, z) * smooth(-.075, -.030, y) + .0034 * top * smooth(.040, .0, x) * smooth(-.090, -.040, y); h = h + .0050 * smooth(ez + .062, ez + .092, z) * np.exp(-((y - .002) / .040) ** 2) * smooth(.062, .030, x) - .0030 * smooth(.040, .062, y) * smooth(ez + .040, ez + .064, z) * smooth(ez + .100, ez + .084, z); k = smooth(-7, 14, d) * .72 + .28 * smooth(-12, 2, d); return .0022 + (h - .0022) * k
def ends(G, ez, r):   # where along its walk each lock stops: some just before, some just over the hairline in front, at the ears on the sides, uneven at the nape
    m, k = G.shape[:2]; d, az, _ = hairline(G.reshape(-1, 3)); d, az = d.reshape(m, k), az.reshape(m, k); y, z = G[..., 1], G[..., 2]; s = np.arange(k)[None] * .003; s1 = (.106 + .026 * r.normal(0, 1, m).clip(-1.6, 1.4))[:, None]
    over = np.where(r.random(m) < .42, np.minimum(r.exponential(2.6, m), 9.), -11. * r.random(m) ** 1.4)[:, None]; stop = s > s1; stop |= (az < 58) & (d < -over - 5 * smooth(-.2, .8, low(G[:, 10], 41, .011))[:, None] * (r.random((m, 1)) < .5)); stop |= (az >= 58) & (y < -.066) & (d < -2.4) & (z > ez + .004); stop |= (y < -.0665) & (z < ez + .017 - .024 * r.random((m, 1))); stop |= (y >= -.0665) & (y < -.030) & (z < ez - .003 - .024 * r.random((m, 1)))
    stop |= (y >= -.030) & (z < ez - .040 - (.030 * r.random(m) + .062 * smooth(-.35, .75, low(G[:, 20], 77, .013)) * r.random(m) ** .3)[:, None]) ; e = np.where(stop.any(1), stop.argmax(1), k - 1); return e * .003
def grow_locks(S1, K, C, ez, r, L=None):   # guides on the skin: path, length, wave, height
    m = len(C); G = walk(K, C, ez, r.normal(0, .09, m) + .34 * low(C, 61, .060)); e = ends(G, ez, r) if L is None else np.minimum(ends(G, ez, r), L); return G, e
def bundle(S1, K, G, e, ez, r, each, spread, pts, lay=None, wave=1., wide=None, short=.42, converge=.72):
    """cards along each guide: side by side at the root, drawn together towards the tip, every one of its own length and height"""
    m = len(G); i = np.repeat(np.arange(m), each); n = len(i); lay = r.random(m) if lay is None else lay; Lk = e[i] * (1 - short * r.random(n) ** 1.7); top = smooth(ez + .02, ez + .08, G[i, 0, 2]); st = r.uniform(0, .14, n) * e[i] * (r.random(n) < .6); u = np.linspace(0, 1, pts)[None]; s = st[:, None] + (Lk - st)[:, None] * u; full = (G.shape[1] - 1) * .003; Q = along(G[i], s / full)
    t = unit(np.gradient(Q, axis=1)); nn = K.at(Q)[1]; b = unit(np.cross(nn, t)); f = s / e[i][:, None].clip(.01); a0 = r.uniform(-1, 1, n) * spread; nape = smooth(ez - .020, ez - .050, along(G, np.full((m, 1), 0.) + (e / full)[:, None])[:, 0, 2]) * smooth(-.04, -.01, G[:, 0, 1]); converge = (converge + (.52 - converge) * nape[i])[:, None]; ph = 3.1 * low(G[:, 0], 9, .075) + r.normal(0, .30, m); side_ = smooth(ez + .066, ez + .016, along(G, (e / full * .5)[:, None])[:, 0, 2]); wl = r.uniform(.046, .070, m) * (1 - .26 * side_); A = r.uniform(.0024, .0070, m) * wave * (1 + .55 * side_)
    w = A[i][:, None] * smooth(.006, .050, s) * (1 + (.7 + .5 * nape[i][:, None]) * smooth(.6, 1, f)); arg = 6.283 * s / wl[i][:, None] + (ph[i] + r.normal(0, .22, n))[:, None]; Q = Q + b * (a0[:, None] * (1 - converge * smooth(.05, 1, f)) + w * (np.sin(arg) - np.sin(arg[:, :1])) + (r.normal(0, .0011, n)[:, None] * f ** 2))[..., None]
    P, N, _ = K.at(Q); d = hairline(P.reshape(-1, 3))[0].reshape(P.shape[:2]); H = height(P, ez).reshape(P.shape[:2]) * (1 - .20 * smooth(.80, .97, unit(P - HC) @ WHORL)); la = (.30 + .82 * lay[i] + r.normal(0, .09, n)).clip(.18, 1.25 - .30 * top)[:, None]; own = s - st[:, None]; h = H * la * (1 - np.exp(-(own + .0012) / (.0065 + .0050 * la))) + (.30 - .16 * top[:, None]) * w * np.cos(arg * .9 + 1) * smooth(.012, .03, own); h = h * (1 - .30 * smooth(.6, 1., u)); h = np.maximum(h, .0009 * np.minimum(1, own / .006)); h = h + (nape[i] * r.random(m)[i])[:, None] * .0085 * smooth(.62, 1., f) ** 1.3; h[:, 0] = -.0008
    Q = P + N * h[..., None]; Q = drape(S1, Q)
    for _ in range(3): Q[:, 1:-1] = (Q[:, :-2] + 2 * Q[:, 1:-1] + Q[:, 2:]) / 4
    return Q, i, la[:, 0], h, d
def forehead(S1, ez):   # y of the forehead seen from the front
    from scipy.interpolate import LinearNDInterpolator
    k = (S1.V[:, 2] > ez + .004) & (S1.N[:, 1] < -.05) & (S1.V[:, 1] < -.05); return LinearNDInterpolator(S1.V[k][:, [0, 2]], S1.V[k][:, 1])
def bangs(S1, K, ez, r):
    """the hand-placed locks: each leaves the top hair two fingers behind the hairline, comes over the edge and lies down on the forehead. Guides (m, k, 3), hairs per lock"""
    from scipy.interpolate import CubicSpline
    Y = forehead(S1, ez); mid = K.at(np.array([[0, -.150, z_] for z_ in np.linspace(ez + .04, ez + .11, 80)]))[0]; zh = np.interp(0, hairline(mid)[0], mid[:, 2]); zb = ez + .0137; U = IPD / 1000; out, cnt = [], []; BANG.update(top=zh, brow=zb)
    for q, n, dep, side, _, _ in BANGS:
        q = np.array(q, float); q[:, 1] -= .15 * np.linspace(0, 1, len(q)) * (abs(q[0, 0] - .25) > .2); x = q[:, 0] * U * .965; z = zh - (BH - q[:, 1]) / (BH - BB) * (zh - zb); y = Y(x, z); y = np.where(np.isnan(y), -.11, y); F = K.at(np.c_[x, y, z])[0]
        B = walk(K, F[:1], ez, np.zeros(1), steps=20, sign=-1.)[0][::-1]; B = B[-max(3, round(dep / 3)) - 1:]; k = len(B); v = np.linspace(1, 0, k)[:, None]; B = B + (F[0] - B[-1]); B[:, 0] += side / 1000 * v[:, 0] ** 1.2; d0 = unit(F[1] - F[0]); B[-3:-1] = B[-3:-1] * .6 + .4 * (F[0] - d0 * np.array([[.006], [.003]])); T = np.r_[B[:-1:3], F]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; c = CubicSpline(s, T)(np.linspace(0, s[-1], 45)); c = K.at(c)[0]; out.append(c); cnt.append((n, s[-1], s[-1] - np.linalg.norm(np.diff(F, axis=0), axis=1).sum()))
    return np.array(out), cnt
BANG_STATE = {'bit_generator': 'PCG64', 'state': {'state': 324522202540849029059765199066998405607, 'inc': 18438579778062455872196599375400725907}, 'has_uint32': 1, 'uinteger': 4214325413}      # the dice of the bangs, so that they stay as they are whatever changes around them
BANG = {}
def bang_cards(K, G, cnt, r, pts=27):
    """thin strands, hair by hair: strips of four and of two hairs, only the fullest locks have a denser strip in the middle"""
    Q, W, U_, D_ = [], [], [], []
    for g, (n, L, L0), (way_, _, dep, _, A, wl) in zip(G, cnt, BANGS):      # every lock is made of a few small ones, each with its own way, curl and length; the hairs of a small one leave the skin together and meet in one point
        m = 1 if n < 8 or n % 1 > 0 else int(np.clip(round(n / (4.6 if way_[0][0] > .4 else 8)), 2, 8 if way_[0][0] > .4 else 3)); sp = .00062 * n ** .62; ph = r.uniform(0, 6.3); lift = r.uniform(.75, 1.25) * (.55 + .45 * smooth(6, 26, dep)); at = (np.linspace(-1, 1, m) + r.normal(0, .22, m)) * sp * 1.25 if m > 1 else np.zeros(1); r.shuffle(at)
        for j in range(m):
            en0 = 1 - (0 if j == 0 else (L - L0) / L * r.uniform(.05, .62)); ph_ = ph + r.normal(0, .9); wl_ = wl * r.uniform(.78, 1.35); am = A / 1000 * r.uniform(.5, 1.5); lean = r.normal(0, .0042 if way_[0][0] > .4 else .0022) if m > 1 else r.normal(0, .0012); bow = r.normal(0, .0022); up = lift * r.uniform(.85, 1.2); kinds = [7] * max(1, round(n * .75)) if n < 4 else [3] + [6] * int(r.integers(1, 3)) + [7] * int(r.integers(1, 3))
            for i_, k in enumerate(kinds):
                en = en0 * (1 if i_ == 0 else 1 - (L - L0) / L * r.uniform(0, .30) ** 1.2); u = np.linspace(r.uniform(0, .08), en, pts); c = along(g[None], u[None])[0]; t = unit(np.gradient(c, axis=0)); p, N, _ = K.at(c); b = unit(np.cross(N, t)); s = u * L; f = ((s - L0) / (L - L0)).clip(0, 1); a = r.uniform(-1, 1) * .0011 * (i_ > 0)
                wv = smooth(L0 * .5, L0 + .012, s); q = 6.283 * s * 1000 / wl_ + ph_ + (r.normal(0, .22) if i_ else 0); own = 1 + (.35 * r.normal() if i_ else 0)
                p = p + b * (at[j] * (1 - .35 * f) + lean * f ** 1.4 + bow * np.sin(np.pi * f) + a * (1 - .9 * f) + am * own * np.sin(q) * wv)[:, None]; p, N, _ = K.at(p); deep = smooth(30, 44, dep); h = (.0074 + .0050 * deep) * up * np.sin(np.pi * .5 * np.minimum(1, s / (L0 + .001))) ** (1.9 if dep > 30 else 1.1) * (1 - .86 * f ** .7) + am * .55 * (1 + np.cos(q)) * wv + r.uniform(0, .0008) * np.minimum(1, s / .008) + .0005; h[0] = -.0008; Q.append(p + N * np.maximum(h, .0009 * (s > .003))[:, None]); W.append({3: .0030, 6: .0022, 7: .0013}[k] * r.uniform(.85, 1.2)); U_.append(k); D_.append(.62 if n % 1 > 0 else 1.)
    for i in range(16):      # between the locks, and across them: single, very fine hairs, each on a way of its own from one lock towards its neighbour
        order = np.argsort(G[:, 20, 0]); a_ = r.integers(0, len(order) - 1); g0, g1 = G[order[a_]], G[order[a_ + 1]]; L = cnt[order[a_]][1]; L0 = cnt[order[a_]][2]; m0, m1 = r.uniform(-.2, 1.2, 2); u = np.linspace(r.uniform(0, .15), r.uniform(.62, .98), pts); w_ = (m0 + (m1 - m0) * u ** 1.3)[:, None]; c = along(g0[None], u[None])[0] * (1 - w_) + along(g1[None], u[None])[0] * w_; p, N, _ = K.at(c); t = unit(np.gradient(p, axis=0)); b = unit(np.cross(N, t)); s = u * L; f = ((s - L0) / (L - L0)).clip(0, 1); q = 6.283 * s / r.uniform(.026, .060) + r.uniform(0, 6.3); wv = smooth(L0 * .5, L0 + .012, s)
        p, N, _ = K.at(p + b * (r.uniform(.0003, .0014) * np.sin(q) * wv + r.normal(0, .0040) * f ** 1.6)[:, None]); h = .0090 * np.sin(np.pi * .5 * np.minimum(1, s / (L0 + .001))) ** 1.3 * (1 - .84 * f ** .7) + r.uniform(0, .0016) + .0005; h[0] = -.0008; Q.append(p + N * np.maximum(h, .0009 * (s > .003))[:, None]); W.append(.0013 * r.uniform(.8, 1.2)); U_.append(7); D_.append(r.uniform(.8, 1.2))
    return soft(np.array(Q), 4), np.array(W), np.array(U_), np.array(D_)
def neck_locks(S1, K, ez, r, pts=34):   # a few longer waves behind each ear, hanging free down the neck; and some tucked over the ears
    from scipy.interpolate import CubicSpline
    e = ez * 1000; Q, W, U_ = [], [], []
    for sg in (1, -1):
        for j in ((0, 2, 3, 5) if sg > 0 else (1, 3)):      # clear of the neck, so that they show beside the jaw from the front; no two of one length
            a = (j + r.uniform(-.3, .3)) / 5; y0 = -30 + 44 * a; dn = [100, 74, 90, 64, 82, 70][j] - (0 if sg < 0 else 7) + r.uniform(-4, 4); o_ = r.uniform(9, 19); T = np.array([[62, y0, e + 26 - 10 * a], [75, y0 + 4, e + 6 - 6 * a], [77 - 5 * a, y0 + 9, e - 18], [75 - 7 * a + r.uniform(-1, 1), y0 + 8, e - 38], [70 - 8 * a, y0 + 6 + r.uniform(-4, 4), e - 38 - .45 * (dn - 38)], [71 - 9 * a, y0 + 2 + r.uniform(-5, 5), e - 38 - .80 * (dn - 38)], [73 - 9 * a + o_, y0 + r.uniform(-7, 5), e - dn]], float)
            T = T * [sg, 1, 1] / 1000
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; f = CubicSpline(s, T); wl, ph, A = r.uniform(.026, .036), r.uniform(0, 6.3), r.uniform(.0030, .0052)
            for k in [2, 3, 6, 6, 6, 6, 6, 6, 7, 7, 7, 7, 7, 7]:
                L = s[-1] * (1 - .30 * r.random() ** 1.2); u = np.linspace(0, L, pts); c = f(u); t = unit(np.gradient(c, axis=0)); o = unit(c - [0, -.035, ez - .02]); o[:, 2] *= .2; b = unit(np.cross(t, o)); o = np.cross(b, t); w = smooth(.015, .05, u) * A; p2 = ph + r.normal(0, .3); v = 1 - .45 * smooth(.3 * s[-1], s[-1], u)
                Q.append(c + b * (r.normal(0, .0078) * v + w * np.sin(6.283 * u / wl + p2))[:, None] + o * (r.uniform(-.005, .005) * v + 1.15 * w * np.cos(6.283 * u / wl + p2))[:, None]); W.append({0: .0050, 1: .0050, 2: .0044, 3: .0032, 6: .0022, 7: .0014}[k]); U_.append(k)
    Q = np.array(Q); P, N, h = K.at(Q); g = np.linspace(0, 1, pts)[None]; lim = .030 + (.0290 - .030) * smooth(.42, .78, g); h2 = np.maximum(h, .0016); h2 = np.where(h2 > lim, lim - .0015 * np.exp(-(h2 - lim) / .004), h2); h2[:, 0] = -.0008; Q = P + N * h2[..., None]; return soft(drape(S1, Q)), np.array(W), np.array(U_)
def ear_locks(S1, K, ez, r, pts=34):   # wavy locks that fall from the side across the upper third of the ear, in open curves towards the back
    from scipy.interpolate import CubicSpline
    e = ez * 1000; Q, W, U_ = [], [], []
    for sg in (1, -1):
        for j in range(8):
            a = j / 7; y0 = -77 + 33 * a + r.uniform(-2, 2); z1 = (-40 - 14 * r.random()) if sg < 0 else (-16 - 24 * r.random()); T = np.array([[66, y0 - 2, e + 34 + 6 * a], [68, y0, e + 20 + 4 * a], [72, y0 + 5, e - 2 + 3 * a], [77, y0 + 14, e - 8 + .62 * z1 + 2 * a], [77, y0 + 25 + r.uniform(-2, 4), e - 8 + z1 + r.uniform(-1, 4)]], float) * [sg, 1, 1] / 1000; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; f = CubicSpline(s, T); wl, ph, A = r.uniform(.028, .042), r.uniform(0, 6.3), r.uniform(.0026, .0046)
            for k in [6, 6, 6, 6, 6, 7, 7, 7, 7]:
                L = s[-1] * (1 - .24 * r.random() ** 1.5); u = np.linspace(0, L, pts); c = f(u); t = unit(np.gradient(c, axis=0)); o = np.array([sg, 0, .15]); b = unit(np.cross(t, o)); w = smooth(.010, .040, u) * A; v = 1 - .55 * smooth(.2 * s[-1], s[-1], u); Q.append(c + b * (r.normal(0, .0027) * v + w * np.sin(6.283 * u / wl + ph + r.normal(0, .3)))[:, None]); W.append({2: .0038, 3: .0028, 6: .0021, 7: .0013}[k]); U_.append(k)
    Q = np.array(Q); P, N, h = K.at(Q); h2 = np.clip(h, .0030, .0140) * smooth(0, .25, np.linspace(0, 1, pts))[None]; h2[:, 0] = -.0008; Q = drape(S1, P + N * h2[..., None], .0014); q = Q.reshape(-1, 3); d, i = S1.rim[0].query(q[:, 1:], k=24); need = (S1.rim[1][i] + .0018 - np.maximum(d - .0015, 0) * 1.6).max(1); a = abs(q[:, 0]); f_ = np.tile(smooth(.18, .40, np.linspace(0, 1, pts)), len(Q)); q[:, 0] = np.sign(q[:, 0]) * (a + np.maximum(need - a, 0) * f_); return soft(q.reshape(Q.shape), 2), np.array(W), np.array(U_)      # they lie on the ear all the way
def back_locks(K, ez, r):
    """long wavy locks from the crown down over the ears, the back of the head and the nape, no two alike: they go on from where the traced ones end, so that it is a mop from every side and not a crop"""
    out = []
    for j, (sa, a0, zend) in enumerate(BACK):      # azimuth (degrees, 0 = face, his left positive), how far from the crown it starts (radians), height of its tip (mm from the eye line)
        w = np.radians(sa); e1 = unit(np.array([0, -1., 0]) + WHORL * WHORL[1]); e2 = np.cross(e1, WHORL) * -1; d = unit(e1 * np.cos(w) + e2 * np.sin(w)); p = HC + (WHORL * np.cos(abs(a0)) + d * np.sin(abs(a0))) * .1; pre = np.zeros((0, 3))
        if a0 < 0: g = np.linspace(a0, .16, 6)[:, None]; pre = K.at(HC + (WHORL * np.cos(g) + d * np.sin(g) + np.cross(WHORL, d) * r.uniform(-.16, .16) * np.cos(g * 3)) * .1)[0]; p = pre[-1]; pre = pre[:-1]      # some cross the crown itself: no hole there
        G = np.r_[pre, walk(K, p[None], ez, r.normal(0, .16, 1), steps=78)[0][::4]]
        z = (G[:, 2] - ez) * 1000; dl = hairline(G)[0]; e = np.nonzero((z < zend) | (dl < 13) & (G[:, 1] < -.075) | (np.arange(len(G)) > (9.5 if abs(sa) < 61 else 11 if a0 < 0 else 14)))[0]; G = G[:max(e[0] + 1, 6)]; m = len(G); v = np.linspace(0, 1, m); N = K.at(G)[1]; hi = r.uniform(.008, .015); h = np.interp(v, [0, .15, .6, 1], [-.0008, hi * .7, hi, hi * r.uniform(.6, 1.1)]); T = G + N * h[:, None]
        low_ = np.nonzero(T[:, 2] < ez - .012)[0]
        if len(low_) > 1:      # below the ears it falls free instead of following the hollow of the neck, and turns out a little at the tip
            i = low_[0]; q = T[i]; k = m - i; dz = T[i:, 2] - q[2]; o = unit(q * [1, 1, 0] - [0, -.045, 0]); g = np.linspace(0, 1, k)[:, None]; T[i:, :2] = (T[i:, :2] * .55 + q[None, :2] * .45) + o[None, :2] * (.003 * g + r.uniform(-.002, .016) * g ** 2.2)
        T[1:] += soft((np.cumsum(r.normal(0, .0021, (m - 1, 3)), 0) * np.linspace(.2, 1, m - 1)[:, None])[None], 5)[0]; out.append(("c%d" % j, int(r.integers(7, 11)), ((T - [0, 0, ez]) * 1000).tolist(), []))
    return out
def traced(S1, K, ez, r, locks, pts=27):
    """the locks of LOCKS and their copies further back, hair by hair: strips of a few hairs, drawn together and apart along the way, every one of its own length and curl; thinner towards the outline"""
    from scipy.interpolate import CubicSpline
    Q, W, U_, S_, O_ = [], [], [], [], []
    for name, n0, path, more in locks:
        if n0 == 0: continue
        if name[0] == "a" and name not in ("a1", "a9", "a10"): n0 = max(2, round(n0 * .55)); more = [(a_, b_, max(2, round(c_ * .50))) for a_, b_, c_ in more]
        cut_ = {"a2": .82, "a3": .70, "a4": .60, "a5": .92, "a6": .85, "a8": .70, "a14": .80, "n1": .74, "n2": .66, "n3": .60, "b7": .74, "b8": .70, "b9": .78}.get(name, 1.)      # open curls on his right: sky between them
        T0 = np.array(path, float); T0[:, 0] = np.where(T0[:, 0] < -86, -86 + (T0[:, 0] + 86) * .72, T0[:, 0]) if name[0] == 'a' else np.where(T0[:, 0] > 76, 76 + (T0[:, 0] - 76) * .45, T0[:, 0]); T0 = T0 / 1000 + [0, 0, ez]; p0, N0, h0 = K.at(T0)
        if name[0] in "ab":      # they rise at the crown and come forward and down to the side in one movement, instead of lying across the top
            xx = p0[:, 0] * 1000; w_ = smooth(-74, -8, xx) if name[0] == "a" else smooth(76, 34, xx); back_ = np.minimum(.062 * w_, np.maximum(.004 - p0[:, 1], 0)); q_ = K.at(p0 + np.c_[0 * back_, back_, .5 * back_])[0]; q_, N0, _ = K.at(q_); p0 = q_; T0 = q_ + N0 * h0[:, None] * (1 - .35 * w_)[:, None]
        T0[:, 0] += 0 * np.sin(np.pi * np.linspace(0, 1, len(T0)))      # a little more sky inside the loops
        for dy, ln, n in [(0, 1., n0)] + more:
            T = T0.copy(); m = len(T)
            if dy:      # the same way over the skull further back, as high above it as the first one, but bent in its own way
                p, N, _ = K.at(K.at(p0 + [0, dy / 1000, 0])[0]); h = h0 * (r.uniform(.60, 1.05) if abs(dy) > 9 else r.uniform(.85, 1.10)); jit = soft((np.cumsum(r.normal(0, .0025, (m, 3)), 0) * np.linspace(.2, 1, m)[:, None])[None], 6)[0]; T = p + N * np.maximum(h, .002)[:, None] + jit; T[:, 2] -= .30 * np.maximum(h - .012, 0); T = soft(T[None], 1)[0]
            if name[0] in "ab":      # loose ends hang a little more to the ground than in the tilted head
                hh = K.at(T)[2]; free = np.nonzero(hh < .013)[0]; j = min(free.max() if len(free) else 0, m - 2); a = np.radians(13.) if T[-1, 0] < 0 else np.radians(5.); d = (T[j:] - T[j]) * 1.12; T[j:, 1] = T[j, 1] + d[:, 1]; T[j:, 0], T[j:, 2] = T[j, 0] + d[:, 0] * np.cos(a) - d[:, 2] * np.sin(a), T[j, 2] + d[:, 0] * np.sin(a) + d[:, 2] * np.cos(a)
            if name[0] == 'c': pass
            elif name[0] != "n": q0, n1, h1 = K.at(T[:1]); b0 = walk(K, q0, ez, np.zeros(1), steps=8, sign=-1.)[0][[7, 3]]; b0[1] += n1[0] * max(h1[0], .003) * .5; T[0] = q0[0] + n1[0] * max(h1[0], .005); T = np.r_[b0, T]
            else: q0, n1, _ = K.at(T[:1] + [0, .004, .016]); T = np.r_[q0, T]
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; f = CubicSpline(s, T); L = s[-1] * ln * cut_ * (1 if not dy else r.uniform(.72, 1.08)); one = n < 4; sp = (.0018 if name[0] == 'c' else .0014) * n ** .62 * (1.25 if dy else 1.); ph, wl = r.uniform(0, 6.3), r.uniform(.034, .050); amp = r.uniform(.0010, .0026) * (0 if one and not dy else 1)
            if name[0] == 'c': wl, amp = r.uniform(.040, .060), r.uniform(.0024, .0042)
            kinds = [7] * n if one else [2] * (n // 3) + [3] * (n // 3) + [6] * round(n * .45) + [7] * round(n * .45) if name[0] == 'c' else [2] * (0 if name[0] == 'n' else n // 5) + [3] * (n // 6) + [6] * round(n * .70) + [7] * round(n * .75)
            for j, k in enumerate(kinds):
                en = min(1., 1 - ((.42 if name[0] == 'c' else .52 if name[0] == 'n' else .30) * r.random() ** 1.3 if j else 0)); u0, u1 = L * r.uniform(0, .10), min(L * en, s[-1]); u = u0 + (u1 - u0) * (1 - (1 - np.linspace(0, 1, pts)) ** (1.15 if name[0] == 'c' else 1.55)); c = f(u); c = soft(c[None], 2)[0]; t = unit(np.gradient(c, axis=0)); o = unit(c - HC); b = unit(np.cross(t, o)); v = u / s[-1]; a = r.normal(0, 1, 2) * sp; fine = k >= 6; w = smooth(.25, 1, v); gather = 1 - .45 * smooth(.35, .75, v) + .5 * smooth(.8, 1, v) * fine
                c = c + b * (a[0] * gather * (.7 if name[0] == 'n' else 1.) + r.normal(0, (.0052 if fine else .0020) * (1.9 if name[0] == 'n' else 1.)) * w ** 1.6)[:, None] + o * (a[1] * .55 * smooth(0, .2, v) * gather + r.normal(0, .0036 if fine else .0015) * w ** 1.6)[:, None]; q_ = 6.283 * u / wl + ph + r.normal(0, .5); c = c + (b * np.sin(q_)[:, None] + o * np.cos(q_)[:, None] * .8) * (amp * r.uniform(.6, 1.4) * smooth(.15, .6, v))[:, None]
                Q.append(c); W.append({2: .0042, 3: .0034, 6: .0024, 7: .0014}[k] * r.uniform(.8, 1.2)); U_.append(k); S_.append(r.uniform(.72, 1.05) * np.linspace(.85, 1.10, pts))
    Q = np.array(Q); P, N, h = K.at(Q); h = np.where((locks[0][0][0] == 'c') & (P[..., 2] > ez - .010) & (h > .013), .013 + .004 * np.tanh((h - .013) / .008), h); h2 = np.maximum(h, .0022 * np.minimum(1, np.arange(pts) / 3)[None]); h2[:, 0] = -.0008; Q = soft(P + N * h2[..., None], 1); h2 = K.at(Q)[2]; Q = drape(S1, Q); Q[..., 0] = np.where(Q[..., 0] > .086, .086 + (Q[..., 0] - .086) * .30, Q[..., 0]); return Q, np.array(W), np.array(U_), np.array(S_), smooth(.010, .022, h2)      # his left side stays close to the head
# loose wavy locks over the top hair: direction from the crown (degrees, 0 = face, his left positive), how far from it they start (radians), length, how far they stand off the hair (mm)
MOP = [(-24, .42, 92, 9), (-36, .66, 88, 12), (-45, .48, 112, 11), (-52, .80, 82, 14), (-58, .55, 118, 9), (-66, .86, 84, 11), (-76, .62, 112, 8), (-88, .70, 104, 8), (-97, .95, 76, 9), (-108, .62, 104, 9), (-124, .72, 96, 8), (-146, .55, 104, 7),
       (22, .50, 88, 8), (37, .70, 86, 10), (50, .52, 110, 9), (60, .74, 92, 4), (74, .90, 84, 5), (88, .72, 100, 4), (101, .88, 86, 3), (122, .62, 98, 7), (148, .70, 96, 7), (-70, .50, 134, 10), (-82, .56, 130, 9), (-91, .70, 118, 10), (-104, .48, 132, 8), (66, .50, 130, 7), (79, .58, 128, 7), (93, .66, 120, 6), (106, .50, 130, 6), (-8, .30, 84, 8), (9, .55, 70, 9), (172, .30, 104, 7), (-168, .45, 100, 7),
       (-62, .44, 152, 13), (-71, .60, 146, 14), (-79, .40, 160, 12), (-87, .56, 150, 13), (-95, .46, 154, 11), (-54, .62, 132, 14), (57, .42, 150, 11), (67, .62, 142, 12), (76, .44, 156, 10), (86, .58, 146, 10), (96, .48, 150, 9), (-15, .52, 100, 12), (16, .48, 96, 12)]      # the last ones are long and wavy: from the top sideways over the upper ear
def mop_locks(K, ez, r, pts=20):
    """they lie on the rest, rise from it in long waves and end free, so that sky shows between them and the head"""
    Q, W, U_ = [], [], []
    for sa, a0, L, up in MOP:
        w = np.radians(sa); e1 = unit(np.array([0, -1., 0]) + WHORL * WHORL[1]); e2 = np.cross(e1, WHORL) * -1; d = unit(e1 * np.cos(w) + e2 * np.sin(w)); p = K.at((HC + (WHORL * np.cos(a0) + d * np.sin(a0)) * .1)[None])[0]
        G = walk(K, p, ez, r.normal(0, .13, 1), steps=56)[0]; z = G[:, 2] - ez; dl, az, _ = hairline(G); stop = np.nonzero((dl < 1) & (az < 70) | (z < (.004 - .012 * r.random() if abs(sa) < 60 or abs(sa) > 112 else -.008 - .022 * r.random() - .012 * (L > 140))) | (np.arange(57) * 3 > L))[0]; m = max(stop[0] if len(stop) else 56, 12); G = G[:m + 1]; Lm = m * .003
        curl_ = 50 < abs(sa) < 112; wl, ph, A = r.uniform(.027, .040) * (1.12 if L > 140 else .86 if curl_ else 1), r.uniform(0, 6.3), r.uniform(.0024, .0038) * (1.7 if curl_ else 1); tip = r.uniform(-.004, .008); kinds = [2] * int(r.integers(0, 2)) + [3] * int(r.integers(2, 4)) + [6] * int(r.integers(5, 8)) + [7] * int(r.integers(6, 10))
        for k in kinds:
            fine = k >= 6; u = np.linspace(r.uniform(0, .12), 1 - .34 * r.random() ** 1.4, pts); c = along(G[None], u[None])[0]; p, N, _ = K.at(c); hi = 1 - .72 * smooth(ez + .066, ez + .096, p[:, 2]); t = unit(np.gradient(p, axis=0)); b = unit(np.cross(N, t)); s = u * Lm; q = 6.283 * s / (wl * r.uniform(.95, 1.05)) + ph + r.normal(0, .30); on = smooth(.004, .030, s); a, o = r.normal(0, 1, 2); f = smooth(.55, 1, u)
            h = height(p, ez) * (1 - np.exp(-(s - s[0] + .0005) / (.006 + .030 * (1 - hi)))) * r.uniform(.80, 1.02) + up / 1000 * r.uniform(.60, 1.06) * hi * smooth(.02, .52, u) * (1 - .45 * f) + tip * hi * f ** 1.5 + A * .9 * np.cos(q) * on * hi + o * .0011 * on + r.normal(0, .0022 if fine else .0008) * f ** 1.5
            y = p + N * np.maximum(h, .0008 * (s > s[0] + .002))[:, None] + b * (a * .0024 * (1 - .35 * smooth(.2, .7, u)) + A * np.sin(q) * on * (.30 + .70 * hi) + r.normal(0, .0036 if fine else .0012) * f ** 1.6)[:, None]; y[0] = p[0] - N[0] * .0008; Q.append(y); W.append({2: .0040, 3: .0032, 6: .0023, 7: .0014}[k] * r.uniform(.8, 1.2)); U_.append(k)
    return soft(np.array(Q), 2), np.array(W), np.array(U_)
def flyaways(S1, K, ez, r, pts=16):   # single hairs that stand off the outline: short arcs on top, curls over the temples, most of them on his right
    Q, W, U_ = [], [], []; P, N = S1.sample(5000); d, az, el = hairline(P); sa = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - HC[1]))); z = P[:, 2] - ez; top = np.nonzero((z > .070) & (d > 2) & (unit(P - HC) @ WHORL < .80))[0]; right = np.nonzero((sa < -48) & (sa > -120) & (z > .005) & (z < .075) & (d > 3))[0]; left = np.nonzero((sa > 48) & (sa < 120) & (z > .015) & (z < .080) & (d > 3))[0]; back = np.nonzero((az > 120) & (d > 8))[0]; free = np.nonzero((sa < -62) & (sa > -100) & (z > .010) & (z < .060) & (d > 3))[0]
    for ids, n, rise, run in ((top, 54, (.002, .008), (.040, .080)), (right, 44, (.004, .026), (.030, .080)), (left, 34, (.004, .021), (.028, .078)), (free, 10, (.012, .030), (.034, .056)), (back, 40, (.002, .010), (.03, .06))):
        ids = ids[:n]; G = walk(K, P[ids], ez, r.normal(0, .18, len(ids)), steps=30); clump = r.uniform(0, 6.3, 9)
        for g in G:
            L = min(r.uniform(*run), .089); u = np.linspace(0, 1, pts); c = along(g[None], (u * L / .090)[None])[0]; p, N_, _ = K.at(c); t = unit(np.gradient(p, axis=0)); b = np.cross(N_, t); R_ = r.uniform(*rise) * r.uniform(.5, 1); w = r.uniform(.001, .0045); a = u * L / r.uniform(.0048, .0140) + clump[r.integers(9)]; hh = height(p, ez); h = hh * (1 - np.exp(-u * L / .008)) * r.uniform(.8, 1.15) + R_ * u ** 1.6; q = p + N_ * h[:, None] + b * (w * np.sin(a) * u)[:, None] + N_ * (w * .8 * np.cos(a) * u ** 1.2)[:, None]; q[:, 2] -= .25 * R_ * u ** 3; q[0] = p[0] - N_[0] * .0008; Q.append(q); W.append(r.choice([.0012, .0020])); U_.append(7 if W[-1] < .0015 else 6)
    Q = np.array(Q); dd, az, _ = hairline(Q.reshape(-1, 3)); ok = ~((dd < 0) & (az < 64)).reshape(Q.shape[:2]).any(1) & ~((Q[..., 1] < -.066) & (Q[..., 2] < ez - .030)).any(1); return soft(drape(S1, soft(Q, 5)))[ok], np.array(W)[ok], np.array(U_)[ok]
def cards(name, G, width, shade, uvcol, mat, root=None, tip=.30, wob=.22, tint=(1, 1, 1), face=None, ramp=.5):   # face: which way the flat side looks, when not straight away from the skull
    m, k = G.shape[:2]; s = np.linspace(0, 1, k); t = unit(np.gradient(G, axis=1)); n = unit(G - HC); sd = unit(np.cross(t, (n if face is None else face) + rng.normal(0, wob, (m, 1, 3)))); pr = np.interp(s, [0, .22, .75, 1], [.8, 1, .85, 0])[None].repeat(m, 0) + np.broadcast_to(tip, m)[:, None] * np.interp(s, [.75, 1], [0, 1])[None]
    if root is not None: pr = pr * (root[:, None] + (1 - root[:, None]) * smooth(0, ramp, s)[None])
    w = (np.broadcast_to(width, m)[:, None] * pr)[..., None] * .5; vs = np.stack([G - sd * w, G + sd * w], 2).reshape(-1, 3); i = np.arange(m * k * 2).reshape(m, k, 2); fs = np.stack([i[:, :-1, 0], i[:, :-1, 1], i[:, 1:, 1], i[:, 1:, 0]], -1).reshape(-1, 4)
    c = np.asarray(uvcol)[:, None] / 8; uu = np.stack([np.repeat(c + .006, k, 1), np.repeat(c + .119, k, 1)], 2); flip = rng.random(m) < .5; uu[flip] = uu[flip][..., ::-1]; vv = np.repeat(1 - np.linspace(.01, .99, k)[None, :, None], m, 0).repeat(2, 2) - (rng.integers(1, 9, m) * (np.asarray(uvcol) > 5))[:, None, None]; o = mesh_obj(name, vs, fs.tolist(), np.stack([uu, vv], -1).reshape(-1, 2))
    nn = np.cross(sd, t); nn *= np.sign((nn * n).sum(-1, keepdims=True)); N_ = unit(n * .85 + .32 * nn); o.data.normals_split_custom_set_from_vertices(np.repeat(N_, 2, 1).reshape(-1, 3).tolist())
    g = (shade if np.ndim(shade) == 2 else np.asarray(shade)[:, None] * np.linspace(.6, 1.1, k)[None])[..., None] * np.array(tint); ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[np.repeat(g, 2, 1).reshape(-1, 3), np.ones(m * k * 2)].clip(0, 1).astype(np.float32).ravel()); o.data.materials.append(mat); return o
def hair_materials(tmp):   # "longhair" makes the game light it strand by strand, like hers
    n = NT("rt_longhair_curl"); im = n.img(lock_texture(tmp / "lock.png")); c = n.mix(1., im.outputs[0], n("ShaderNodeVertexColor", layer_name="Col").outputs[0], "MULTIPLY"); a = n.math("GREATER_THAN", im.outputs[1], .34)
    card = n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Alpha": a, "Roughness": .7, "Specular IOR Level": .09})); n = NT("rt_hair"); fine = n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n("ShaderNodeVertexColor", layer_name="Col").outputs[0], "Roughness": .6, "Specular IOR Level": .09})); return card, fine
COVER = []; SHELL = [None]
def patches(K, ez, r, pts=13):
    """short locks over every place of the shell (haircaptop) that no lock lies on: centre lines, widths, strips"""
    T = np.concatenate([np.concatenate([q[:, 1:-1].reshape(-1, 3), ((q[:, 1:-1] + q[:, 2:]) / 2).reshape(-1, 3)]) for q, u in ((q[np.asarray(u) < 6], u) for q, u in COVER)]); q = SHELL[0]; p, N, h = K.at(q); hT = K.at(T)[2]; near = HR.cKDTree(T).query_ball_point(q, .0085); c = np.array([sum(1 for j in a if hT[j] > h[i] - .0004 and np.linalg.norm((T[j] - q[i]) - N[i] * ((T[j] - q[i]) @ N[i])) < .0050) for i, a in enumerate(near)]); bad = np.nonzero(c < 9)[0]; bad = bad[thin(q[bad], np.full(len(bad), .0034), 420)] if len(bad) else bad; print("## bare", int((c < 3).sum()), int((c < 1).sum()), len(q), len(bad))
    P = np.repeat(p[bad], 3, 0); n = len(P); hh = np.repeat(h[bad], 3) + r.uniform(.0012, .0045, n); s0 = walk(K, P + r.normal(0, .0016, P.shape), ez, r.normal(0, .12, n), steps=5, sign=-1.)[:, -1]; G = walk(K, s0, ez, r.normal(0, .12, n), steps=20); u = np.linspace(0, 1, pts); L = r.uniform(.030, .054, n); C = along(G, u[None] * L[:, None] / .060 * .999); p_, N_, _ = K.at(C); b = np.cross(N_, unit(np.gradient(p_, axis=1))); w = r.uniform(.0008, .0026, n)[:, None] * np.sin(u[None] * r.uniform(3, 6, n)[:, None] + r.uniform(0, 6.3, n)[:, None])
    H = hh[:, None] * np.interp(u, [0, .15, .75, 1], [.75, 1, 1, .85])[None]; return p_ + N_ * H[..., None] + b * w[..., None], r.uniform(.0045, .0068, n), r.choice([1, 2, 3], n, p=[.4, .4, .2])
def grow_hair(DV, DF, earT, ez, tmp):
    COVER.clear()
    r = np.random.default_rng(23); dens, _ = scalp_masks(DV, earT); dens = dens * smooth(.0015, .0050, earT.query(DV)[0]); S1 = HR.Surf(DV, DF, dens); S1.earT = earT; ids = np.nonzero((DV[:, 2] > ez - .16) & (earT.query(DV)[0] > .002))[0]; K = Skull(DV, S1.N, ids); card, fine = hair_materials(tmp); out = []; no = lambda G: hairline(G.reshape(-1, 3))[0].reshape(G.shape[:2])
    def clear(G):   # nothing starts under an ear, nothing in front of one, no loose strands on the cheek before the sideburn
        p = G[:, 0]; hid = (np.hypot((p[:, 1] - EAR[0]) / ERY, (p[:, 2] - EAR[1]) / ERZ) < 1.06) & (abs(p[:, 0]) > .050); e = np.hypot((G[..., 1] - EAR[0]) / ERY, (G[..., 2] - EAR[1]) / ERZ); return ~((abs(G[..., 0]) > .060) & (abs(G[..., 0]) < .093 - .013 * smooth(EAR[1] - .006, EAR[1] - .02, G[..., 2])) & (e < .98)).any(1) & ~hid & ~((abs(G[..., 0]) > .050) & (G[..., 1] < -.0825) & (G[..., 2] < ez + .012)).any(1)
    def put(name, Q, W, U_, sh, root, tip, k=None, face=None, ramp=.5):
        k = clear(Q) if k is None else k
        p_, N_n, h_ = K.at(Q[:, 1:]); Q = np.array(Q, float); Q[:, 1:] += N_n * (np.maximum(.0008 - h_, 0) * smooth(-.050, -.035, p_[..., 1]) * (p_[..., 2] < ez))[..., None]      # at the nape no hair dives under the skin and comes out again as a loose dash
        sg_ = np.diff(Q, axis=1); ln_ = np.linalg.norm(sg_, axis=2); ds_ = sg_ / ln_[..., None].clip(1e-6); ct = np.where((ln_[:, 1:] < .0004) | (ln_[:, :-1] < .0004), 1, (ds_[:, 1:] * ds_[:, :-1]).sum(2)); at_ear = (abs(Q[:, 1:-1, 0]) > .055) & (abs(Q[:, 1:-1, 1] + .0535) < .040) & (abs(Q[:, 1:-1, 2] - 1.7014) < .045); bent = ((ct < .72) & at_ear)[:, 1:].any(1); 
        for _ in range(16 if name in ("hairlong", "hairnape") else 0):      # long locks that turn a sharp corner on the ear are drawn out until they do not
            if not bent.any(): break
            Q[bent] = soft(Q[bent], 1); sg_ = np.diff(Q, axis=1); ds_ = sg_ / np.linalg.norm(sg_, axis=2)[..., None].clip(1e-6); bent = (((ds_[:, 1:] * ds_[:, :-1]).sum(2) < .80) & at_ear)[:, 1:].any(1)
        for _ in range(2):      # nowhere a strand that breaks at a corner: made round, and left out if that does not help
            sg_ = np.diff(Q, axis=1); ln_ = np.linalg.norm(sg_, axis=2); ds_ = sg_ / ln_[..., None].clip(1e-6); br_ = ((((ds_[:, 1:] * ds_[:, :-1]).sum(2) < .62) & (ln_[:, 1:] > .0006) & (ln_[:, :-1] > .0006))[:, 1:]).any(1)
            if _ == 0 and br_.any(): Q[br_] = soft(Q[br_], 2)
        print("## corners", name, int((br_ & k).sum())); k = k & ~br_
        if name in ("hair", "hairunder", "hairburn", "hairtemple", "hairbaby", "hairfine"): k = k & ~((earT.query(Q.reshape(-1, 3))[0].reshape(Q.shape[:2]) < .0018) & (Q[..., 1] > -.0690)).any(1)      # no dark crumbs on the ears
        print("## bent", name, int((bent & k).sum()), len(Q)); k = k & (~bent if name not in ("hairlong", "hairnape") else k)      # none that turns a sharp corner on the ear
        if name in ("hair", "hairunder"): sg_ = np.diff(Q, axis=1); ln_ = np.linalg.norm(sg_, axis=2); ds_ = sg_ / ln_[..., None].clip(1e-6); k = k & (np.linalg.norm(Q[:, -1] - Q[:, 0], axis=1) > .62 * ln_.sum(1)) & ((ds_[:, 2:] * ds_[:, 1:-1]).sum(2).min(1) > .45)      # none that rolls up on the crown
        if name in ("hair", "hairunder", "hairwisp", "hairpart", "hairloose", "hairbaby"):
            t_ = unit(np.diff(Q, axis=1)); d_, a_, _ = hairline(((Q[:, 1:] + Q[:, :-1]) / 2).reshape(-1, 3)); d_, a_ = d_.reshape(t_.shape[:2]), a_.reshape(t_.shape[:2]); k = k & ~((d_ < 1.0) & (a_ < 44) & ((t_[..., 2] > -.62) if name in ('hairbaby', 'hairwisp', 'hairunder') else (abs(t_[..., 0]) > np.where(abs(Q[:, 1:, 0]) > .030, .72, .55)))).any(1)
        if name in ("hair", "hairunder", "hairloose", "hairfine"):      # at the sides and behind nothing lies across the fall of the hair
            t_ = unit(np.diff(Q, axis=1)); M_ = (Q[:, 1:] + Q[:, :-1]) / 2; low_ = (M_[..., 2] < ez + .050) & ((abs(M_[..., 0]) > .055) | (M_[..., 1] > -.02)); k = k & ~(((abs(t_[..., 2]) < .50) & low_).mean(1) > .34)
        if name in ("hair", "hairunder", "hairpart", "hairloose"):
            d_, a_, _ = hairline(Q.reshape(-1, 3)); d_, a_ = d_.reshape(Q.shape[:2]), a_.reshape(Q.shape[:2]); rf = np.random.default_rng(91); q_ = rf.random(len(Q)); di_ = inside(Q.reshape(-1, 3))[0].reshape(Q.shape[:2]); fr = ((d_ < 2.0 + 3.5 * q_[:, None]) & (a_ < 62)).any(1) | ((di_ < 1.0 + 3.0 * q_[:, None]) & (a_ >= 62) & (a_ < 92) & (Q[..., 2] > ez + .004)).any(1); U_ = np.where(fr, np.where(q_ < .4, 6, 7), U_); W = np.where(fr, np.where(q_ < .4, .0020, .0013), W)
        print("## put", name, len(Q), int(k.sum())); COVER.append((Q[k], np.asarray(U_)[k])); out.append(cards(name, Q[k], np.asarray(W)[k], sh[k], np.asarray(U_)[k], card, root=np.broadcast_to(root, len(Q))[k], tip=np.broadcast_to(tip, len(Q))[k], face=None if face is None else face[k], ramp=ramp))
    # short dense hair next to the scalp, all over: no skin shows on top
    P, N = S1.sample(3600); d = hairline(P)[0]; k = ((burn(P) < .2) | (d > 6)) & (r.random(len(P)) < np.where(d < 26, 1, .25)) & ~((P[:, 1] < -.066) & (P[:, 2] < ez - .004)) & (r.random(len(P)) < np.where(d < 15, 1, .55)); P = P[k]; X, _ = S1.sample(9000); d, az, _ = hairline(X); X4 = S1.sample(40000)[0]; X4 = X4[(X4[:, 0] > -.044) & (X4[:, 0] < .022) & (hairline(X4)[0] > .8) & (hairline(X4)[0] < 15) & (hairline(X4)[1] < 60)][:420]; P = np.r_[P, X4, X[(d > 2.5) & (d < 16) & (abs(X[:, 0] - PART) < .030)][:260], X[(d > .5) & (d < 16) & (az > 34) & (az < 72)][:520], X[(d > .3) & (d < 15) & (az > 44) & (az < 80) & (X[:, 2] > ez + .022)][-420:]]; n = len(P); G, e = grow_locks(S1, K, P, ez, r, r.uniform(.022, .040, n)); Q, i, la, h, d = bundle(S1, K, G, e.clip(.008), ez, r, 1, .0005, 5, lay=r.uniform(-.25, .12, n) + .38 * r.random(n) * smooth(ez + .06, ez + .10, G[:, 0, 2]), wave=.4, short=.1); near = smooth(9, 3, d[:, 0]); nap = (Q[:, -1, 2] < ez - .034) & (Q[:, 0, 1] > -.05); edge = (near > r.uniform(.15, .85, n)) | (d.min(1) < 1.5); fine_ = edge & (r.random(n) < .75) | nap & (r.random(n) < .55)
    U_ = np.where(fine_, r.choice([6, 6, 7], n), np.where(edge | nap, 3, r.choice([4, 4, 5], n))); put("hairunder", Q, np.array([0, 0, 0, .0030, .0058, .0058, .0022, .0013])[U_] * r.uniform(.8, 1.2, n), U_, .74 * r.uniform(.7, 1.2, n), .55, np.where(edge | nap, .85, .40))
    # the waves
    C, CN = S1.sample(12000); C = C[(burn(C) < .15) | (hairline(C)[0] > 5)]; C = C[thin(C, np.full(len(C), .0092) + .002 * smooth(0, .03, C[:, 1]), 3000)]; m = len(C); G, e = grow_locks(S1, K, C, ez, r); ok = e > .012; G, e = G[ok], e[ok]; m = len(G); each = np.where((C[ok][:, 1] > -.045) & (hairline(C[ok])[0] > 20), 2, 3); lay = r.random(m)
    Q, i, la, h, d = bundle(S1, K, G, e, ez, r, each, .0044, 12, lay=lay, wave=1.45); n = len(Q); g = lay[i]; dep = .50 + .50 * smooth(.0015, .0085, h); U_ = np.where(g > .30, r.choice([0, 1, 2, 3], n, p=[.24, .30, .30, .16]), r.choice([4, 5], n)); U_ = np.where(d[:, 0] < r.uniform(0, 4, n), 3, U_); tail = (Q[:, -1, 2] < ez - .030) & (r.random(n) < .75); U_ = np.where(tail, r.choice([2, 3, 6], n, p=[.25, .40, .35]), U_); rim = (d.min(1) < 2.5) & (abs(Q[:, -1, 1]) > .06); U_ = np.where(rim, r.choice([2, 3, 6, 7], n, p=[.20, .30, .30, .20]), U_); soft_ = np.where(rim | tail, .80, .34); wh = smooth(.86, .97, unit(Q[:, 0] - HC) @ WHORL); first = (Q, np.array([.0038, .0036, .0034, .0028, .0048, .0046, .0022, .0014])[U_] * r.uniform(.6, 1.35, n) * (.6 + .4 * smooth(.02, .05, e[i])), U_, dep * (np.exp(r.normal(-.14, .20, m))[i] * r.uniform(.8, 1.15, n) * (1 + .35 * wh))[:, None])
    # short locks that cross each other on the crown: no dark hole there
    c_ = C[unit(C - HC) @ WHORL > .955]; c_ = np.r_[c_, c_ + r.normal(0, .002, c_.shape), c_ + r.normal(0, .004, c_.shape), C[(unit(C - HC) @ WHORL > .78)]][:330]; X_ = S1.sample(9000)[0]; X_ = X_[(abs(X_[:, 0] - PART + .004) < .026) & (X_[:, 1] < -.050) & (X_[:, 1] > -.140) & (hairline(X_)[0] > 11)]; c_ = np.r_[c_, X_[thin(X_, np.full(len(X_), .0052), 160)]]; X_ = S1.sample(30000)[0]; X_ = X_[(abs(X_[:, 0] - .009) < .019) & (abs(X_[:, 2] - ez - .085) < .016) & (X_[:, 1] < -.060)]; X_ = X_[thin(X_, np.full(len(X_), .0026), 90)]; print('## gap', len(X_)); c_ = np.r_[c_, X_]; n = len(c_); G = walk(K, c_, ez, r.normal(0, .07, n) + .13 * low(c_, 61, .060), steps=26); Q, i, la, h, d = bundle(S1, K, G, r.uniform(.040, .072, n), ez, r, 2, .0040, 12, lay=r.uniform(.05, .30, n), wave=.6, short=.3); n = len(Q); edge_ = d.min(1) < 6; more = (Q, np.where(edge_, .0018, r.uniform(.0026, .0052, n)), np.where(edge_, r.choice([6, 7], n), r.choice([0, 1, 2, 3], n)), (r.uniform(.8, 1.15, n))[:, None] * np.linspace(1.25, .95, 12)[None]); put("hair", *(np.concatenate([np.broadcast_to(x, (len(x), 12)) if np.ndim(x) == 2 else x, y]) for x, y in zip(first, more)), .14, np.r_[soft_, np.full(len(more[0]), .25)], ramp=.22)
    # loose longer waves lying over it, falling sideways over the temples and the tops of the ears: a mop, not a crop
    X, _ = S1.sample(6000); u_ = unit(X - HC) @ WHORL; x_ = X[:, 0]; k = (hairline(X)[0] > 14) & (X[:, 2] > ez + .058) & (X[:, 1] > -.135) & (X[:, 1] < .034); c_ = X[k]; c_ = c_[thin(c_, np.full(len(c_), .0135), 64)]; n = len(c_); G, e = grow_locks(S1, K, c_, ez, r); G = walk(K, c_, ez, r.normal(0, .07, n) + .22 * low(c_, 61, .060), steps=48); e = np.minimum(r.uniform(.078, .138, n), np.maximum(ends(G, ez, r), .03)); each = np.full(n, 6); Q, i, la, h, d = bundle(S1, K, G, e, ez, r, each, .0040, 14, lay=r.uniform(.80, 1.05, n), wave=1.25, short=.45); m_ = len(Q); U_ = r.choice([2, 3, 6, 7], m_, p=[.10, .34, .34, .22]); put("hairloose", Q, np.array([0, .0030, .0026, .0024, 0, 0, .0019, .0012])[U_] * r.uniform(.8, 1.2, m_), U_, np.where(r.random(m_) < .22, r.uniform(1.15, 1.45, m_), r.uniform(.62, 1.0, m_))[:, None] * np.interp(np.linspace(0, 1, 14), [0, .3, 1], [.50, .9, 1.08])[None], .4, .7)
    X, _ = S1.sample(9000); X = X[(abs(X[:, 0] - .004) < .062) & (X[:, 1] > -.140) & (X[:, 1] < -.034) & (hairline(X)[0] > 5) & (hairline(X)[0] < 58) & (hairline(X)[1] < 58)]; c_ = X[thin(X, np.full(len(X), .0050), 250)]; n = len(c_); SWEEP[0] = 0.; G = walk(K, c_, ez, r.normal(0, .06, n) + .22 * low(c_, 61, .060), steps=36); SWEEP[0] = 1.; e = np.minimum(r.uniform(.056, .100, n), np.maximum(ends(G, ez, r) + r.uniform(-.005, .003, n), .014)); Q, i, la, h, d = bundle(S1, K, G, e, ez, r, np.full(n, 5), .0040, 13, lay=r.uniform(.45, .98, n), wave=1.15, short=.4); m_ = len(Q); U_ = np.where(d.min(1) < 6, r.choice([6, 7], m_), r.choice([2, 3, 6, 7], m_, p=[.18, .36, .30, .16])); put("hairpart", Q, np.array([0, .0030, .0028, .0025, 0, 0, .0019, .0012])[U_] * r.uniform(.8, 1.2, m_), U_, np.where(r.random(m_) < .20, r.uniform(1.1, 1.4, m_), r.uniform(.62, 1.0, m_))[:, None] * np.interp(np.linspace(0, 1, 13), [0, .3, 1], [.55, .9, 1.05])[None], .35, .5)
    # bangs, then single hairs in the gaps between them
    keep = r.bit_generator.state; r = np.random.default_rng(23); r.bit_generator.state = BANG_STATE; SWEEP[0] = 0.; G, cnt = bangs(S1, K, ez, r); SWEEP[0] = 1.; Q, W, U_, D_ = bang_cards(K, G, cnt, r); n = len(Q); BANG['Q'] = Q[:, 6:][U_ < 7] * 1000; put("hairfront", Q, W, U_, (r.uniform(.62, 1.12, n) * D_)[:, None] * np.interp(np.linspace(0, 1, Q.shape[1]), [0, .25, .6, 1], [.50, .80, 1.0, 1.10])[None], .4, .35, np.ones(n, bool)); r.bit_generator.state = keep
    Pn, _ = S1.sample(16000); d, az, _ = hairline(Pn); k = np.nonzero((az < 62) & (d > -1.2) & (d < 9))[0][:900]; n = len(k); SWEEP[0] = 0.; G = walk(K, Pn[k], ez, r.normal(0, .30, n) + .45 * low(Pn[k], 71, .022), steps=24); SWEEP[0] = 1.; d_ = no(G); ov = np.minimum(r.exponential(2.3, n), 7.) * (.35 + .65 * smooth(-.6, .8, low(Pn[k], 29, .016))) + .5; s_ = (d_ < -ov[:, None]); e = np.where(s_.any(1), s_.argmax(1), 24) * .003; Q, i, la, h, d = bundle(S1, K, G, e.clip(.008), ez, r, 1, .0003, 10, lay=r.uniform(0, .8, n), wave=.55, short=.15); put("hairwisp", Q, np.array([.0021, .0012])[(U_ := np.where(r.random(n) < .35, 6, 7)) - 6], U_, r.uniform(.7, 1.05, n), .9, .7)
    # the first row: baby hairs that blur the edge
    S4 = HR.Surf(DV, DF, np.exp(-((inside(DV)[0] - .6) / 3.4) ** 2) * (earT.query(DV)[0] > .004) * smooth(100, 80, hairline(DV)[1]) * (burn(DV) < .3)); P, _ = S4.sample(760); n = len(P); G = walk(K, P, ez, r.normal(0, .34, n), steps=10); Q, i, la, h, d = bundle(S1, K, G, .003 + .013 * r.random(n) ** 1.6, ez, r, 1, .0002, 5, lay=np.full(n, -.2), wave=.2, short=.1); put("hairbaby", Q, r.uniform(.0008, .0012, n), np.full(n, 7), r.uniform(.8, 1.2, n), .9, .7)
    # the edge down the temples: a band of thin hairs that lie down and back over the skin
    S5 = HR.Surf(DV, DF, smooth(-6.8, .5, inside(DV)[0]) ** 1.7 * smooth(6.5, 2., inside(DV)[0]) * smooth(44, 54, hairline(DV)[1]) * smooth(90, 82, hairline(DV)[1]) * (DV[:, 2] > ez - .012)); P, N = S5.sample(1340); n = len(P); L = r.uniform(.004, .015, n); far_ = r.random(n) < .46; L = np.where(far_, r.uniform(.010, .034, n), L); dr = np.c_[0 * L, np.where(far_, r.normal(-.30, .28, n), .06 + abs(r.normal(.35, .35, n))), -np.ones(n)]; dr = unit(dr - N * (dr * N).sum(1, keepdims=True)); u = np.linspace(0, 1, 6); Q = P[:, None] + dr[:, None] * (u[None] * L[:, None])[..., None]; Q[..., 1] += (r.normal(.1, .25, n) * L)[:, None] * u[None] ** 2; p, N_, _ = K.at(Q); h = (r.uniform(.0004, .0016, n) + .0014 * far_)[:, None] * np.sin(np.pi * (.08 + .80 * u))[None] ** .8; h[:, 0] = -.0006; Q = p + N_ * h[..., None]; U_ = np.where(r.random(n) < .22, 6, 7); W = np.array([.0018, .0010])[U_ - 6] * r.uniform(.7, 1.2, n); Qx, Wx, Ux = [], [], []
    for sg in (1, -1):      # small loose tufts fall forward over the bare temple and break its outline
        g_ = np.nonzero((P[:, 0] * sg > 0) & (P[:, 2] > ez + .018) & (P[:, 2] < ez + .078))[0]; g_ = g_[np.argsort(P[g_, 2])]
        for a in np.linspace(.04, .96, 11):
            q0 = P[g_[int(np.clip(a + r.normal(0, .03), 0, .99) * len(g_))]]; L0 = r.uniform(.017, .034); d0 = np.array([-.12 * sg, -r.uniform(.30, .85), -1.]); bend = r.uniform(.15, .75)
            for _ in range(int(r.integers(4, 9))): l = L0 * r.uniform(.55, 1.05); q = q0 + r.normal(0, .0011, 3) + unit(d0 + r.normal(0, .13, 3)) * (u * l)[:, None]; q[:, 1] += bend * l * u ** 2; q, m_, _ = K.at(q); Qx.append(q + m_ * ((.0030 + r.normal(0, .0008)) * np.sin(np.pi * (.03 + .74 * u)) ** .8 - .0004)[:, None]); Ux.append(6 if r.random() < .4 else 7); Wx.append({6: .0020, 7: .0012}[Ux[-1]] * r.uniform(.8, 1.2))
    m = len(Qx); put("hairtemple", np.r_[Q, np.array(Qx)], np.r_[W, Wx], np.r_[U_, Ux], np.r_[r.uniform(.6, 1.0, n), r.uniform(.7, 1.0, m)], .8, .7, np.ones(n + m, bool))
    # beyond the edge, over temples and forehead: single fine hairs that get fewer over a finger's breadth, so that nowhere hair stops along a line
    keep = r.bit_generator.state; r = np.random.default_rng(131); i_ = inside(DV)[0]; az_ = hairline(DV)[1]; S6 = HR.Surf(DV, DF, smooth(-7.5, .3, i_) ** 1.5 * smooth(4.5, 1.5, i_) * smooth(92, 84, az_) * (.55 + .45 * smooth(36, 56, az_)) * (DV[:, 2] > ez - .010) * smooth(.003, .007, earT.query(DV)[0])); P, N = S6.sample(1750); n = len(P); tm = smooth(44, 62, hairline(P)[1]); L = r.uniform(.006, .015, n) + .010 * r.random(n) ** 3; SWEEP[0] = 0.; G = walk(K, P, ez, r.normal(0, .30, n) + .30 * low(P, 71, .020), steps=9); SWEEP[0] = 1.; u = np.linspace(0, 1, 6); Q = along(G, u[None] * L[:, None] / .027 * .999)
    dr = unit(np.c_[0 * L, r.normal(.05, .30, n), -np.ones(n)]); dr = unit(dr - N * (dr * N).sum(1, keepdims=True)); T_ = P[:, None] + dr[:, None] * (u[None] * L[:, None])[..., None]; Q = Q * (1 - tm[:, None, None]) + T_ * tm[:, None, None]; Q[..., 1] += (r.normal(.12, .22, n) * L * tm)[:, None] * u[None] ** 2; p, N_, _ = K.at(Q); h = r.uniform(.0004, .0018, n)[:, None] * np.sin(np.pi * (.08 + .78 * u))[None] ** .8; h[:, 0] = -.0006
    put("hairsoft", p + N_ * h[..., None], r.uniform(.0007, .0013, n), np.full(n, 7), r.uniform(.75, 1.1, n), .9, .8, (earT.query(p.reshape(-1, 3))[0].reshape(n, -1) > .0020).all(1)); r.bit_generator.state = keep
    # just under the locks a closed layer in the colour of the hair: no sky and no black hollow between them
    d_ = hairline(DV)[0]; m_ = smooth(9, 24, inside(DV)[0]) * smooth(ez + .012, ez + .045, DV[:, 2] + .040 * smooth(.0, .05, DV[:, 1])) * smooth(.004, .014, earT.query(DV)[0]); use = (m_ > .03) & (d_ > 9); f_ = DF[use[DF].all(1)]; id_ = np.unique(f_); mp = np.zeros(len(DV), int); mp[id_] = np.arange(len(id_)); p, N_, _ = K.at(DV[id_]); hh = height(p, ez) * (1 - .62 * smooth(.88, .97, unit(p - HC) @ WHORL)) * (.30 + .14 * smooth(ez + .070, ez + .100, p[:, 2]) + .06 * low(p, 13, .030)); q = p + N_ * (.0012 + hh * m_[id_])[:, None]; SHELL[0] = q; o = mesh_obj("haircaptop", q, mp[f_].tolist()); t_ = flow(p, N_, ez, np.zeros(len(p))); b_ = np.cross(N_, t_); g_ = (1 + r.uniform(-.10, .10, len(p)))[:, None]; ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[np.array([[.0100, .0072, .0056]]) * g_, np.ones(len(p))].clip(0, 1).astype(np.float32).ravel()); o.data.materials.append(fine); out.append(o)
    # the mop
    keep = r.bit_generator.state; r = np.random.default_rng(77); Q, W, U_ = mop_locks(K, ez, r); n = len(Q); hi_ = K.at(Q)[2]; put("hairmop", Q, W, U_, np.where(r.random(n) < .22, r.uniform(1.1, 1.35, n), r.uniform(.62, 1.0, n))[:, None] * np.interp(np.linspace(0, 1, Q.shape[1]), [0, .3, 1], [.55, .9, 1.06])[None], .7, .25, k=np.ones(n, bool), face=unit(unit(Q - HC) + np.array([0, -1., 0]) * (smooth(.012, .024, hi_) * r.uniform(0, 1.5, (n, 1)))[..., None] + r.normal(0, .18, (n, 1, 3)))); r.bit_generator.state = keep
    # longer waves at the neck, single hairs against the sky
    Q, W, U_ = neck_locks(S1, K, ez, r); n = len(Q); Qe, We, Ue = ear_locks(S1, K, ez, r); ne = len(Qe); Q, W, U_ = np.r_[Qe, Q], np.r_[We, W], np.r_[Ue, U_]; n = len(Q); put("hairfall", Q, W, U_, r.uniform(.55, .95, n)[:, None] * np.linspace(.6, 1.05, Q.shape[1])[None], .30, .25, k=clear(Q) | (np.arange(n) < ne), face=unit(unit(Q - HC) * np.where((r.random(n) < .3) | (np.arange(n) < ne), 1, .30)[:, None, None]))
    # the traced locks: what stands off the head at the sides turns its flat side half to the front, or it would vanish seen from there
    for name, locks, pts in (("hairlong", LOCKS, 22), ("hairnape", back_locks(K, ez, r), 15)): Q, W, U_, sh_, off = traced(S1, K, ez, r, locks, pts); n = len(Q); put(name, Q, W, U_, sh_, .75, .22, k=np.ones(n, bool), face=unit(unit(Q - HC) + np.array([0, -1., 0]) * (off * r.uniform(.2, 1.8, (n, 1)))[..., None] + r.normal(0, .25, (n, 1, 3)))) if name != 'hairlong' else put(name, *(lambda ok: (Q[ok], W[ok], U_[ok], sh_[ok], .75, .22))(Q[..., 2].max(1) < 1.8455), k=np.ones(int((Q[..., 2].max(1) < 1.8455).sum()), bool), face=unit(unit(Q - HC) + np.array([0, -1., 0]) * (off * r.uniform(.2, 1.8, (n, 1)))[..., None] + r.normal(0, .25, (n, 1, 3)))[Q[..., 2].max(1) < 1.8455])
    Q, W, U_ = flyaways(S1, K, ez, r); n = len(Q); f_ = unit(unit(Q - HC) * .4 + r.normal(0, .7, (n, 1, 3))); r2 = np.random.default_rng(61); Qb, Wb, Ub = patches(K, ez, r2, Q.shape[1]); m_ = len(Qb); put("hairfine", np.r_[Q, Qb], np.r_[W, Wb], np.r_[U_, Ub], np.r_[r.uniform(.7, 1.1, n), r2.uniform(.75, 1.05, m_)], np.r_[np.full(n, .35), np.full(m_, .4)], np.r_[np.full(n, .5), np.full(m_, .35)], face=np.r_[f_, unit(Qb - HC)])
    # sideburns: soft hair in front of the ear, longer at the top, thinning out downwards
    B1 = HR.Surf(DV, DF, burn(DV)); P, N = B1.sample(1900); k = burn(P) > r.uniform(.06, .60 + 1.25 * smooth(ez - .020, ez - .046, P[:, 2]), len(P)); P, N = P[k], N[k]; n = len(P); low_ = smooth(ez - .012, ez - .042, P[:, 2]); L = r.uniform(.013, .029, n) * (1 - .35 * low_) * r.uniform(.45, 1.15, n) ** low_; kk = r.random(n) > .74 * smooth(ez - .004, ez - .031, P[:, 2] - L); P, N, L, low_ = P[kk], N[kk], L[kk], low_[kk]; n = len(P); dr = unit(np.c_[0 * P[:, 0], .10 + r.normal(0, .15, n) - np.where(P[:, 1] < -.0785, abs(r.normal(.10, .22, n)), 0), -np.ones(n)]); u = np.linspace(0, 1, 6); Q = P[:, None] + dr[:, None] * (u[None] * L[:, None])[..., None]; Q[..., 1] += (.0011 * np.sin(u[None] * r.uniform(3, 7, n)[:, None] + r.uniform(0, 6.3, n)[:, None])) * u[None]; p, N_, _ = K.at(Q); lf = (r.uniform(.0008, .0034, n) * smooth(-.084, -.076, P[:, 1]) + .0006) * (1 - .45 * low_); h = lf[:, None] * np.sin(np.pi * (.08 + .74 * u))[None] ** .8; h[:, 0] = -.0006; Q = p + N_ * h[..., None]; edge = (P[:, 1] < -.0775) | (low_ > .12); U_ = np.where(edge, np.where(r.random(n) < .35 * (1 - low_), 6, 7), r.choice([3, 6, 7], n, p=[.16, .44, .40])); put("hairburn", Q, np.array([0, 0, .0042, .0032, 0, 0, .0022, .0014])[U_] * r.uniform(.8, 1.2, n) * (1 - .25 * low_), U_, r.uniform(.42, .78, n), .8, .60, earT.query(Q.reshape(-1, 3))[0].reshape(Q.shape[:2]).min(1) > .0010)
    return out

# ---------------------------------------------------------------- skin
FAIR = np.array([.345, .197, .157]); LIP = np.array([.275, .122, .108])      # linear colours: fair skin, his lips
def skin(tex, ez, uv, face):
    im = Image.open(tex).convert("RGB").resize((64, 64)); a = (np.asarray(im, float).reshape(-1, 3) / 255) ** 2.2; a = a[a[:, 0] > .15]; photo = FAIR / np.median(a, 0)      # brings the base texture to his tone
    n = NT("Skin"); co = n.attr("rest_co", "Vector"); im = n("ShaderNodeTexImage", {"Vector": n("ShaderNodeUVMap", uv_map=uv).outputs[0]}, image=bpy.data.images.load(str(tex), check_existing=True)); base = im.outputs[0]; at = n.attr; M = n.math
    big, mid, fine = n.noise(co, 38, 5), n.noise(co, 230, 4), n.noise(co, 1100, 3, .7)
    c = n("ShaderNodeHueSaturation", {"Saturation": .96, "Value": 1., "Color": base}).outputs[0]; c = n.mix(.55, n.mix(1., c, photo, "MULTIPLY"), FAIR)      # fair, one tone from the face to the hands
    c = n.mix(M("MULTIPLY", n.ramp(big, .35, .7), .22), c, FAIR * (.94, .83, .82)); c = n.mix(M("MULTIPLY", n.ramp(mid, .30, .72), .12), c, FAIR * (1.03, .84, .82)); c = n.mix(M("MULTIPLY", n.ramp(mid, .62, .25), .10), c, FAIR * (1.12, 1.12, 1.10))
    c = n.mix(M("MULTIPLY", at("redness"), .40), c, FAIR * (1.05, .72, .74))
    s = n("ShaderNodeSeparateXYZ", {0: co}).outputs; u = M("ADD", M("DIVIDE", M("ARCTAN2", s[0], M("MULTIPLY", M("SUBTRACT", s[1], float(HC[1])), -1.)), 2 * math.pi), .5); v = M("DIVIDE", M("SUBTRACT", s[2], MZ0), MZ1 - MZ0); uvw = n("ShaderNodeCombineXYZ", {0: u, 1: v, 2: 0.}).outputs[0]
    C, A, H = face; ims = []
    for k, d in (("face_col", np.dstack([C, A])), ("face_rel", np.dstack([H, H, H, np.ones_like(H)]))):
        i_ = bpy.data.images.new(k, MW, MH, alpha=True, float_buffer=True); i_.colorspace_settings.name = "Non-Color"; i_.alpha_mode = "CHANNEL_PACKED"; i_.pixels.foreach_set(d.astype(np.float32).ravel()); i_.pack(); ims.append(n("ShaderNodeTexImage", {"Vector": uvw}, image=i_, extension="EXTEND", interpolation="Cubic" if k == "face_rel" else "Linear"))
    ins = M("MULTIPLY", M("GREATER_THAN", v, .002), M("LESS_THAN", v, .998)); c = n.mix(M("MULTIPLY", ims[0].outputs[1], ins), c, ims[0].outputs[0])
    c = n.mix(M("MULTIPLY", at("liptint"), .62), c, LIP); c = n.mix(M("MULTIPLY", at("mouthin"), .94), c, (.050, .012, .011)); c = n.mix(M("MULTIPLY", at("hairshade"), n.ramp(fine, .2, .7, .86, .97)), c, (.015, .010, .0072))
    warp = n("ShaderNodeVectorMath", {0: co, 1: n.scale(n.noise(co, 500, 2, out=1), (.0012,)*3)}, operation="ADD").outputs[0]; pore = n("ShaderNodeTexVoronoi", {"Vector": warp, "Scale": 820}).outputs[0]; lum = n("ShaderNodeRGBToBW", {0: base}).outputs[0]
    body_ = n.ramp(s[2], 1.60, 1.56); nr = n.bump(M("MULTIPLY", lum, body_), .0022, .4); nr = n.bump(n.noise(co, 120, 4, .55), .0005, .22, nr); nr = n.bump(n.ramp(pore, 0, .45), .00022, .7, nr); nr = n.bump(M("MULTIPLY", ims[1].outputs[0], ins), .001, 1., nr)
    return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .5, "Normal": nr}))
def paint(V, ez, noseT, mouthC, lips, ears, R, eyeC):
    P = V * 1000; g = lambda c, r: sum(np.exp(-(((P - np.array(c) * [s, 1, 1]) / np.array(r)) ** 2).sum(1)) for s in ((1, -1) if c[0] else (1,))); e = ez * 1000; nt = noseT * 1000
    red = .8 * ears
    k = np.nonzero((abs(P[:, 0]) < 32) & (abs(P[:, 2] - 1660) < 14) & (P[:, 1] < -118))[0]; q = P[k][:, [0, 2]]; nb = HR.cKDTree(q).query_ball_point(q, 3.4); dep = np.array([P[k[i], 1] - P[k[j], 1].min() for i, j in enumerate(nb)]); mi = np.zeros(len(P)); mi[k] = smooth(5.5, 8.5, dep) * smooth(31, 28, abs(P[k, 0]))      # whatever lies behind the lips
    return dict(mouthin=mi, redness=red, nostril=nostrils(P))
def nostrils(P):   # points of the nose that look into its own hollow
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    o = np.zeros(len(P))
    if not NOSE: return o
    b = NOSE["tree"]; N = NOSE["N"]; k = np.nonzero((abs(P[:, 0]) < 17) & (P[:, 2] > 1672) & (P[:, 2] < 1704) & (P[:, 1] < -138))[0]; r = np.random.default_rng(3)
    for i in k: n = Vector(N[i].tolist()); p = Vector(P[i].tolist()); hit = [b.ray_cast(p + n * .15, (n + Vector(r.normal(0, .45, 3).tolist())).normalized(), 11.)[0] is not None for _ in range(12)]; o[i] = smooth(.42, .80, np.mean(hit))
    return o
NOSE = {}
def repack_uv(o, eye_z, wrist):
    """second UV map in which the head gets most of the texture: hidden skin has already been cut away"""
    me = o.data; old = me.uv_layers.active; nl = len(me.loops); uv = np.empty(nl * 2, np.float32); old.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); vi = np.empty(nl, int); me.loops.foreach_get("vertex_index", vi); key = {}; par = list(range(nl))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    pol = [(p.loop_start, p.loop_total) for p in me.polygons]; seen = {}
    for s, t in pol:
        for l in range(s + 1, s + t): par[find(l)] = find(s)
        for l in range(s, s + t):
            m_ = s + (l - s + 1) % t; a, b = (l, m_) if vi[l] < vi[m_] else (m_, l); k = (vi[a], vi[b])
            if k in seen:
                c_, d_ = seen[k]
                if abs(uv[a] - uv[c_]).max() < 4e-4 and abs(uv[b] - uv[d_]).max() < 4e-4: par[find(a)] = find(c_)
            else: seen[k] = (a, b)
    cl = {}
    for l in range(nl): cl.setdefault((find(l), vi[l]), []).append(l)
    for ls in cl.values():      # subdivision leaves corners a hair apart: weld them so the packer keeps whole islands
        while ls: g_ = [l for l in ls if abs(uv[l] - uv[ls[0]]).max() < 4e-4]; uv[g_] = uv[g_].mean(0); ls = [l for l in ls if l not in g_]
    isl = np.array([find(l) for l in range(nl)]); c = coords(me); new = me.uv_layers.new(name="bake", do_init=True); out = uv.copy(); a2, a3 = {}, {}
    for (s, t), p in zip(pol, me.polygons):
        q = uv[s:s + t]; a2[isl[s]] = a2.get(isl[s], 0) + abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1))) / 2; a3[isl[s]] = a3.get(isl[s], 0) + p.area
    for i in np.unique(isl): m = isl == i; w = c[vi[m]]; k = (2.8 if m.sum() > 7000 else .35) if w[:, 2].mean() > eye_z - .16 else .85 if abs(w[:, 0]).mean() > .3 else .55; f = k * (a3[i] / max(a2[i], 1e-12)) ** .5; cc = uv[m].mean(0); out[m] = (uv[m] - cc) * f + cc
    print('## uv islands', [(int((isl == i).sum()), c[vi[isl == i]].mean(0).round(2).tolist()) for i in np.unique(isl)][:14], flush=True)
    new.data.foreach_set("uv", out.ravel()); me.uv_layers.active = new; new.active_render = True; name = old.name
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=.004); bpy.ops.object.mode_set(mode="OBJECT"); return name

def ball(c, r, n=10):
    u, w = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0, np.pi, n // 2 + 2)); P = np.stack([np.sin(w) * np.cos(u), -np.cos(w), np.sin(w) * np.sin(u)], -1).reshape(-1, 3) * r + c; m = n // 2 + 2; i = np.arange(m * n).reshape(m, n); j = np.roll(i, -1, 1); return P, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4).tolist()

# ---------------------------------------------------------------- tunic: natural shoulders, split neck with piping, buttons, woven bands that run all the way round
def slim(c, V, faces, B0, waist, aw, at, blur):
    """pull the garment in to a set distance from the body, tight over the shoulder and easier lower down"""
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    b = BVHTree.FromPolygons([tuple(q) for q in V.tolist()], faces); cz = B0["clavicle.L"][2]; q, nn, d = [], [], []
    for p in c: h = b.find_nearest(Vector(p.tolist())); q.append(h[0][:]); nn.append(h[1][:]); d.append(h[3])
    q, nn, d = np.array(q), np.array(nn), np.array(d); sgn = np.sign(((c - q) * nn).sum(1)); tor = .009 + .026 * smooth(cz - .02, waist + .06, c[:, 2]); arm = .0062 + .0085 * smooth(.35, 1.2, at); cap = tor * (1 - aw) + arm * aw
    want = np.minimum(np.where(sgn > 0, d, 0), cap); want = np.maximum(want, .0055); new = q + nn * want[:, None]; mv = (new - c) * np.maximum(smooth(waist - .02, waist + .12, c[:, 2]), aw)[:, None]; return c + blur(mv, 5)
def straight(c, cen, waist, tor, shorts=False):
    """the shirt falls straight from the shoulder blades instead of flaring over the seat; the shorts under it give way as much"""
    x, y, z = c.T.copy(); cy = cen[1]; w = smooth(waist + .10, waist - .10, z) * tor
    if shorts: w = np.maximum(smooth(waist + .06, waist - .16, z) * smooth(waist - .52, waist - .34, z), .38 * smooth(waist - .10, waist - .30, z))
    k = 1.06 if shorts else 1.; x = x * (1 - .145 * k * w); back = y > cy; y = np.where(back, cy + (y - cy) * (1 - .36 * k * w), cy + (y - cy) * (1 - .13 * k * w)); return np.c_[x, y, z]
def caps(c, k, rad, per, B0, blur):   # narrower shoulders: the cloth over the outside of the shoulder joint drawn in by a finger's breadth
    w = np.zeros(len(c))
    for s, sg in (("L", 1), ("R", -1)):
        u = B0[f"lowerarm01.{s}"] - B0[f"upperarm01.{s}"]; u = u / np.linalg.norm(u); e = np.array([sg, 0, .35]) - u * (np.array([sg, 0, .35]) @ u); e /= np.linalg.norm(e); m = c[:, 0] * sg > 0; w[m] = (smooth(-.05, .65, per @ e / rad.clip(1e-4)) * smooth(-.50, -.05, k) * smooth(.85, .25, k) * (rad > 0))[m]
    return c - per / rad.clip(1e-4)[:, None] * (.0115 * blur(w[:, None], 4))
def finer(o, armt, B0):   # twice the points over the shoulders and sleeves, on a rounded surface: no corners in the outline
    c = coords(o.data); k = armt(c)[0]; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); ok = (c[:, 2] > B0["clavicle.L"][2] - .075) | (k > -.3) & (k < 1.6); ed = [e for e in bm.edges if ok[e.verts[0].index] and ok[e.verts[1].index]]
    bmesh.ops.subdivide_edges(bm, edges=ed, cuts=1, smooth=1., smooth_falloff="SMOOTH", use_grid_fill=True); bm.to_mesh(o.data); bm.free(); print("## finer", len(c), len(o.data.vertices), flush=True)
def even_weights(o, w, blur):   # bones let go of the cloth gradually, so a hem bends in a curve and not in steps; w: how much, for each point
    W = np.zeros((len(w), len(o.vertex_groups)))
    for v in o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= W.sum(1, keepdims=True).clip(1e-6); W = W + (blur(W, 9) - W) * .75 * w[:, None]; k = np.sort(W, 1)[:, -4][:, None]; W = np.where(W >= k, W, 0); W /= W.sum(1, keepdims=True)
    for i in np.nonzero(w > .01)[0]:
        for g in list(o.data.vertices[int(i)].groups): o.vertex_groups[g.group].remove([int(i)])
        for g in np.nonzero(W[i] > .002)[0]: o.vertex_groups[int(g)].add([int(i)], float(W[i, g]), "REPLACE")
def socks(c, sock, V, faces, ank, blur):   # the cuff stands a little clear of the leg all the way round
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    b = BVHTree.FromPolygons([tuple(q) for q in V.tolist()], faces); c = c.astype(float).copy()
    for _ in range(4):
        mv = np.zeros_like(c)
        for i in np.nonzero(sock & (c[:, 2] > ank))[0]: h = b.find_nearest(Vector(c[i].tolist())); n = np.array(h[1]); n[2] = 0; n /= max(np.linalg.norm(n), 1e-6); mv[i] = n * max(0, .0042 * smooth(ank, ank + .03, c[i, 2]) - (c[i] - np.array(h[0])) @ np.array(h[1]))
        c += np.maximum(abs(mv), abs(blur(mv, 2))) * np.sign(blur(mv, 2) + mv)
    return c
def split_neck(o, cz, midy):
    zb, zt, w = cz - .088, cz + .075, .070; bm = bmesh.new(); bm.from_mesh(o.data)
    front = lambda: [f for f in bm.faces if f.calc_center_median().y < midy and abs(f.calc_center_median().x) < .11 and f.calc_center_median().z > zb - .03]
    for co, no in (((0, 0, 0), (1, 0, 0)), ((0, 0, zb), (-(zt - zb), 0, w)), ((0, 0, zb), ((zt - zb), 0, w))):
        fs = front(); bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no)
    k = (zt - zb) / w; dead = [f for f in front() if f.calc_center_median().z > zb + abs(f.calc_center_median().x) * k]; bmesh.ops.delete(bm, geom=dead, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context="VERTS"); bm.to_mesh(o.data); bm.free(); return zb
def neck_loop(o, cz, V, faces):
    bm = bmesh.new(); bm.from_mesh(o.data); ed = [e for e in bm.edges if e.is_boundary and all(v.co.z > cz - .13 and abs(v.co.x) < .13 for v in e.verts)]; nb = {}
    for e in ed: a, b = e.verts; nb.setdefault(a.index, []).append(b.index); nb.setdefault(b.index, []).append(a.index)
    pos = {v.index: np.array(v.co[:]) for v in bm.verts if v.index in nb}; bm.free(); st = min(pos, key=lambda i: pos[i][2] + 5 * abs(pos[i][0])); seen, cur, out = {st}, st, [st]
    while True:
        nx = [j for j in nb[cur] if j not in seen]
        if not nx: break
        cur = nx[0]; seen.add(cur); out.append(cur)
    p = np.array([pos[i] for i in out]); p0 = p.copy(); keep = smooth(.030, .070, p[:, 2] - p[:, 2].min())[:, None]
    for _ in range(40): p = p + keep * .5 * ((np.roll(p, 1, 0) + np.roll(p, -1, 0)) / 2 - p)      # iron the neckline, keep the sharp point of the slit
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    bv = BVHTree.FromPolygons([tuple(q) for q in V.tolist()], faces)
    for _ in range(9):     # stand clear of the skin all the way round
        push = np.zeros_like(p)
        for k, a in enumerate(p): h = bv.find_nearest(Vector(a.tolist())); d = (a - np.array(h[0])) @ np.array(h[1]); push[k] = np.array(h[1]) * (max(0, .0062 - d) - max(0, d - .0090) * float(smooth(cz + .012, cz + .035, a[2])))
        p = p + (push + np.roll(push, 1, 0) + np.roll(push, -1, 0)) / 3 * np.where(np.linalg.norm(push, axis=1) > 0, 1.3, 1)[:, None]
    c = coords(o.data).astype(float); d_, i_ = HR.cKDTree(p0).query(c); w_ = np.where(d_ < 1e-5, 1, smooth(.030, .002, d_) * .9); c = c + (p - p0)[i_] * w_[:, None]; e_ = np.array([q.vertices[:] for q in o.data.edges]); dg = np.bincount(e_.ravel(), minlength=len(c))[:, None].clip(1); near = (smooth(.050, .024, d_) * (d_ > 1e-5) * smooth(.035, .070, c[:, 2] - p0[:, 2].min()))[:, None]; near_ = np.nonzero(near[:, 0] > 0)[0]
    for _ in range(12):     # the cloth beside the piping is ironed flat too, and stays off the skin
        a_ = np.zeros_like(c); np.add.at(a_, e_[:, 0], c[e_[:, 1]]); np.add.at(a_, e_[:, 1], c[e_[:, 0]]); c = c + (a_ / dg - c) * .6 * near
        for k in near_: h = bv.find_nearest(Vector(c[k].tolist())); d = (c[k] - np.array(h[0])) @ np.array(h[1]); c[k] += np.array(h[1]) * max(0, .0056 - d)
    o.data.vertices.foreach_set("co", c.astype(np.float32).ravel()); o.data.update(); print('## neck loop', len(p), p.round(3).tolist()[::6], flush=True); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]; u = np.linspace(0, L[-1], 120, endpoint=False); return np.stack([np.interp(u, L, np.r_[p[:, k], p[:1, k]]) for k in range(3)], 1)
DUMP = os.environ.get('TUNIC_DUMP', ''); ZB, TCELLS, ACELLS, CELL, ABAND = .115, 32, 11, .033, .175
def tunic_attrs(o, B0, waist, cen, armw):
    c = coords(o.data); sl = armw(o, 3); at = np.zeros(len(c)); sl2 = np.zeros(len(c)); ac, as_ = np.zeros(len(c)), np.zeros(len(c))
    for s, sg in (("L", 1), ("R", -1)):
        a, b = B0[f"upperarm01.{s}"], B0[f"lowerarm01.{s}"]; u = b - a; L = np.linalg.norm(u); ax = u / L; m = c[:, 0] * sg > 0; d = c - a; k = d @ ax; e1 = np.array([0, -1., 0]); e1 = e1 - ax * (e1 @ ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); an = np.arctan2(d @ e2, d @ e1); at[m] = k[m]; ac[m] = np.cos(an)[m]; as_[m] = np.sin(an)[m] * sg
        # the armhole as a smooth curve round the arm; the woven band runs parallel to it at a set distance
        q = m & (sl > .12) & (sl < .88) & (abs(k) < .16); tb, kb, wb = [], [], []
        for t0 in np.linspace(-np.pi, np.pi, 30, endpoint=False):     # where the cloth turns from body to sleeve, direction by direction
            w = q * np.exp(-((np.angle(np.exp(1j * (an - t0)))) / .16) ** 2)
            if w.sum() > .8: u1 = np.c_[np.ones(len(sl)), sl - .5]; g_ = np.linalg.solve((u1 * w[:, None]).T @ u1 + np.diag([1e-3, 2e-2]), (u1 * w[:, None]).T @ k); tb.append(t0); kb.append(np.clip(g_[0], -.03, .09)); wb.append(min(w.sum(), 4))
        tb, kb, wb = map(np.array, (tb, kb, wb)); f_ = lambda a_: np.stack([1 + 0 * a_] + [h(n_ * a_) for n_ in (1, 2, 3) for h in (np.cos, np.sin)], 1); co_ = np.linalg.solve((f_(tb) * wb[:, None]).T @ f_(tb) + np.diag([0, .1, .1, .5, .5, 1.5, 1.5]), (f_(tb) * wb[:, None]).T @ kb); seam = f_(an) @ co_ + .004; seam = np.where(seam > .008, .008 + .010 * np.tanh((seam - .008) / .010), seam); print("## armhole", list(zip(np.degrees(tb).round().astype(int).tolist(), (kb * 1000).round().astype(int).tolist(), ((f_(tb) @ co_) * 1000).round().astype(int).tolist())), flush=True)
        if DUMP: np.savez(DUMP + s + ".npz", c=c[m], k=k[m], sl=sl[m], an=an[m], seam=seam[m])
        at[m] = (k - seam)[m] - .0335; sl2[m] = np.where(sl > .22, np.clip(.38 + (k - seam) / .04, 0, 1), 0)[m]
    q = (abs(c[:, 2] - waist - ZB) < .05) & (sl < .3); th = np.arctan2(c[:, 0], -(c[:, 1] - cen[1])); r = np.hypot(c[:, 0], c[:, 1] - cen[1]); g = np.linspace(-np.pi, np.pi, 73); rr = np.array([np.median(r[q & (abs((th - t + np.pi) % (2 * np.pi) - np.pi) < .2)]) for t in g]); P = np.c_[np.sin(g) * rr, np.cos(g) * rr]; S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ph = (np.interp(th, g, S) / S[-1]) * 2 * np.pi - np.pi
    for k, v in dict(sleeve=sl2, armt=at, ac=ac, as_=as_, tc=np.cos(ph), ts=np.sin(ph)).items(): set_attr(o.data, k, v)
def tunic(n, co, big, slub, ed, fold, waist, cen, zbot):
    M = n.math; s = n("ShaderNodeSeparateXYZ", {0: co}).outputs; ed = M("MULTIPLY", ed, M("LESS_THAN", s[2], float(zbot) - .02)); c = n.mix(n.ramp(big, .3, .7), (.074, .0006, .0036), (.112, .0010, .0055)); c = n.mix(n.ramp(slub, .8, 1.25, 0, .25), c, (.18, .004, .010)); wv = M("SUBTRACT", M("MULTIPLY", n.noise(n.scale(co, (90, 90, 520)), 1, 2), 4.), 2.); c = n.mix(n.ramp(wv, -1, 1, .10, 0), c, (.095, .0015, .005))
    isS = M("GREATER_THAN", n.attr("sleeve"), .38); isT = M("SUBTRACT", 1., isS); pick = lambda a, b: M("ADD", M("MULTIPLY", a, isS), M("MULTIPLY", b, isT)); an = lambda y, x, k: M("MULTIPLY", M("ARCTAN2", n.attr(y), n.attr(x)), k / (2 * math.pi))
    u = pick(an("as_", "ac", ACELLS), an("ts", "tc", TCELLS)); v = pick(M("DIVIDE", M("SUBTRACT", n.attr("armt"), 0.), CELL), M("DIVIDE", M("SUBTRACT", s[2], waist + ZB), CELL)); hh = pick(.92, 1.02); av = M("ABSOLUTE", v); top_ = M("ADD", M("MULTIPLY", n.attr("ac"), -.07), M("MULTIPLY", n.attr("as_"), -.9976)); win = M("MAXIMUM", isT, M("GREATER_THAN", top_, -.42)); bd = M("MULTIPLY", M("LESS_THAN", av, hh), win)
    K = 9.; U, W_ = M("ADD", M("MULTIPLY", u, K), 900.), M("ADD", M("MULTIPLY", v, K), 90.); uq, vq = M("DIVIDE", M("ADD", M("FLOOR", U), .5), K), M("DIVIDE", M("ADD", M("FLOOR", W_), .5), K); row = M("MULTIPLY", M("FLOOR", vq), .5); X = M("ABSOLUTE", M("SUBTRACT", M("FRACT", M("ADD", uq, row)), .5)); Z = M("ABSOLUTE", M("SUBTRACT", M("FRACT", vq), .5)); lt = lambda a, b: M("LESS_THAN", a, b); AND = lambda a, b: M("MULTIPLY", a, b)
    cross = M("MAXIMUM", AND(lt(X, .08), lt(Z, .36)), AND(lt(Z, .08), lt(X, .30))); white = M("MAXIMUM", AND(AND(M("GREATER_THAN", X, .36), lt(Z, .36)), lt(M("ABSOLUTE", M("SUBTRACT", Z, .20)), .19)), AND(lt(M("ABSOLUTE", M("SUBTRACT", X, .20)), .06), M("GREATER_THAN", Z, .28)))
    fu, fv = M("ABSOLUTE", M("SUBTRACT", M("FRACT", U), .5)), M("FRACT", W_); st = M("FRACT", M("ADD", fv, M("MULTIPLY", fu, .9))); h = M("MULTIPLY", M("SINE", M("MULTIPLY", st, math.pi)), n.ramp(fu, .50, .30)); r_ = n.noise(co, 420, 2)
    b = n.mix(n.ramp(r_, .3, .7), (.40, .270, .150), (.54, .385, .235)); b = n.mix(white, b, (.80, .745, .66)); b = n.mix(cross, b, (.50, .020, .150)); tooth = M("ABSOLUTE", M("SUBTRACT", M("FRACT", M("DIVIDE", U, 2.)), .5)); dark = M("GREATER_THAN", M("ADD", av, M("MULTIPLY", tooth, .16)), M("SUBTRACT", hh, .08)); b = n.mix(dark, b, (.045, .026, .018)); b = n.mix(n.ramp(h, .55, 0, 0, .50), b, (.10, .05, .03)); c = n.mix(bd, c, b)
    pipe = M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", av, M("ADD", hh, .055))), .055), win); pipe = M("MAXIMUM", pipe, M("MULTIPLY", isS, M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("ADD", top_, .44)), .022), M("LESS_THAN", av, M("ADD", hh, .11))))); tan = (.33, .205, .125); front = M("LESS_THAN", s[1], float(cen[1])); low = M("LESS_THAN", s[2], float(zbot) + .004); up = M("GREATER_THAN", s[2], waist + .03); pl = AND(AND(n.ramp(M("ABSOLUTE", M("SUBTRACT", M("ABSOLUTE", s[0]), .0075)), .0024, .0014), low), AND(front, up)); slit = AND(AND(n.ramp(M("ABSOLUTE", s[0]), .0020, .0008), low), AND(front, up)); pip = M("MAXIMUM", M("MAXIMUM", pl, pipe), ed)
    # drawn folds: rings that crowd the inside of the elbow, upright ones under and over the belt, slanting ones from the armpit
    ridge = lambda v_, lo, hi: n.ramp(M("ABSOLUTE", M("SUBTRACT", v_, .5)), hi, lo); sq = lambda v_, m_, w_: M("EXPONENT", M("MULTIPLY", M("POWER", M("ABSOLUTE", M("DIVIDE", M("SUBTRACT", v_, m_), w_)), 2.), -1.)); sleeve_ = n.ramp(n.attr("sleeve"), .5, .9); body_ = M("SUBTRACT", 1., sleeve_); plain = M("SUBTRACT", 1., bd)
    wob = n.noise(co, 9, 2, .5); rings = M("ADD", M("MULTIPLY", M("SINE", M("ADD", M("ADD", M("MULTIPLY", n.attr("armt"), 230.), M("MULTIPLY", wob, 22.)), M("MULTIPLY", n.attr("as_"), 2.6))), .5), .5)
    f1 = M("MULTIPLY", M("MULTIPLY", rings, sleeve_), M("ADD", M("MULTIPLY", sq(n.attr("armt"), .215, .055), M("ADD", .55, M("MULTIPLY", n.attr("ac"), .35))), M("MULTIPLY", sq(n.attr("armt"), .43, .045), .45)))
    f2 = M("MULTIPLY", M("MULTIPLY", ridge(n.noise(n.scale(co, (34, 34, 5)), 1, 1.5, .4), .0, .13), body_), M("ADD", sq(s[2], waist + ZB - .075, .060), M("MULTIPLY", sq(s[2], waist + ZB + .075, .045), .75)))
    sx = M("ABSOLUTE", s[0]); dg = n("ShaderNodeCombineXYZ", {0: M("ADD", sx, M("MULTIPLY", s[2], -.75)), 1: M("MULTIPLY", s[1], .4), 2: M("MULTIPLY", M("ADD", s[2], M("MULTIPLY", sx, .75)), .16)}).outputs[0]
    f3 = M("MULTIPLY", M("MULTIPLY", ridge(n.noise(dg, 30, 1.5, .4), .0, .13), body_), M("MULTIPLY", sq(sx, .150, .060), sq(s[2], waist + .235, .085)))
    creases = M("MULTIPLY", M("ADD", M("ADD", f1, f2), f3), plain); c = n.mix(n.ramp(creases, .12, .85, 0, .62), c, (.040, .0004, .0024))
    c = n.mix(pip, c, tan); c = n.mix(slit, c, (.07, .006, .010)); fold = M("SUBTRACT", fold, M("MULTIPLY", creases, 1.15)); bump = n.bump(slub, .0006, .5, n.bump(n.noise(n.scale(co, (150, 150, 34)), 1, 3, .6), .0030, .55, n.bump(n.noise(n.scale(co, (17, 17, 26)), 1, 3, .5), .010, .45, n.bump(fold, .015, .55)))); bump = n.bump(M("MULTIPLY", h, bd), .0016, .8, bump); bump = n.bump(pip, .0016, .7, bump); return c, bump, .92

def hang(o, ez):   # hair hangs from the head; the last few centimetres at the nape and behind the ears half follow the neck, so they lag softly when he turns
    c = coords(o.data); w = .38 * smooth(ez - .030, ez - .100, c[:, 2]); h, k = (o.vertex_groups.get(n) or o.vertex_groups.new(name=n) for n in ("head", "neck02"))
    for i, x in enumerate(w.tolist()):
        h.add([i], 1 - x, "REPLACE")
        if x > .004: k.add([i], x, "REPLACE")
def cap_mesh(body, thr=.86):
    """a thin dark shell over the scalp so nothing pale shows between the locks"""
    c = coords(body.data).astype(float); az_ = hairline(c)[1]; hl_ = np.maximum(inside(c)[0] - 6.0, hairline(c)[0] - 13) - 6 * smooth(46, 56, az_) * smooth(86, 74, az_); a = np.array([d.value for d in body.data.attributes["hairshade"].data]); nn = np.empty(len(c) * 3, np.float32); body.data.vertices.foreach_get("normal", nn); nn = nn.reshape(-1, 3); f = [p.vertices[:] for p in body.data.polygons if (a[list(p.vertices)] > thr).all() and hl_[list(p.vertices)].min() > 0]; ids = np.unique(np.concatenate(f)); m = {int(v): i for i, v in enumerate(ids)}
    o = mesh_obj("haircap", c[ids] + nn[ids] * .0010, [[m[v] for v in q] for q in f]); ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); r = np.random.default_rng(3).uniform(.7, 1.1, len(ids))[:, None]; ca.data.foreach_set("color", np.c_[np.array([[.0078, .0060, .0050]]) * r, np.ones(len(r))].astype(np.float32).ravel()); o.data.materials.append(bpy.data.materials["rt_hair"]); return o

def level_hem(o, cen, zlow):
    """even out the lower edge: the garment was cut along uneven rows of faces"""
    bm = bmesh.new(); bm.from_mesh(o.data); b = np.array([v.is_boundary for v in bm.verts]); bm.free(); c = coords(o.data).astype(float); th = np.arctan2(c[:, 0] - cen[0], -(c[:, 1] - cen[1])); q = b & (c[:, 2] < zlow + .045) & (np.hypot(c[:, 0], c[:, 1] - cen[1]) < .26); print("## hem", int(q.sum()), c[q, 2].min().round(3), c[q, 2].max().round(3), flush=True)
    i = np.argsort(th[q]); a, z = th[q][i], c[q, 2][i]; hz = np.interp(th, np.r_[a - 2 * np.pi, a, a + 2 * np.pi], np.r_[z, z, z]); goal = np.median(z) + .003 * np.sin(th * 2 + 1) + .002 * np.sin(th * 5); m = np.hypot(c[:, 0], c[:, 1] - cen[1]) < .26
    c[:, 2] += np.where(m, (goal - hz) * smooth(.09, 0., c[:, 2] - hz), 0); o.data.vertices.foreach_set("co", c.astype(np.float32).ravel()); o.data.update()

# ---------------------------------------------------------------- second pass on the head as it stands (true millimetres): a quiet smile, open deep-set eyes, a defined nose
def polyd(P, L):   # distance to a polyline, and which side (positive = outer / upper side)
    best = np.full(len(P), 1e9); t_ = np.zeros(len(P)); n = len(L) - 1
    for i in range(n):
        a, b = np.array(L[i], float), np.array(L[i + 1], float); u = b - a; k = np.clip((P - a) @ u / (u @ u), 0, 1); d = np.linalg.norm(P - a - k[:, None] * u, axis=1); m = d < best; best[m] = d[m]; t_[m] = (i + k[m]) / n
    return best, t_
FOLD = [(16.5, -158, 1696), (23.5, -154, 1689.5), (30.5, -147, 1680), (36, -140, 1668), (38, -134, 1656)]   # the smile line: nose wing to beside the mouth
def reproportion(P):   # measured against the distance between the eyes: narrower skull and ears, lower crown, slimmer mouth and nose
    x, y, z = P.T.copy(); ax = abs(x); k = .15 * smooth(1650, 1700, z); ax = np.where(ax > 46, 46 + (ax - 46) * (1 - k), ax); z = np.where(z > 1745, 1745 + (z - 1745) * .885, z) + 2.6 * smooth(1710, 1678, z) * smooth(1565, 1600, z)
    mo = np.exp(-(np.maximum(abs(z - 1654.6) - 7, 0) / 6) ** 2) * smooth(44, 28, ax) * (y < -128); ax = ax * (1 - .10 * mo)
    no = np.exp(-(np.maximum(abs(z - 1684) - 8, 0) / 7) ** 2) * smooth(27, 17, ax) * (y < -150); ax = ax * (1 - .085 * no); ear = smooth(-84, -74, y) * smooth(-10, -24, y) * smooth(1664, 1676, z) * smooth(1756, 1744, z); ax = np.where(ax > 65, 65 + (ax - 65) * (1 - .16 * ear), ax); return np.c_[np.sign(x) * ax, y, z]
# half widths of the face seen from the front, in distances between the eyes, at depths below the eye line: a long, lean oval
IPD = 60.6; EYEZ = 1722.
OVAL = np.array([(-1.3, .99), (-1.15, 1.06), (-1.0, 1.105), (-.7, 1.15), (-.3, 1.17), (0, 1.17), (.35, 1.155), (.6, 1.125), (.85, 1.085), (1.05, 1.05), (1.2, 1.015), (1.35, .97), (1.5, .91), (1.62, .80), (1.72, .67), (1.82, .49)])
def oval(P):
    x, y, z = P.T; ax = abs(x); zz = np.arange(1606, 1807, 3.); f = []
    for c in zz: m = (abs(z - c) < 3.2) & (y < np.interp(c, [1606, 1640, 1690], [-92, -66, -58])); f.append(ax[m].max() if m.sum() > 3 else np.nan)
    f = np.array(f); ok = ~np.isnan(f); f = np.interp(zz, zz[ok], f[ok]); t = np.interp((EYEZ - zz) / IPD, *OVAL.T) * IPD
    from scipy.ndimage import gaussian_filter1d as G1
    k = G1(t / f, 1.3, mode="nearest"); k = np.interp(z, zz, k); lo = smooth(1600, 1612, z) * smooth(1812, 1792, z); k = 1 + (k - 1) * lo; h = np.interp(z, zz, f)
    w = smooth(.30, .85, ax / h) * smooth(-26, -64, np.where(z < 1660, y + .30 * (1660 - z), y)); return np.c_[x * (1 + (k - 1) * w), y, z]
MOVES = [((0, -182, 1681), (10, 9, 7), (0, 2.6, 1.6)), ((0, -168, 1674), (13, 12, 6), (0, 0, 2.0)), ((0, -172, 1703), (5, 9, 9), (0, -.9, 0)), ((9.5, -165, 1707), (4.5, 9, 13), (-.9, .4, 0)),      # tip lifted a little, slight bump on a straight bridge
 ((14.5, -161, 1684), (4, 7, 6), (.2, -.5, .6)), ((9.5, -173, 1686), (3, 7, 5), (-.5, .7, 0)),                                          # wings and the crease before them
 ((26, -160, 1739), (22, 14, 6.5), (0, -1.9, -1.2)), ((40, -148, 1735), (12, 12, 6), (.4, -1.2, -1.0)), ((0, -165, 1737), (9, 10, 7), (0, -.7, 0)),      # brow ridge over deep-set eyes
 ((30, -152, 1722), (17, 13, 10), (0, 1.7, 0)), ((13, -154, 1722), (6, 9, 8), (0, 1.1, 0)),                                              # the lids go back with the eyeballs
 ((30.5, -151, 1729.6), (13, 9, 3.6), (0, -.2, 3.5)), ((31, -150, 1712.8), (17, 9, 4.2), (0, -.3, .2)), ((47, -141, 1721), (7, 9, 5), (.3, 0, -.6)),      # upper lid clears the pupil, outer corners slope a little
 ((50, -122, 1698), (13, 16, 9), (.8, -1.5, .6)), ((46, -124, 1668), (13, 18, 14), (-.4, 1.8, 0)),                                         # cheekbones, flat lean cheeks under them
 ((0, -165, 1661), (17, 10, 3.4), (0, .8, -1.2)), ((0, -164, 1642), (17, 10, 4), (0, .5, 1.7)), ((0, -159, 1635), (14, 9, 5), (0, .9, .6)),      # lips a little thinner, dip above the chin
 ((0, -160, 1617), (13, 13, 9), (0, -1.6, 0)), ((0, -128, 1600), (30, 24, 10), (0, 0, 4.6)), ((0, -104, 1598), (30, 22, 13), (0, 1.0, 3.2)), ((36, -92, 1614), (16, 26, 11), (-.5, 1.0, 2.2))]      # chin forward, nothing hangs under it
JAW = [((58, -62, 1650), (16, 24, 13), (.6, 0, -7.0)), ((56, -68, 1642), (15, 25, 10), (8.4, 0, 0)), ((44, -98, 1630), (15, 24, 10), (4.4, 0, -1.5)), ((63, -58, 1665), (12, 26, 10), (-3.6, 0, 0)), ((60, -46, 1677), (12, 16, 7), (2.4, 0, 0))]      # the corner of the jaw sits at the height of the lower lip
CREASE = [(17.5, -158, 1690), (23.5, -154, 1683.5), (30, -148, 1674), (35, -141, 1663), (37.5, -135, 1652)]
def bumps(P, L, up=False):
    D = np.zeros_like(P); L = [((c[0], c[1], UPZ(c[2])), r, d) for c, r, d in L] if up else L
    for c, r, d in L:
        for sg in ((1, -1) if c[0] else (1,)): D += np.exp(-(((P - np.array(c) * [sg, 1, 1]) / np.array(r)) ** 2).sum(1))[:, None] * np.array(d) * [sg, 1, 1]
    return D
SIDE = np.array([(1618, 45), (1626, 50.5), (1632, 54.4), (1638, 57.6), (1644, 60.1), (1650, 61.8), (1658, 63), (1671, 63.8), (1684, 64.3), (1698, 65.5)])      # half width of the jaw by height
def even(P):   # one calm line from the ear to the corner of the jaw: the few vertices there lie on a smooth surface, without dent or bulge
    x, y, z = P.T; ax = abs(x); t = np.interp(z, *SIDE.T) - np.interp(z, [1630, 1670], [6.2, 4.2]) * (np.maximum(-74 - y, 0) / 26) ** 2 - 1.2 * (np.maximum(y + 60, 0) / 20) ** 2; e = ax - t
    g = smooth(-107, -94, y) * smooth(-32, -46, y) * smooth(1620, 1630, z) * smooth(1692, 1676, z) * smooth(8.5, 6, abs(e)) * np.where((z > 1671) & (e > 1.5), 0, 1) * (ax > 40); P = P.copy(); P[:, 0] -= np.sign(x) * e * .92 * g; return P
def fold(P, L, depth, rise, wide=3.6):   # a soft line from the nose wing down beside the mouth: a groove, and the cheek standing a little proud of it
    s = np.where(P[:, 0] < 0, -1., 1.); Q = np.c_[abs(P[:, 0]), P[:, 1:]]; d, t = polyd(Q, L); out = np.array([.62, -.72, .30]) * np.c_[s, 1 + 0 * s, 1 + 0 * s]; side = Q[:, 0] - np.interp(-Q[:, 2], [-l[2] for l in L], [l[0] for l in L]); en = smooth(-.02, .15, t) * smooth(1.02, .7, t)
    return (en * (-depth * np.exp(-(d / wide) ** 2) * (1.25 - .6 * t) + rise * np.exp(-((side - 8) / 6) ** 2 - (np.maximum(d - 14, 0) / 4) ** 2) * (side > 0)) * (Q[:, 1] < -118))[:, None] * out
def resculpt(V, sel):
    sel = V[:, 2] > 1.55; P = reproportion(V[sel] * 1000); P = P + bumps(P, MOVES); P = oval(P); P = even(P + bumps(P, JAW)); P = P + fold(P, CREASE, .7, .5); V = V.copy(); V[sel] = P / 1000; V = V + face_units(REST, V.shape); V[sel] = fourth(third(refine(V[sel] * 1000))) / 1000; V = meet(V); PRE["V"] = V.copy(); V[sel] = F5.fifth(V[sel] * 1000) / 1000; V = F5.sixth(F5.lids(F5.calm(V * 1000))) / 1000; PRE["rim"] = V.copy(); PRE['open'] = 1; return F5.open_fold(F5.lids6(V * 1000)) / 1000
PRE = {}      # the head before the last step (face_him.py)
NOSE_LINE = np.array([(1678, -177.5), (1682, -182.6), (1686, -184.6), (1690, -184.4), (1696, -182.2), (1704, -177.8), (1712, -172.6), (1720, -167.4), (1726, -164.8), (1734, -164.6)])      # his profile from under the tip to between the brows: long and straight, the tip looks a little down
def refine(P):   # second round of proportions
    x, y, z = P.T.copy(); s = np.sign(x); ax = abs(x); fr = smooth(-118, -130, y)
    # lips a quarter thinner, level at rest
    zl = CLOSED0(x); w = np.exp(-(np.maximum(abs(z - zl) - 7, 0) / 5) ** 2) * smooth(36, 26, ax) * smooth(-134, -141, y); z = z - (z - zl) * .24 * w
    # nose: bridge filled to a straight line, tip lower, wings wider
    z = z - 2.6 * np.exp(-(x / 9) ** 2 - ((z - 1682) / 7) ** 2) * smooth(-158, -168, y) - 1.2 * np.exp(-((ax - 13) / 6) ** 2 - ((z - 1681) / 6) ** 2) * smooth(-148, -156, y)
    m = (ax < 3) & (y < -140); zs = np.arange(1676, 1737, 2.); f = np.array([y[m & (abs(z - c) < 2.6)].min() if (m & (abs(z - c) < 2.6)).any() else np.nan for c in zs]); ok = ~np.isnan(f); f = np.interp(zs, zs[ok], f[ok])
    dy = np.interp(z, NOSE_LINE[:, 0], NOSE_LINE[:, 1]) - np.interp(z, zs, f); y = y + dy * np.exp(-(ax / np.interp(z, [1684, 1700, 1722], [9., 8.5, 9.5])) ** 2) * smooth(1674, 1680, z) * smooth(1737, 1728, z) * smooth(-138, -150, y)
    q = np.exp(-((z - 1684) / 8) ** 2) * smooth(-142, -152, y) * smooth(7, 13, ax) * smooth(30, 21, ax); ax = ax + 2.3 * q
    y = y + smooth(-150, -160, y) * (.5 * np.exp(-((ax - 9.5) / 3.6) ** 2 - ((z - 1689) / 7) ** 2) + .8 * np.exp(-((ax - 11.5) / 2.8) ** 2 - ((z - 1681) / 5) ** 2)) + .8 * smooth(-166, -174, y) * smooth(3, 8, ax) * np.exp(-((z - 1682) / 8) ** 2); ax = ax - .5 * np.exp(-((ax - 9) / 4.5) ** 2 - ((z - 1705) / 14) ** 2) * smooth(-150, -158, y)      # tip and wings stand apart, a high ridge
    # chin: lower by a tenth of the distance between the eyes, broad and flat underneath
    z = z - 3.6 * smooth(1646, 1622, z) * smooth(1560, 1598, z); P = np.c_[s * ax, y, z]
    P = P + bumps(P, [((17, -150, 1610), (10, 22, 9), (1.6, -.8, -2.2)), ((33, -128, 1619), (12, 22, 11), (2.6, -.8, -1.2)), ((0, -164, 1622), (14, 10, 10), (0, 1.0, 0)),
        ((30, -152, 1722), (18, 14, 10), (0, 2.2, 0)), ((13, -154, 1722), (6, 9, 8), (0, 1.4, 0)),      # lids go back with the eyeballs
        ((36, -153, 1731.5), (15, 10, 4.5), (.2, -.6, -1.9)), ((30, -158, 1737), (22, 11, 7), (0, -.8, -1.6)),      # the fold hangs over the lid, the ridge of the brow above it
        ((47, -122, 1672), (12, 16, 11), (-.8, 1.6, 0)), ((52, -122, 1700), (12, 16, 8), (.8, -.8, 0))])      # hollow under the cheekbone
    return P
# third round, front view: face shorter below the eyes, jaw one soft arc, lower skull, slimmer nose
LIFT = [[1556, 1600, 1612, 1640, 1656, 1676, 1690, 1712], [0, 6.6, 7.2, 5.8, 5.0, 4.6, 3.0, 0]]
def UPZ(z): return z + np.interp(z, *LIFT)      # heights noted before this round -> where they are now (mm)
JC = 1665.; JAWR = [[0, 10, 24, 39, 55, 67, 85, 100], [51.0, 51.6, 53.6, 56.8, 59.8, 62.2, 63.6, 64.6]]      # the edge of chin and jaw seen from the front: angle from straight down, distance from the middle of the mouth
JAW0 = [[0, 10, 20, 30, 40, 50, 57, 63, 68, 74, 85, 100], [50.5, 51.5, 52.3, 52.3, 53., 55., 58., 60.3, 61., 61.4, 62.7, 64.5]]
def third(P):
    x, y, z = P.T.copy(); s = np.sign(x); ax = abs(x); w = smooth(-12, -58, y); z = z + (UPZ(z) - z) * w
    u = np.clip(z - 1778, 0, None); z = z - 18.5 * (u / 67) ** 1.55      # the crown sits lower
    y = np.where(y > 10, y - 5.5 * smooth(10, 58, y) * smooth(1690, 1730, z), y)
    e = np.sqrt((ax / 80) ** 2.6 + (abs(y + 40) / 118) ** 2 + (np.clip(z - 1762, 0, None) / 63.5) ** 2); k = 1 + (1 / np.maximum(e, 1) ** .9 - 1) * smooth(1764, 1784, z); ax = ax * k; y = -40 + (y + 40) * k; z = 1762 + (z - 1762) * k      # a round dome, no corners
    P = np.c_[s * ax, y, z]
    # the outline of chin and jaw
    q = np.hypot(ax, z - JC); th = np.degrees(np.arctan2(ax, JC - z)); k = np.interp(th, *JAWR) / np.interp(th, *JAW0); f = q / np.interp(th, *JAW0); m = smooth(.42, .92, f) * np.exp(-(np.maximum(f - 1.04, 0) / .30) ** 2) * smooth(-34, -62, y) * smooth(112, 86, th); k = 1 + (k - 1) * m; ax = ax * k; z = JC + (z - JC) * k; P = np.c_[s * ax, y, z]
    P = P + bumps(P, THIRD); x, y, z = P.T.copy(); ax = abs(x)
    # nose: wings and tip slimmer, softer from the ridge to the sides, the tip a little below the wings
    g = np.exp(-(np.maximum(abs(z - 1688) - 8, 0) / 6) ** 2) * smooth(-146, -153, y) * smooth(27, 19, ax); ax = ax * (1 - .105 * g); g = np.exp(-(np.maximum(abs(z - 1691) - 6, 0) / 6) ** 2) * smooth(-163, -171, y); ax = ax * (1 - .10 * g)
    g = np.exp(-(np.maximum(abs(z - 1709) - 9, 0) / 7) ** 2) * smooth(-147, -153, y) * smooth(1, 6, ax) * smooth(30, 18, ax); ax = ax * (1 - .17 * g); y = y + .8 * smooth(-164, -172, y) * np.exp(-((ax - 5) / 3) ** 2 - ((z - 1690) / 10) ** 2)      # the ridge falls off to the sides without an edge
    ax = np.where(ax > 48, 48 + (ax - 48) * (1 + .13 * np.exp(-((z - 1690) / 30) ** 2) * smooth(-40, -75, y)), ax)      # wide cheekbones
    return np.c_[s * ax, y, z]
THIRD = [((0, -178, 1684), (7, 12, 5), (0, .3, -1.9)), ((14, -160, 1682), (5, 9, 5), (0, .2, 1.1)), ((9, -178, 1690), (4, 7, 8), (-.4, 1.0, 0)), ((7.5, -172, 1702), (4, 7, 11), (0, .9, 0)), ((9.5, -174, 1681), (4.5, 7, 4.5), (-.5, .7, 1.2)), ((17, -158, 1684), (4, 7, 5), (-.6, .3, .5)),      # nose
 ((47, -120, 1676), (15, 20, 13), (.8, -1.9, 0)), ((52, -118, 1684), (12, 18, 9), (1.0, -3.2, 0)), ((40, -128, 1656), (15, 18, 12), (.4, -1.3, 0)), ((52, -105, 1650), (13, 22, 12), (.8, -.8, 0)), ((45, -130, 1669), (14, 16, 13), (1.0, -2.3, 0)), ((40, -138, 1651), (13, 14, 10), (.5, -1.3, 0)),      # the cheek runs down smoothly, no hollow, no plane
 ((22, -150, 1622), (12, 16, 9), (0, -.6, 0)), ((0, -160, 1617), (12, 12, 6), (0, -.6, 0)), ((27, -150, 1660), (8, 10, 6), (0, 0, .75)), ((0, -168, 1654), (17, 8, 3.6), (0, -1.3, -.5)), ((0, -168, 1663.5), (13, 8, 2.8), (0, -.7, .5)),      # corners of the mouth up a touch, fuller lips
 ((13, -158, 1735), (8, 12, 7), (0, .7, 1.7)), ((30, -156, 1737), (22, 12, 7), (0, .8, .5))]      # the inner brow eases: friendly at rest
# fourth round: jaw tapers from a higher corner, slimmer nose with a round bridge, brow bone over deep-set eyes
FOURTH = [((30, -157, 1737), (25, 14, 7), (0, -.3, -2.3)), ((10, -163, 1735), (10, 12, 7), (0, -.3, -1.6)), ((5, -179, 1684), (4, 8, 5), (1.0, -.7, 0)), ((0, -172, 1679), (6, 14, 5), (0, 0, 1.7)), ((13, -163, 1737), (11, 10, 7), (0, -1.3, -.3)), ((32, -157, 1736), (17, 11, 6), (0, -1.9, -.9)), ((47, -143, 1733), (9, 12, 6), (.5, -1.2, -1.0)),      # brow bone
 ((13, -155, 1723), (6, 8, 8), (0, 1.3, 0)), ((31, -152, 1731), (15, 8, 3.4), (0, -.7, -.6)), ((31, -151, 1716.5), (15, 8, 3.8), (0, -.3, 1.2)),      # sunk inner corner, fuller fold over the lid
 ((0, -180, 1685), (15, 14, 8), (0, .3, 2.0)), ((0, -185, 1686), (6, 6, 6), (0, .9, .3)), ((12.5, -162, 1696.5), (4.5, 9, 3), (-.8, .9, 0)), ((14, -160, 1688), (4, 7, 4.5), (.7, -.5, .2)), ((9.8, -172, 1687), (2.2, 7, 5), (-.5, .9, 0)),      # tip a little higher, no ball, a soft crease over the wings
 ((0, -162, 1643), (17, 10, 4.5), (0, 1.9, 0)), ((0, -165, 1625), (12, 12, 8), (0, -1.5, 0)), ((22, -150, 1632), (8, 12, 10), (0, 1.3, 0)),      # hollow under the lip, pad of the chin
  ((51, -120, 1699), (11, 14, 7), (.6, -.9, .3))]      # flat under the cheekbone
def even_out(P, w, r, k=24):   # smooths a patch of skin: every point moves towards the middle of its neighbours
    m = np.nonzero(w > .01)[0]; n = np.nonzero(np.linalg.norm(P - P[m].mean(0), axis=1) < np.linalg.norm(P[m] - P[m].mean(0), axis=1).max() + 9)[0]; d, i = HR.cKDTree(P[n]).query(P[m], k=k); g = np.exp(-(d / r) ** 2); q = (P[n][i] * g[..., None]).sum(1) / g.sum(1)[:, None]; P = P.copy(); P[m, 1] += w[m] * (q - P[m])[:, 1]; return P
BRIDGE = [[0, 2.9, 4.7, 6.4, 8.1, 9.9, 11.9, 14], [0, .35, 1.5, 3.9, 7.4, 11.3, 15., 18.]]      # how the nose falls off to the sides (mm)
def fourth(P):
    x, y, z = P.T.copy(); s = np.sign(x); ax = abs(x); q = np.hypot(ax, z - JC); th = np.degrees(np.arctan2(ax, JC - z)); f = q / np.interp(th, *JAWR)
    k = 1 + (.050 * np.exp(-((th - 72) / 13) ** 2) * smooth(-34, -56, y) - .135 * np.exp(-((th - 43) / 14) ** 2)) * smooth(.45, .92, f) * np.exp(-(np.maximum(f - 1.04, 0) / .28) ** 2) * smooth(-128, -100, y) * smooth(-22, -52, y); ax = ax * k; z = JC + (z - JC) * k
    z = z - 3.5 * smooth(60, 64.5, ax) * smooth(-90, -78, y) * smooth(4, -12, y) * smooth(1655, 1668, z) * smooth(1768, 1748, z)      # ears a little lower
    g = np.exp(-(np.maximum(abs(z - 1688) - 7, 0) / 7) ** 2) * smooth(-145, -152, y) * smooth(26, 18, ax); ax = ax * (1 - .085 * g)
    P = np.c_[s * ax, y, z]; P = P + bumps(P, FOURTH); x, y, z = P.T.copy(); ax = abs(x)
    m = (ax < 1.2) & (y < -150); zs = np.arange(1680, 1736, 2.); f = np.array([y[m & (abs(z - c) < 3)].min() for c in zs]); g = np.interp(z, zs, np.convolve(np.pad(f, 1, mode="edge"), [.25, .5, .25], "valid")) + np.interp(ax, *BRIDGE); w = (.62 * smooth(1682, 1688, z) + .38 * smooth(1690, 1698, z)) * smooth(1732, 1722, z) * smooth(13.5, 9, ax) * smooth(-138, -146, y); y = y - np.maximum(y - g, 0) * w      # a bridge with a rounded front, not a blade
    P = np.c_[x, y, z]; return even_out(P, .85 * smooth(13, 8, abs(x)) * smooth(-150, -156, y) * smooth(1690, 1696, z) * smooth(1732, 1722, z), 3.6)
def meet(V):   # the lips lie on one another all along
    P = V * 1000; x, y, z = P.T; zl = CLOSED(x); g = z - zl; w = smooth(32, 28, abs(x)) * (y < -134) * np.exp(-(g / 2.4) ** 2); V = V.copy(); V[:, 2] -= np.sign(g) * np.minimum(abs(g), .85) * w / 1000; return V
EYE_BACK = .0040      # his eyes are deep-set
# expressions, from the base mesh's own muscle shapes: at rest relaxed closed lips with a hint of a smile; SMILE is what the full smile adds (a morph target, see build_couple.py)
REST = {"mouth-retraction": .10, "eye-left-opened-up": .24, "eye-right-opened-up": .24}
SMILE = {"mouth-upward-retraction": .46, "mouth-depression-retraction": .17, "mouth-corner-puller": .20, "mouth-retraction": .22, "mouth-elevation": .16, "eye-left-slit": .05, "eye-right-slit": .05}
def face_units(mix, shape):
    import gzip; D = np.zeros(shape); d = pathlib.Path(bpy.utils.user_resource("EXTENSIONS")) / "user_default/mpfb/data/targets/expression/units/caucasian"
    for k, w in mix.items():
        for l in gzip.open(d / f"{k}.target.gz", "rt"):
            q = l.split()
            if len(q) == 4 and q[0][0] != "#": D[int(q[0])] += np.array([float(q[1]), -float(q[3]), float(q[2])]) * .1 * GROW * w
    return D
GRIN = dict(corner=(27.8, 1664.6), upper=1662.3, lower=1654.5)      # what shows of the full smile (mm): corners, middle of the upper and of the lower lip
def mouth_gap(P, faces):   # upper and lower edge of the open mouth across, seen from the front
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; b = BVHTree.FromPolygons(P.tolist(), faces); X = np.arange(0, 34, 1.); zs = np.arange(1645, 1677, .2); up, lo = [], []
    for x in X:
        y = np.array([(b.ray_cast(Vector((x + .01, -300, z)), Vector((0, 1, 0)))[0] or Vector((0, 0, 0))).y for z in zs]); g = np.nonzero((y > -160 + 17.5 * (x / 26) ** 2 + 3.) & (abs(zs - 1661) < 9))[0]
        if len(g) > 1: up.append(zs[g].max()); lo.append(zs[g].min())
        else: break
    n = len(up); c = float(up[-1] + lo[-1]) / 2; return X[:n], np.array(up), np.array(lo), n - .3, c
def mouth7(Q):
    """last step of the smile, on the finished smiling head (mm): the opening is led onto a drawn shape. The edge of the upper lip runs almost straight, the corners stand hardly higher than its middle, the lower lip hangs in a full bow, so that the upper teeth show in full"""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; b = BVHTree.FromPolygons(Q.tolist(), BODY["faces"]); X = np.arange(0, 40, 1.); zs = np.arange(1645, 1676, .2); up, lo = [], []
    for x in X:
        g = np.nonzero([(b.ray_cast(Vector((x + .01, -300, z)), Vector((0, 1, 0)))[0] or Vector((0, 0, 0))).y > -105 for z in zs])[0]      # the open mouth: a look in from the front meets the nape
        if len(g) > 1: up.append(zs[g].max()); lo.append(zs[g].min())
        else: break
    n = len(up); up, lo, X = np.array(up), np.array(lo), X[:n]; xc, zc = n - .3, (up[-1] + lo[-1]) / 2; print("## mouth open", "x", xc, "corner", round(zc, 1), "up", up[::4].round(1), "lo", lo[::4].round(1), flush=True); G = GRIN7M; ZC, U0, L0 = G["corner"], G["upper"], G["lower"]
    x, y, z = Q.T; ax = abs(x); k = np.clip(ax / xc, 0, 1); zu, zl = np.interp(ax, np.r_[X, xc], np.r_[up, zc]), np.interp(ax, np.r_[X, xc], np.r_[lo, zc]); ZU = U0 + (ZC - U0) * k ** 2.2 + G["bow"] * np.sin(np.pi * k) ** 2; ZL = L0 + (ZC - L0) * k ** 2.7
    gap = np.maximum(zu - zl, .05); t = np.clip((z - zl) / gap, 0, 1); inner = ZL + t * (ZU - ZL); above, below = np.maximum(z - zu, 0), np.maximum(zl - z, 0)
    z2 = np.where(z > zu, z + (ZU - zu) * np.exp(-(above / 9) ** 2), np.where(z < zl, z + (ZL - zl) * np.exp(-(np.maximum(below - 3, 0) / 13) ** 2), inner)); w = smooth(-108, -130, y) * smooth(56, 30, ax)
    D = np.zeros_like(Q); D[:, 2] = (z2 - z) * w; return D
GRIN7M = dict(corner=1664.6, upper=1659.9, lower=1652.9, bow=.2)
def smile_delta(V):   # metres, for the vertices of the base mesh as they stand; the cheeks rise with the corners of the mouth, the lower lids with the cheeks
    if len(PRE.get("V", ())) == len(V): V = PRE["V"]      # drawn on the head as it was before the last step
    D = face_units(SMILE, V.shape) * 1000; P = V * 1000; D += bumps(P, [((41, -137, 1695), (20, 26, 15), (1.6, -4.4, 5.4)), ((33, -152, 1715), (18, 11, 5.5), (0, -.1, 2.4)), ((48, -120, 1668), (15, 20, 15), (2.0, -3.0, 1.6)), ((49, -114, 1683), (14, 22, 12), (1.6, -5.0, 1.0)), ((0, -178, 1688), (18, 14, 9), (0, .2, .4)), ((17, -160, 1688), (7, 12, 8), (1.3, .3, 1.2)), ((40, -144, 1732), (18, 14, 7), (0, -.4, -.5)), ((36, -142, 1693), (13, 16, 9), (.5, -2.4, .6))])
    # the opening is led onto the drawn shape: upper lip almost straight, corners wide, the lower lip a flat bow
    Q = P + D; X, up, lo, xc, zc = mouth_gap(Q, BODY["faces"]); x, y, z = Q.T; ax = abs(x); XC, ZC = GRIN["corner"]; k = np.clip(ax / xc, 0, 1); zu, zl = np.interp(ax, np.r_[X, xc], np.r_[up, zc]), np.interp(ax, np.r_[X, xc], np.r_[lo, zc]); ZU = GRIN["upper"] + (ZC - GRIN["upper"]) * k ** 2 - 1.3 * np.sin(np.pi * k ** .8) ** 1.2; ZL = GRIN["lower"] + (ZC - GRIN["lower"]) * k ** 4.2
    gap = np.maximum(zu - zl, .05); t = np.clip((z - zl) / gap, 0, 1); inner = ZL + t * (ZU - ZL); above, below = np.maximum(z - zu, 0), np.maximum(zl - z, 0)
    z2 = np.where(z > zu, z + (ZU - zu) * np.exp(-(above / 9) ** 2), np.where(z < zl, z + (ZL - zl) * np.exp(-(below / 11) ** 2), inner)); w = smooth(-112, -132, y) * smooth(50, 27, ax) * np.exp(-(np.maximum(abs(z - 1661) - 14, 0) / 8) ** 2)
    D[:, 2] += (z2 - z) * w; D[:, 0] += np.sign(x) * (XC - xc) * np.clip(ax / xc, 0, 1) * smooth(58, 30, ax) * w; D[:, 1] += 1.6 * np.exp(-((z - ZU) / 7) ** 2) * smooth(30, 16, ax) * w      # the upper lip draws tight over the teeth
    k = np.nonzero((P[:, 2] > 1590) & (P[:, 2] < 1716) & (P[:, 1] < -70) & (abs(P[:, 0]) < 75) & BODY["skin"])[0]; t = HR.cKDTree(P[k]); far = HR.cKDTree(P[BODY["lips"]]).query(P[k])[0]; w = .70 * smooth(3, 10, far) * smooth(1714, 1704, P[k, 2]); d, i = t.query(P[k], k=30); g = np.exp(-(d / 4.) ** 2); D[k] += w[:, None] * ((D[k][i] * g[..., None]).sum(1) / g.sum(1)[:, None] - D[k])      # skin glides: no sharp creases beside the mouth
    D = D + fold(P, FOLD, .7, .9, 6.0); return (D + (F5.smile_field(P) + F5.smile6(P + F5.field(P)) if F5.ON else 0)) / 1000
# lines a real smile draws, cut into the finished mesh (mm, front view of the smiling face): nose wing round the corner of the mouth, a second one further out, one under the eye
LINES = [([(16.2, 1691.5), (21.8, 1686.8), (30, 1681.4), (37.8, 1675), (42.2, 1667), (42.8, 1659), (40.4, 1650.5)], 2.6, 2.6, 1.9, 6.5, .08, .62),
 ([(49.5, 1684), (53, 1675), (53, 1664), (49, 1652), (42.5, 1643)], .95, 3.0, .6, 6., .26, .60), ([(15, 1713.5), (22, 1709.6), (31, 1708), (40, 1708.6), (48, 1711)], .95, 1.7, .6, -4.5, .25, .6)]      # points, depth, width, rise beside it and how far off, where along the line it is deepest
# the folds beside the mouth: from the wing of the nose out and down, past the corner of the mouth with a finger's width of cheek between, and on towards the chin; a fainter bracket in the cheek outside it
LINES7 = [([(18.0, 1691.5), (24.5, 1686.5), (31.5, 1679), (38., 1670), (41.8, 1661), (42.3, 1652), (40.2, 1642)], 3.3, 3.5, 1.9, 8.5, .02, .62), ([(50., 1686), (55, 1675), (56.5, 1663), (54, 1650), (48, 1639)], 1.0, 2.6, .7, 6., .26, .60)]
def lip_lift(Q):   # the middle of the upper lip comes up to the height of the corners and thins, so its edge runs nearly straight over the teeth (m, on the smiling head)
    x, y, z = (Q * 1000).T; D = np.zeros_like(Q); D[:, 2] = 1.35 * np.exp(-(x / 17) ** 2) * smooth(1655, 1659, z) * np.interp(z, [1662, 1667, 1673], [1, .42, 0]) * smooth(-118, -132, y) / 1000; return D
def smile_fine(Y, Q):   # Y, Q: finished vertices at rest and smiling (m); extra offset at a full smile
    P = Q * 1000; D7 = _lines(P, LINES7)
    if F5.ON: y_ = F5.unwarp(Y * 1000); P = P - (Y * 1000 - y_) - F5.smile_field(y_)      # LINES are drawn on the smile before the last step, LINES7 on the finished one
    return D7 + _lines(P, LINES[2:]) + lip_lift(Q)
def _lines(P, LINES):
    D = np.zeros_like(P); s = np.where(P[:, 0] < 0, -1., 1.); m = np.nonzero((P[:, 1] < -92) & (P[:, 2] > 1636) & (P[:, 2] < 1724) & (abs(P[:, 0]) < 64) & (abs(P[:, 0]) > 8))[0]; A = np.c_[abs(P[m, 0]), P[m, 1:]]
    t2 = HR.cKDTree(A[:, [0, 2]])
    for L, dep, wide, rise, off, a, b in LINES:
        from scipy.interpolate import CubicSpline
        L = np.array(L, float); u = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; C = CubicSpline(u / u[-1], L)(np.linspace(0, 1, 60)); C = np.c_[C[:, 0], [np.percentile(A[j, 1], 25) for j in t2.query(C, k=6)[1]], C[:, 1]]; C[:, 1] = np.convolve(np.pad(C[:, 1], 6, mode="edge"), np.ones(13) / 13, "valid")
        d, i = HR.cKDTree(C).query(A); T = np.gradient(C[:, [0, 2]], axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; e = A - C[i]; side = -T[i, 1] * e[:, 0] + T[i, 0] * e[:, 2]; side = np.sign(side) * d; t = i / 59.; en = smooth(-.02, a, t) * smooth(1.0, b, t) * ((i > 0) | (d < 3)) * ((i < 59) | (d < 3))
        D[m] += (en * (-dep * np.exp(-(d / wide) ** 2) + rise * np.exp(-((side - off) / (abs(off) * .8)) ** 2) - (.35 * dep * np.exp(-((side + 6) / 5) ** 2) if off > 6 else 0)))[:, None] * HR.unit(np.c_[.50 * s[m], -.80 * np.ones(len(m)), .22 * np.ones(len(m))])
    return D / 1000
# ---------------------------------------------------------------- closed eyes: the upper lid is drawn down over the eyeball as a smooth, full lid, sculpted, not turned
class Lids:
    """rows of the two lids of both eyes, read off the resting shape; close() gives the offsets for any state of the face"""
    def __init__(s, V, faces, eyeC, R):
        import heapq; s.R = R * 1000; s.eyes = {}; nb = {}
        for f in faces:
            for a, b in zip(f, list(f[1:]) + [f[0]]): nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
        nv = np.zeros_like(V)
        for f in faces:
            if abs(V[f[0], 0]) < .08 and abs(V[f[0], 2] - 1.72) < .06: nv[list(f)] += np.cross(V[f[2]] - V[f[0]], V[f[-1]] - V[f[1]])
        for k, sg in (("L", 1), ("R", -1)):
            c = np.array(eyeC[k]) * 1000; P = (V * 1000 - c) * [sg, 1, 1]; r = np.linalg.norm(P, axis=1); near = np.array(sorted(nb)); near = near[(r[near] < 48) & (P[near, 1] < 2)]; ok = set(near.tolist())
            def walk(seeds, block):
                d = {i: 0. for i in seeds}; h = [(0., i) for i in seeds]; heapq.heapify(h)
                while h:
                    q, i = heapq.heappop(h)
                    if q > d[i] or q > 26: continue
                    for j in nb[i]:
                        if j in ok and j not in block:
                            w = q + float(np.linalg.norm(P[i] - P[j]))
                            if w < d.get(j, 1e9): d[j] = w; heapq.heappush(h, (w, j))
                return d
            rim = [i for i in near if s.R + .35 < r[i] < s.R + 1.45 and abs(np.degrees(np.arctan2(P[i, 2], -P[i, 1]))) < 32 and -16 < P[i, 0] < 17.5]; x = P[rim, 0]; z = P[rim, 2]; mid = np.poly1d(np.polyfit(x, z, 3)); inner = {i for i in near if r[i] <= s.R + .35}
            inner |= {i for i in near if i not in set(rim) and r[i] < s.R + 7 and (nv[i] * (V[i] * 1000 - c)).sum() < 0}      # the lining of the socket faces the eyeball
            out = walk(rim, inner); ins = walk(rim, {i for i in out if i not in set(rim)}); up = [i for i in rim if P[i, 2] > mid(P[i, 0])]; lo = [i for i in rim if P[i, 2] <= mid(P[i, 0])]
            du, dl = walk(up, inner | set(lo)), walk(lo, inner | set(up)); s.eyes[k] = dict(c=c, sg=sg, up=up, lo=lo, U={i: d for i, d in du.items() if d <= dl.get(i, 1e9)}, L={i: d for i, d in dl.items() if d < du.get(i, 1e9)}, I={i: d for i, d in ins.items() if i in inner and d < 15}, mid=mid)
    def reread(s, V):   # rows found on one shape (before the opening was set), used on another: only the line between the lids is read again
        for e in s.eyes.values(): q = (V * 1000 - e["c"]) * [e["sg"], 1, 1]; u, l = (np.poly1d(np.polyfit(q[e[k], 0], q[e[k], 2], 3)) for k in ("up", "lo")); e["mid"] = lambda x, u=u, l=l: (u(x) + l(x)) / 2
    def close(s, V, t=1., sag=3.0):
        D = np.zeros_like(V); R = s.R; SM = 12.5
        for e in s.eyes.values():
            P = (V * 1000 - e["c"]) * [e["sg"], 1, 1]; ph = np.degrees(np.arctan2(P[:, 2], -P[:, 1])); rho = np.hypot(P[:, 1], P[:, 2]); fit = lambda ids, a, n=4: np.poly1d(np.polyfit(P[ids, 0], a[ids], n)); fu, fl = fit(e["up"], ph), fit(e["lo"], ph); x0, x1 = P[e["up"], 0].min(), P[e["up"], 0].max(); shell = lambda x, d: np.sqrt(np.maximum((R + d) ** 2 - x ** 2, 60.)); Q = P.copy()
            env = lambda x: smooth(x0 - 3.6, x0 - .4, x) * smooth(x1 + 1.8, x1 - 1.6, x); cx = lambda x: np.clip(x, x0, x1); ca, cb = (float(fu(q) + fl(q)) / 2 for q in (x0 + .8, x1 - .8)); fc = lambda x: ca + (cb - ca) * (cx(x) - x0) / (x1 - x0) - np.degrees(sag / R) * (1 - ((cx(x) - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2)      # one calm line, hanging a little below the line between the corners
            U = np.array(list(e["U"])); d = np.array([e["U"][i] for i in U]); b = U[(d > SM - 3) & (d < SM + 3)]; fb, rb = fit(b, ph, 3), fit(b, rho, 3); x = P[U, 0]; u = np.clip(d / SM, 0, 1); a0 = (1 - t) * fu(cx(x)) + t * (fc(x) - 3.0) + np.degrees(2.0 / R) * 4 * t * (1 - t) * (1 - ((cx(x) - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2); a1 = fb(np.clip(x, P[b, 0].min(), P[b, 0].max())); r1 = rb(np.clip(x, P[b, 0].min(), P[b, 0].max()))
            a = a0 + (a1 - a0) * u; lid = shell(x, 1.95) + t * 1.5 * np.sin(np.pi * np.clip(u, 0, 1) ** .85) ** 1.2 * (1 - (np.clip(x, -13, 13) / 14) ** 2); k = u ** 2.1; rr = lid + (r1 - lid) * k; w = env(x) * smooth(1.0, .62, u) * smooth(0, .4, t); aa = np.radians(a)
            Q[U, 1] += w * (-rr * np.cos(aa) - P[U, 1]); Q[U, 2] += w * (rr * np.sin(aa) - P[U, 2])
            L = np.array(list(e["L"])); d = np.array([e["L"][i] for i in L]); x = P[L, 0]; a = np.radians(ph[L] + t * (fc(x) - fl(cx(x))) * np.exp(-(d / 5.) ** 2) * env(x)); rr = np.maximum(rho[L], shell(x, 1.1) * (d < 6)); cap = shell(x, 1.25) + 9 * (np.minimum(d, 9) / 9) ** 2; rr = np.where(d < 9, rr + (np.minimum(rr, cap) - rr) * smooth(0, .3, t), rr); Q[L, 1] += env(x) * (-rr * np.cos(a) - P[L, 1]); Q[L, 2] += env(x) * (rr * np.sin(a) - P[L, 2])
            I = np.array(list(e["I"])); d = np.array([e["I"][i] for i in I]); x = P[I, 0]; hi = P[I, 2] > e["mid"](x); a = np.radians(ph[I] + t * np.where(hi, fc(x) - fu(cx(x)) + (np.degrees(2.0 / R) * (1 - ((cx(x) - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2) + 5.0) * 4 * (1 - t), fc(x) - fl(cx(x))) * smooth(14, 3, d) * env(x)); rr = np.minimum(rho[I], shell(x, -.7)); w = env(x) * smooth(15, 11, d) * smooth(0, .3, t); Q[I, 1] += w * (-rr * np.cos(a) - P[I, 1]); Q[I, 2] += w * (rr * np.sin(a) - P[I, 2])
            D += (Q - P) * [e["sg"], 1, 1] / 1000
        return D
LIDS_ = {}
def LIDW(n):   # 1 on the skin of the upper lid that a blink brings out
    w = np.zeros(n)
    for e in LIDS_[0].eyes.values():
        for i, d in e['U'].items(): w[i] = float(smooth(13., 8., d))
    return w
def rims(V, faces, eyeC, R):   # both edges of the open lids drawn clean (m)
    V0 = PRE["rim"] if len(PRE.get("rim", ())) == len(V) else V; L = LIDS_.setdefault(0, Lids(V0, faces, eyeC, R)); up, lo = (np.array(sum((list(e[k]) for e in L.eyes.values()), [])) for k in ("up", "lo")); W = V * 1000
    for _ in range(2): W = F5.even_rim(W, up, lo)
    return W / 1000
def lid_shapes(V, faces, eyeC, R):   # offsets for the export: shut, what half-way needs on top (weight 4c(1-c)), what a smile needs on top (weight c * smile)
    V0 = PRE["rim"] if len(PRE.get("rim", ())) == len(V) else V; L = LIDS_.setdefault(0, Lids(V0, faces, eyeC, R)); L.reread(V); g = smile_delta(V); g = g + F5.grin7((V + g) * 1000, BODY['skin']) / 1000; g = g + mouth7((V + g) * 1000) / 1000; ids_ = [np.array(sum((list(e[k]) for e in L.eyes.values()), [])) for k in ('up', 'lo')]; g = F5.even_rim(F5.lids6((V + g) * 1000, F5.UPS, F5.LOS, ids_, V * 1000), *ids_, rest=V * 1000) / 1000 - V; a = L.close(V)
    for nm_, W_ in (('rest', V + a), ('smile', V + g + L.close(V + g, sag=1.7))): e = L.eyes['L']; q_ = W_[e['up']] * 1000; print('## seam', nm_, np.polyfit((q_[:, 0] - 30.6) / 16, q_[:, 2], 4).round(2), q_[:, 0].min().round(1), q_[:, 0].max().round(1), flush=True)
    return dict(smile=g, shut=a, shutmid=L.close(V, .5) - a * .5, shutsmile=L.close(V + g, sag=1.7) - a)
BODY = {}      # which vertices are skin and which are lips, set by the build
ZT = .0072      # how far the biting edges rise to the sides, as the lower lip does
ARCH = lambda x: -154.6 + .0310 * np.asarray(x, float) ** 2      # front of the upper teeth (mm)
def teeth_build():   # his mouth: separate rounded teeth, gums, tongue, and a closed dark red hollow behind them. Vertices (m), faces, colours (linear)
    vs, fs, cs, k0 = [], [], [], 0; r = np.random.default_rng(4)
    def add(V, F, C):
        nonlocal k0
        vs.append(np.asarray(V, float)); fs.extend([[q + k0 for q in f] for f in F]); cs.append(np.asarray(C, float)); k0 += len(V)
    def grid(a, b, wrap=False): i = np.arange(a * b).reshape(a, b); return np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist()
    X = np.linspace(0, 40, 400); S = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(ARCH(X))))]; at = lambda s: np.interp(s, S, X)
    IV = np.array([.76, .685, .565]); up = [(8.3, 10.5, .60), (6.5, 8.7, 1.85), (7.2, 9.7, .85), (6.4, 8.5, 1.65), (6.2, 8.2, 1.85), (8.8, 7.8, 1.9)]; DROP = 3.6; lo = [(5.3, 7.6, 0), (5.8, 7.6, .1), (6.7, 8.2, -.2), (7.0, 7.4, .3), (7.0, 7.2, .5)]
    for rows, top in ((up, 1), (lo, 0)):
        for sg in (1, -1):
            s0 = .02
            for n_, (w, h, lift) in enumerate(rows):
                w_ = w * r.uniform(.94, 1.06); xm = float(at(s0 + w_ / 2)); s0 += w_ + .02; tx = np.array([1, .052 * xm]); tx = tx / np.hypot(*tx); out = np.array([tx[1], -tx[0]]); yaw = r.normal(0, .05); dep = r.normal(0, .22); lift = lift + (.42 * r.uniform(-1, 1) if n_ < 3 else 0)
                a = np.linspace(-1, 1, 13); a = np.sign(a) * abs(a) ** .75; b = np.linspace(0, 1, 13) ** .85; u, v = np.meshgrid(a, b, indexing="ij")      # v: 0 at the biting edge, 1 at the gum
                nar = (.982 + .016 * smooth(1., .40, v)) * (1 - (.13 if n_ in (0, 1, 3, 4, 5) else .26) * smooth(.22, 0, v) ** 1.4); half = w_ / 2 * nar; edge = (.35 if n_ == 0 else .55 if n_ == 1 else 1.5 if n_ == 2 else .9) * abs(u) ** (2. if n_ != 2 else 1.4) + (1.75 if n_ == 0 else 1.95 if n_ == 1 else 1.6) * abs(u) ** 4.0 * (1 + .35 * u * sg) + (.35 * (1 + u * sg) / 2 if n_ < 2 else 0)
                bul = (1.05 * (1 - abs(u) ** 3.0) - .55 * abs(u) ** 9) - 1.5 * smooth(.10, 0, v) ** 2 - .5 * smooth(.6, 1, v) + .10 * np.cos(u * 7.) * smooth(.75, .1, v) * (n_ < 3); z0 = 1650.5 + lift * .9 + ZT * xm ** 2
                t_ = u * half; zz = z0 + edge * smooth(.5, 0, v) + v * h; zz = zz if top else (1652.6 - DROP - .1 * lift) - (zz - z0); ax = xm + t_ * tx[0] + bul * out[0]; ay = float(ARCH(xm)) + t_ * tx[1] + bul * out[1] + yaw * t_ + dep + (0 if top else 3.4 + .012 * xm ** 2); sd = .92 + .08 * r.random()
                k = sd * (1 - .62 * smooth(.80, 1.0, abs(u))) * (.62 + .38 * smooth(1.02, .72, v)) * np.interp(abs(ax), [0, 8, 13, 16, 19, 22, 25, 31], [1, .98, .90, .76, .56, .34, .18, .08]) * (1 if top else .40); c = IV * (np.array([1, .99, .97]) if n_ != 2 else np.array([.97, .95, .90])) * k[..., None]; c = c * (1 - .10 * smooth(.16, 0, v))[..., None] * (1 - np.array([0, .045, .13]) * float(smooth(4, 20, xm)))
                F = grid(13, 13); F = F if (sg > 0) == bool(top) else [f[::-1] for f in F]; add(np.stack([sg * ax, ay, zz], -1).reshape(-1, 3), F, c.reshape(-1, 3))
        if top: x = np.linspace(-29, 29, 117); v = np.linspace(0, 1, 5); U, W = np.meshgrid(x, v, indexing='ij'); add(np.stack([U, ARCH(U) + .75, 1650.5 + ZT * U ** 2 + 2.6 + 6.5 * W], -1).reshape(-1, 3), [f[::-1] for f in grid(117, 5)], (IV * np.array([.62, .55, .50]) * np.interp(abs(U), [0, 15, 25, 31], [1, .55, .05, .03])[..., None]).reshape(-1, 3))      # what one sees between two teeth
        x = np.linspace(-33, 33, 133); v = np.linspace(0, 1, 7); U, W = np.meshgrid(x, v, indexing="ij"); wt = np.array([q[0] + .02 for q in rows]); ed = np.r_[0, np.cumsum(wt)]; s_ = np.interp(abs(U), X, S); j_ = np.clip(np.searchsorted(ed, s_, side="right") - 1, 0, len(rows) - 1); f_ = np.clip((s_ - ed[j_]) / wt[j_], 0, 1); hh = np.array([q[1] + .9 * q[2] for q in rows])[j_]; sc_ = 1.5 * (abs(2 * f_ - 1)) ** 2.2
        zb = (1650.5 + ZT * U ** 2 + hh - .7 - sc_) if top else (1652.4 - DROP - hh + .9 + sc_); yy = ARCH(U) + (0 if top else 3.4 + .012 * U ** 2) + .15 - .9 * np.sin(np.pi * np.clip(W * 1.2, 0, 1)) + 1.2 * (1 - W) ** 6 + (0 if top else 4.0) * smooth(.35, 1, W); zz = zb + (1 if top else -1) * W * 8.; k = np.interp(abs(U), [0, 13, 19, 23, 33], [1, .70, .25, .08, .04]) * (1 if top else .35) * (.75 + .25 * smooth(0, .3, W))
        F = grid(133, 7); add(np.stack([U, yy, zz], -1).reshape(-1, 3), F if not top else [f[::-1] for f in F], (np.array([.40, .135, .125]) * k[..., None]).reshape(-1, 3))
    # tongue and the hollow
    a, b = np.meshgrid(np.linspace(0, np.pi, 17), np.linspace(0, 2 * np.pi, 25), indexing="ij"); T_ = np.stack([19 * np.sin(a) * np.cos(b), -122 - 24 * np.cos(a), 1643.5 + 7 * np.sin(a) * np.sin(b)], -1); add(T_.reshape(-1, 3), grid(17, 25), np.tile([.190, .058, .052], (17 * 25, 1)))
    x = np.linspace(-1, 1, 41); q = np.linspace(0, np.pi, 25); U, Q = np.meshgrid(x, q, indexing="ij"); xx = 31.5 * U; e = np.sqrt(np.clip(1 - U ** 8, 0, 1)); yf = -155.0 + .0270 * xx ** 2; yy = yf + 1.5 + (-100 - yf) * np.sin(Q) * e ** .5 * (1 - .45 * abs(U) ** 2) + 5.0 * smooth(1.9, 3.1, Q); zz = 1654.5 + 10.8 * np.cos(Q) * (.35 + .65 * e); d = smooth(0, 30, yy - yf)
    add(np.stack([xx, yy, zz], -1).reshape(-1, 3), grid(41, 25), (np.array([.150, .036, .031]) * (1 - .70 * d)[..., None]).reshape(-1, 3)); return (np.concatenate(vs) + [0, 0, 1.8] + F5.teeth_shift()) / 1000, fs, np.concatenate(cs)
def teeth_material(): n = NT("rt_teeth"); return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n("ShaderNodeVertexColor", layer_name="Col").outputs[0], "Roughness": .34, "Specular IOR Level": .15}))
CLOSED0 = lambda x: 1654.0 + .5 * smooth(8, 26, abs(x))      # the same before the third round
CLOSED = lambda x: 1659.05 + 1.15 * smooth(9, 27, abs(x))      # where the closed lips meet
LIPZ = CLOSED

# ---------------------------------------------------------------- painted head: a map unrolled around the skull, about a fifth of a millimetre a pixel, everything drawn from the shape
MW, MH, MZ0, MZ1 = 2560, 1440, 1.566, 1.854
def map_uv(P): return np.arctan2(P[..., 0], -(P[..., 1] - HC[1])) / (2 * np.pi) + .5, (P[..., 2] - MZ0) / (MZ1 - MZ0)
def map_points(ray, w=512, h=288):   # where the skin lies for every direction; ray(origin, direction) -> hit or None, coming from outside
    out = np.full((h, w, 3), np.nan)
    for j in range(h):
        z = MZ0 + (j + .5) / h * (MZ1 - MZ0)
        for i in range(w):
            a = ((i + .5) / w - .5) * 2 * np.pi; d = np.array([np.sin(a), -np.cos(a), 0.]); q = ray(np.array([0, HC[1], z]) + d * .3, -d); out[j, i] = q if q is not None else (np.sin(a) * .01, HC[1] - np.cos(a) * .01, z)
    return out
def big(a): # grow a coarse map to full size
    from scipy.ndimage import zoom
    k = (MH / a.shape[0], MW / a.shape[1]) + (1,) * (a.ndim - 2); return zoom(a, k, order=1, grid_mode=True, mode="nearest")
def cloud(seed, cell, shape=(MH, MW)):   # soft random field about 0..1
    from scipy.ndimage import zoom
    r = np.random.default_rng(seed); out = 0; 
    for o_ in (1, 2, 4): g = r.random((int(shape[0] / cell * o_) + 3, int(shape[1] / cell * o_) + 3)); out = out + zoom(g, cell / o_, order=1)[:shape[0], :shape[1]] / o_
    return ((out / 1.75 - .5) * 1.9 + .5).clip(0, 1)
def strokes(P, S, L, W, ink, ss=2):   # little hairs on the skin: start points, directions, lengths, widths (mm)
    im = Image.new("L", (MW * ss, MH * ss), 0); dr = ImageDraw.Draw(im); a = P / 1000; b = (P + S * L[:, None]) / 1000; m = (P + S * L[:, None] * .5) / 1000 + np.c_[0 * L, 0 * L, 0 * L]
    q = [np.stack(map_uv(k), -1) * [MW * ss, MH * ss] for k in (a, m, b)]; px = 1000 * (MZ1 - MZ0) / MH / ss
    for p0, p1, p2, w, v in zip(*q, W / px, ink):
        if abs(p0[0] - p2[0]) > 200: continue
        dr.line([tuple(p0), tuple(p1)], fill=int(v), width=max(1, int(round(w)))); dr.line([tuple(p1), tuple(p2)], fill=int(v * .85), width=max(1, int(round(w * .6))))
    return np.asarray(im.resize((MW, MH), Image.BOX), float) / 255
FEET = [[(50.5, -138, 1721.5), (57, -131, 1726.5), (62, -124, 1731)], [(51.5, -137, 1719), (59, -129, 1720.5), (66, -118, 1721.5)], [(51, -137, 1716.5), (58, -130, 1713), (64.5, -121, 1708)], [(48, -139, 1713.5), (54, -133, 1708), (60, -126, 1701)]]
def scatter(r, W_, P3, n):   # points spread evenly over the skin where the weight allows
    h, w = W_.shape; dz = np.gradient(P3, axis=0); dx = np.gradient(P3, axis=1); ar = np.minimum(np.linalg.norm(np.cross(dx, dz), axis=-1), 8.) * W_; k = r.choice(h * w, n, p=(ar / ar.sum()).ravel()); j, i = np.divmod(k, w); u, v = i + r.random(n), j + r.random(n)
    from scipy.ndimage import map_coordinates
    return np.stack([map_coordinates(P3[..., c], [v - .5, u - .5], order=1, mode="nearest") for c in range(3)], 1)
def lid_edges(S, c, R):
    """upper and lower lid margins of the left eye as smooth lines, read off the finished surface (metres)"""
    P = (S - c) * 1000; r = np.linalg.norm(P, axis=1); m = (r < R * 1000 + 2.6) & (P[:, 1] < -2); P = P[m]; out = []
    for up in (1, 0):
        q = P[(P[:, 2] > -.5) if up else (P[:, 2] < -.5)]; b = np.arange(-13, 14.1, 1.5); e = []
        for x0 in b:
            w = q[abs(q[:, 0] - x0) < 1.1]
            if len(w): e.append(w[w[:, 2].argmin() if up else w[:, 2].argmax()])
        e = np.array(e); x = np.linspace(e[:, 0].min(), e[:, 0].max(), 40); f = [np.poly1d(np.polyfit(e[:, 0], e[:, k], 4)) for k in (1, 2)]; out.append(np.c_[x, f[0](x), f[1](x)] / 1000 + c)
    return out
def facemap(P3, ez, lids, eye, R):
    """P3: coarse map of skin points (metres). Gives colour, cover and relief for the skin shader."""
    r = np.random.default_rng(21); P3 = P3 * 1000; e = ez * 1000; Pb = big(P3); X, Y, Z = Pb[..., 0], Pb[..., 1], Pb[..., 2]; A = np.zeros((MH, MW)); C = np.zeros((MH, MW, 3)); H = np.zeros((MH, MW)); ax = abs(X); c1, c2, c3 = cloud(1, 60), cloud(2, 22), cloud(3, 7)
    def over(k, col):
        nonlocal A, C
        k = np.clip(k, 0, 1); C = C * (1 - k)[..., None] + np.array(col) * k[..., None]; A = k + A * (1 - k)
    g = lambda c, s: sum(np.exp(-((X - c[0] * q) / s[0]) ** 2 - ((Y - c[1]) / s[1]) ** 2 - ((Z - c[2]) / s[2]) ** 2) for q in ((1, -1) if c[0] else (1,)))
    def line(L, w):   # distance to a mirrored line in space, evaluated coarsely and sharpened by the big map
        L = np.array(L, float); lo, hi = L.min(0) - 8, L.max(0) + 8; m = (ax > lo[0]) & (ax < hi[0]) & (Z > lo[2]) & (Z < hi[2]) & (Y < hi[1] + 12); d = np.full(X.shape, 99.); t = np.zeros(X.shape); q, k = polyd(np.c_[ax[m], Y[m], Z[m]], L); d[m] = q; t[m] = k; return np.exp(-(d / w) ** 2) * smooth(0, .2, t) * smooth(1, .65, t), d, t
    # colour of the face: ruddy nose, cheeks and chin, darker eye sockets and temples, browner forehead
    over(.12 * smooth(48, 66, ax) * smooth(e - 22, e + 4, Z) * smooth(e + 62, e + 30, Z) * (Y < -60), FAIR * .78)
    over((.42 * g((0, -180, 1686), (14, 22, 11)) + .22 * g((0, -168, 1706), (8, 14, 14)) + .36 * g((41, -138, 1692), (19, 26, 14)) + .18 * g((0, -162, 1622), (15, 14, 10)) + .14 * g((0, -160, e + 28), (22, 20, 10))) * (.45 + 1.0 * c2), FAIR * (1.05, .70, .72))
    over(.85 * g((9.4, -167, 1681.6), (3.4, 8, 1.8)), (.035, .012, .010)); over(.30 * g((16.5, -160, 1687), (2.2, 8, 7)), (.24, .11, .085))
    over(1.4 * (.68 * g((13, -150, e + 2), (8, 14, 11)) + .40 * g((30, -148, e + 8.5), (17, 12, 5)) + .34 * g((33, -148, e - 12), (15, 14, 6)) + .30 * g((17, -152, e - 11), (7, 12, 7))), (.255, .128, .108))
    over(.10 * smooth(.55, .85, c3), FAIR * (.98, .80, .78)); over(.10 * smooth(.5, .2, c3), FAIR * 1.1)
    n = 260; q = scatter(r, np.where(P3[..., 1] < -60, 1., .15), P3, n); fr = strokes(q, np.tile([[.1, 0, .1]], (n, 1)), r.uniform(.3, .9, n), r.uniform(.5, 1.0, n), r.uniform(90, 200, n)); over(fr * .22, (.22, .105, .070))
    for x, y, z, s in ((22.5, -152, 1681, 1.0), (45, -133, 1706, .55), (-52, -126, 1690, .6), (-34, -146, 1672, .6), (-20, -152, 1760, .75), (39, -140, 1768, .9), (57, -112, 1676, .8), (-60, -100, 1655, .9)): d = np.sqrt((X - x) ** 2 + (Z - z) ** 2) * np.where(Y < y + 25, 1, 9); over(.42 * smooth(s * 1.45, s * .5, d), (.15, .070, .050)); H += .10 * smooth(s * 1.5, 0, d)
    # lines: smile folds, crow's feet, forehead, between the brows
    f, d, t = line(FOLD, 1.5); over(f * .34, (.25, .118, .095)); H -= .85 * f; H += .45 * np.exp(-((d - 5) / 3.) ** 2) * (d < 12) * smooth(0, .2, t) * smooth(1, .7, t)
    for i, L in enumerate(FEET): f, _, _ = line(L, .62); over(f * .34, (.25, .12, .098)); H -= .5 * f
    f, _, _ = line([(14, -152, 1717), (20, -150, 1709.5), (28, -147, 1705.5), (37, -143, 1706)], 1.4); over(f * .18, (.26, .125, .10)); H -= .26 * f
    for z, k, w in ((e + 33, .7, .8), (e + 43, 1., .95), (e + 54, .8, .9)):
        zz = z + 1.8 * np.sin(X * .075 + z) + 1.2 * np.sin(X * .17 + 2 * z) - (X / 30) ** 2; f = np.exp(-((Z - zz) / w / 1.5) ** 2) * smooth(44, 26, ax) * (Y < -100) * (.35 + .65 * c1) * k; over(f * .15, (.27, .13, .105)); H -= .26 * f
    f, _, _ = line([(6.5, -160, e + 6), (7.5, -161, e + 13), (7, -163, e + 20)], .8); over(f * .16, (.26, .125, .10)); H -= .24 * f
    # lips: thin, muted, with fine creases and a closed line that lifts at the corners
    zl = LIPZ(X); up = 4.7 * (1 - (ax / 27) ** 2).clip(0) ** .8 - 1.0 * np.exp(-(X / 2.6) ** 2) + .7 * np.exp(-((ax - 5.5) / 3.5) ** 2); lo = 6.4 * (1 - (ax / 24.5) ** 2).clip(0) ** .75; fr = Y < -136; dl = Z - zl
    lip = np.where(dl > 0, smooth(up + .8, up - .9, dl) * (up > .4), smooth(lo + 1.2, lo - 1.3, -dl) * (lo > .4)) * fr; cr = .5 + .5 * np.sin(X * 4.2 + 2.2 * np.sin(X * 1.1) + 3 * c2); LP = lip
    # clean-shaven: nothing is painted where a beard would grow
    over(LP * .22, LIP); over(LP * smooth(.35, 1., cr) * .14, (.26, .100, .088)); H -= .07 * LP * cr; f = np.exp(-(dl / .6) ** 2) * smooth(31, 28, ax) * fr; over(f * .85, (.060, .018, .015)); over(.28 * np.exp(-((ax - 30) / 2.2) ** 2 - ((Z - LIPZ(30) - .1) / 1.8) ** 2) * fr, (.20, .085, .070)); over(.26 * g((0, -161, 1642.6), (12, 9, 2.6)), (.26, .13, .108))
    # brows: solid underneath, hairs drawn on top
    bf, bv, bu = brow_field(Pb.reshape(-1, 3) / 1000, ez); bf = bf.reshape(X.shape); bu = bu.reshape(X.shape); over(smooth(.10, .95, bf) * smooth(-.02, .10, bu) * (1 - .45 * smooth(.70, 1., bu)) * .60, (.024, .0155, .012)); n = 3200; q = scatter(r, brow_field(P3.reshape(-1, 3) / 1000, ez)[0].reshape(P3.shape[:2]) ** .8, P3, n); dv = unit(brow_dir(ez)(q / 1000, 0) + r.normal(0, .12, (n, 3))); br = strokes(q, dv, r.uniform(2.4, 4.6, n), r.uniform(.22, .34, n), r.uniform(140, 255, n)); over(br * .92, (.0075, .0052, .0042)); H += .10 * br
    # lid rims and lash line
    dq = np.sqrt((ax - eye[0] * 1000) ** 2 + (Y - eye[1] * 1000) ** 2 + (Z - eye[2] * 1000) ** 2) - R * 1000; over(.50 * smooth(2.2, 1.0, dq) * (Y < -125), (.27, .115, .095))
    m = (ax < 54) & (ax > 8) & (abs(Z - e) < 14) & (Y < -125)
    for q_, w_, k_ in zip(lids, (1.5, .7), (1., .6)): q_ = q_ * 1000; zz = np.interp(ax[m], q_[:, 0], q_[:, 2]); u_ = (ax[m] - q_[0, 0]) / (q_[-1, 0] - q_[0, 0]); f = np.zeros(X.shape); f[m] = np.exp(-((Z[m] - zz - (.5 if w_ > 1 else -.2)) / (w_ * (.6 + .5 * np.clip(u_, 0, 1)))) ** 2) * smooth(-.02, .12, u_) * smooth(1.04, .98, u_); over(f * k_ * .8, (.030, .017, .013))
    # roots along the hairline and down the sideburns: baby hairs first, denser and longer behind them
    n = 2600; q = scatter(r, burn(P3.reshape(-1, 3) / 1000).reshape(P3.shape[:2]) * (P3[..., 1] < -60), P3, n); rt = strokes(q, unit(np.c_[0 * q[:, 0], .22 + r.normal(0, .16, n), -1 + 0 * q[:, 0]]), r.uniform(2.5, 6.5, n), r.uniform(.16, .30, n), r.uniform(130, 250, n)); over(rt * .60, (.030, .019, .014))      # sideburns, hair by hair
    hd, az, el = hairline(Pb.reshape(-1, 3) / 1000); hd = hd.reshape(X.shape); hl, ha, _ = hairline(P3.reshape(-1, 3) / 1000); hl, ha = hl.reshape(P3.shape[:2]), ha.reshape(P3.shape[:2])
    for n, m_, s_, l_, w_, k_ in ((1500, .2, 1.8, (2.5, 6), (.10, .18), .40), (9000, 4.6, 3.0, (3, 8), (.14, .26), .70)):
        q = scatter(r, np.exp(-((hl - m_) / s_) ** 2) * (P3[..., 1] < -40), P3, n); w0 = unit(q / 1000 - np.array([.012, -.004, 1.83])); t_ = np.c_[.35 * np.tanh(q[:, 0] / 20), .3 + 0 * w0[:, 1], .8 + 0 * w0[:, 2]]; lw = smooth(e + 52, e + 28, q[:, 2])[:, None]; t_ = unit(t_ * (1 - lw) + np.array([0, .8, -.6]) * lw + r.normal(0, .32, (n, 3))); rt = strokes(q, t_, r.uniform(*l_, n), r.uniform(*w_, n), r.uniform(110, 240, n)); over(rt * k_, (.032, .020, .0145))
    return C / np.maximum(A, 1e-4)[..., None], A, H

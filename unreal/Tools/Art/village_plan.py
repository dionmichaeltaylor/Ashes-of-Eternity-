"""Packet 017: Greyhaven round its tavern square, on the ground that is already there. A plan to be agreed, not a level.
   python3 village_plan.py plan OUT.png      from above, with names
   python3 village_plan.py block OUT.jpg     as grey blocks, through the game's camera, to see what hides what
Metres: x along the road (east), y to the south. The camera looks from the north-west, down at 50 degrees, so tall things may only stand where the road is not behind them."""
import sys, json, math, os; import numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); L = json.load(open(HERE+'/../../SourceArt/World/Lane/layout.json')); M = json.load(open(HERE+'/../../SourceArt/World/Lane/more.json'))
#        name                x     y    long  deep  eaves ridge yaw  state
HOUSES = [('Tavern',        9.1,  9.0, 12.7, 6.7,  4.9,  8.0,  -2.6, 'new'), ('Cottage',      21.2,  9.9,  7.8,  5.4, 2.9, 5.2, -5.73, 'moved'), ('Home', 29.6, 10.0, 6.2, 5.0, 2.8, 5.4, -9, 'new'), ('Home',  2.6, -5.9, 6.0,  4.4,  2.4,  5.0, -5, 'new'),
          ('Home',        10.7, -6.9,  6.4,  4.6, 2.5, 5.2, 4, 'new'), ('Home', 19.0, -6.0, 6.0, 4.4, 2.4, 5.0, -7, 'new'), ('Home', 27.2, -6.3, 5.8, 4.4, 2.4, 5.1, 5, 'new')]
GABLE = [(6.45, 5.05), (11.55, 4.82), (11.65, 6.6), (6.55, 6.8)]; PORCH = [(6.45, 3.05), (11.55, 2.82), (11.55, 4.82), (6.45, 5.05)]
KEPT = [('Well', 16.15, 3.15, 1.9, 1.9, 2.6), ('Merchant', 19.3, 3.0, 3.0, 2.0, 2.7), ('Bench', 22.15, 3.75, 1.9, .9, 2.4), ('Smithy', 25.6, 4.4, 3.4, 2.6, 3.4), ('Board', 1.15, 2.2, 1.4, .3, 2.1), ('Cross', 3.6, 3.85, 1.1, 1.1, 2.4)]
SQUARE = [(2.0, -2.3), (6.4, -3.3), (8.0, -4.2), (13.6, -4.0), (15.9, -2.6), (17.2, -1.9), (17.2, 1.9), (15.2, 2.1), (15.5, 5.2), (12.0, 5.3), (6.8, 5.5), (2.9, 5.6), (2.6, 2.9), (1.9, 1.6)]
YARDS = [[(15.9, 4.5), (17.6, 4.4), (23.0, 4.7), (24.4, 6.0), (24.2, 6.5), (17.2, 7.4), (15.9, 7.6)], [(.9, 5.0), (2.8, 5.7), (2.9, 12.3), (.9, 12.4)]]
ROUTES = [[(-4.2, 11.2), (-3.9, 7.2), (-2.9, 3.4), (-1.6, .9), (2.4, .2), (8.5, .8)], [(8.5, .8), (13.5, .7), (19.3, 1.0)], [(19.3, 1.0), (22.5, .7), (25.2, 1.9)], [(25.2, 1.0), (30, .4), (35, .4)], [(9.4, 1.0), (9.3, 3.0), (9.3, 4.6)], [(15.6, 1.6), (15.75, 4.0), (16.9, 6.1), (21.5, 6.0), (23.6, 5.3)]]
# Closed off low down with a wall, a cart or a woodpile. Behind a tall roof the camera would lose him.
GAPS = [((5.8, -4.2), (7.1, -4.2)), ((14.2, -4.3), (15.7, -4.3)), ((22.2, -4.0), (24.1, -4.0)), ((15.8, 7.8), (16.9, 7.8)), ((24.8, 8.4), (26.4, 8.4)), ((.8, 3.2), (.8, 12.5)), ((.8, 12.5), (3.0, 12.5))]
WAKE, ARENA = (-4.2, 11.2), (8.4, -.2)
def corners(x, y, l, d, yaw, g=0.): a = math.radians(yaw); c, s = math.cos(a), math.sin(a); return [(x+u*(l/2+g)*c-v*(d/2+g)*s, y+u*(l/2+g)*s+v*(d/2+g)*c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
def plan(out):
    import cairocffi as cairo; K = 40; X0, Y0, W, H = -14., -18., 50., 41.; PAD = 150; S = cairo.ImageSurface(cairo.FORMAT_RGB24, int(W*K), int(H*K)+PAD); c = cairo.Context(S); P = lambda x, y: ((x-X0)*K, (y-Y0)*K+PAD); c.set_source_rgb(.085, .078, .068); c.paint(); rng = np.random.default_rng(3)
    sq = np.array([int(v) for v in L['surface']['squares']]).reshape(-1, 250)
    for iy, ix in np.argwhere(sq != 1): v = sq[iy, ix]; c.set_source_rgb(*{0: (.155, .125, .098), 2: (.250, .238, .222), 4: (.130, .150, .175)}[v]); x, y = P(X0+ix*.2, Y0+iy*.2); c.rectangle(x, y, 8.6, 8.6); c.fill()
    c.set_source_rgba(.23, .22, .15, .55)
    for n, Q in L['scatter'].items():
        if 'Grass' in n:
            for q in Q[::3]: c.arc(*P(q[0]/100, q[1]/100), 1.6, 0, 7); c.fill()
    def poly(q, fill=None, line=None, w=2., dash=None):
        c.new_path(); [c.line_to(*P(*p)) for p in q]; c.close_path()
        if fill: c.set_source_rgba(*fill); c.fill_preserve()
        if line: c.set_source_rgba(*line); c.set_line_width(w); c.set_dash(dash or []); c.stroke()
        c.new_path()
    def text(s, x, y, z=26, col=(.93, .89, .80), hold=.5, bold=False):
        c.select_font_face('DejaVu Sans', 0, 1 if bold else 0); c.set_font_size(z); e = c.text_extents(s); X, Y = P(x, y); X -= e[4]*hold; c.move_to(X, Y+z*.36); c.set_source_rgba(0, 0, 0, .8); c.set_line_width(5); c.set_line_join(1); c.set_dash([]); c.text_path(s); c.stroke(); c.move_to(X, Y+z*.36); c.set_source_rgb(*col); c.show_text(s); c.new_path()
    [poly(q, (.30, .28, .25, .55), (.60, .53, .40, .8), 2, [5, 8]) for q in YARDS]
    poly(SQUARE, (.36, .335, .295, .62), (.70, .60, .42, .9), 3, [14, 9])
    for r in ROUTES:
        q = np.array(r, float); t = np.linspace(0, len(q)-1, 90); i = np.clip(t.astype(int), 0, len(q)-2); f = t-i; g = lambda k: q[np.clip(k, 0, len(q)-1)]; pts = .5*((2*g(i))+(-g(i-1)+g(i+1))*f[:, None]+(2*g(i-1)-5*g(i)+4*g(i+1)-g(i+2))*f[:, None]**2+(-g(i-1)+3*g(i)-3*g(i+1)+g(i+2))*f[:, None]**3); main = r in ROUTES[:5]; c.set_line_width(5 if main else 3.5); c.set_source_rgba(*((.93, .70, .32, .95) if main else (.62, .68, .72, .85))); c.set_dash([20, 13] if main else [7, 11]); c.set_line_cap(1); [c.line_to(*P(*p)) for p in pts]; c.stroke(); c.set_line_cap(0)
    for x, y, z, w, d, h, a in L['solid']+M['solid']:
        if h == 340: c.set_source_rgba(.17, .20, .13, .85); c.arc(*P(x/100, y/100), 46, 0, 7); c.fill(); c.set_source_rgba(.10, .08, .06, 1); c.arc(*P(x/100, y/100), 9, 0, 7); c.fill()
        elif h == 140 and w == 30: c.set_source_rgba(.42, .33, .24, 1); c.arc(*P(x/100, y/100), 5, 0, 7); c.fill()
    old = corners(9.6, 6.6, 7.8, 5.4, -6); poly(old, None, (.72, .48, .40, .95), 3, [6, 7])
    c.set_source_rgba(.72, .48, .40, .95); c.set_line_width(3); c.set_dash([6, 7]); a, b = P(13.6, 8.6), P(17.0, 9.4); c.move_to(*a); c.line_to(*b); c.stroke()
    for n, x, y, l, d, e, r, yaw, st in HOUSES:
        tav = n == 'Tavern'; poly(corners(x+.25, y+.30, l, d, yaw, .35), (0, 0, 0, .35)); poly(corners(x, y, l, d, yaw, .3), (.46, .235, .13, 1) if tav else ((.33, .27, .225, 1) if st == 'new' else (.36, .25, .22, 1)), (.95, .72, .38, 1) if tav else (.62, .54, .44, 1), 4 if tav else 2.5); q = corners(x, y, l, 0, yaw, .3); a = math.radians(yaw); c.set_source_rgba(0, 0, 0, .55); c.set_line_width(3); c.move_to(*P(x-l/2*math.cos(a), y-l/2*math.sin(a))); c.line_to(*P(x+l/2*math.cos(a), y+l/2*math.sin(a))); c.stroke()
    [poly(q, (.46, .235, .13, 1) if q is GABLE else (.36, .20, .13, 1), (.95, .72, .38, 1), 3) for q in (GABLE, PORCH)]
    for n, x, y, l, d, h in KEPT: poly(corners(x, y, l, d, 0), (.24, .34, .38, 1), (.60, .78, .84, 1), 2.5)
    poly(old, None, (.92, .66, .55, .95), 3, [6, 7])
    for n, x, y, l, d, e, r, yaw, st in HOUSES: text({'Tavern': 'TAVERN', 'Cottage': 'Cottage, moved'}.get(n, n), x, y+(.9 if n == 'Tavern' else 0), 40 if n == 'Tavern' else 25, (1., .86, .60) if n == 'Tavern' else (.93, .89, .80), bold=n == 'Tavern'); n == 'Tavern' and text('two storeys', x, y+1.85, 22)
    text('the cottage stood here', 9.6, 7.25, 19, (.95, .74, .64)); text('porch and door', 9.3, 4.0, 19, (.95, .82, .62)); text('TAVERN SQUARE', 9.2, -2.9, 34, (.98, .90, .72), bold=True); text('open and cobbled, in front of the tavern and beside it', 9.2, -2.05, 20)
    text('side lane and courtyard', 19.7, 5.35, 20); text('yard, old', 1.8, 8.6, 19); text('graves', 1.8, 9.2, 19)
    for n, dx, dy in (('Well', 0, -1.5), ('Merchant', 0, 0), ('Bench', 0, -.95), ('Smithy', 0, 0), ('Board', 0, .75), ('Cross', 0, .95)): k = next(q for q in KEPT if q[0] == n); text(n, k[1]+dx, k[2]+dy, 24, (.80, .93, .97))
    for (x, y), t_, col in ((WAKE, 'He wakes here', (.95, .80, .50)), (ARENA, 'The leader falls here', (.90, .42, .34))): c.set_dash([]); c.set_source_rgba(*col, 1); c.set_line_width(4); X, Y = P(x, y); c.arc(X, Y, 13, 0, 7); c.stroke(); c.arc(X, Y, 5, 0, 7); c.fill(); text(t_, x, y+(1.0 if t_[0] == 'H' else -.85), 24, col)
    text('FIELD', -8.6, 12.6, 30, (.70, .72, .55)); text('Arrival and entrance,', -9.6, -.95, 25); text('as they are now', -9.6, -.15, 25); text('Road, as it is now', 32.2, -1.7, 23)
    [(c.set_dash([]), c.set_source_rgba(.78, .62, .40, 1), c.set_line_width(7), c.move_to(*P(*a_)), c.line_to(*P(*b_)), c.stroke()) for a_, b_ in GAPS]
    rows = [('What changes', None), ('1', 'The cottage moves 11.6 m east, behind the merchant. Its blocking shape goes with it.'), ('2', 'The tavern takes its place: 12.7 m long, stone below, timber above, a steep gable over the door.'), ('3', 'Five homes close the street: four on the north side, one in the south-east. Each a different size and a little crooked.'), ('4', 'Cobbles spread from the paved ground that is there now to the whole square and both yards.'), ('5', 'Five trees and the fence along the square are taken out. Low walls, carts and woodpiles close the gaps between buildings.'), ('6', 'A side lane runs from the square, behind the merchant, to the smithy. The six old graves that were there move to the yard.'),
        ('What stays', None), ('', 'The size of the map and its edges, the camera, the road, the entrance, the approach from the field, the other fences,'), ('', 'the well, the merchant, the bench, the smithy, the board, the wayside cross. Nothing is added beyond the buildings above.')]; X, Y = P(-12.6, 14.75); c.set_source_rgba(.045, .040, .036, .88); c.rectangle(X-24, Y-34, 1960, 420); c.fill(); yy = Y+4
    for h_, t_ in rows:
        yy += 12 if h_ == 'What stays' else 0; c.select_font_face('DejaVu Sans', 0, 1 if t_ is None else 0); c.set_font_size(27 if t_ is None else 23); c.set_source_rgb(*((.97, .86, .62) if t_ is None else (.88, .84, .75))); c.move_to(X, yy); c.show_text(h_ if t_ is None else ''); 
        if t_ is not None: c.move_to(X+8, yy); c.show_text(h_); c.move_to(X+(44 if h_ else 8), yy); c.show_text(t_)
        yy += 38 if t_ is None else 33
    X, Y = P(-12.3, -16.4); c.set_dash([]); c.set_source_rgb(.80, .76, .66); c.set_line_width(5); c.move_to(X, Y); c.line_to(X+110*.743, Y+110*.669); c.stroke(); a = math.atan2(.669, .743); c.move_to(X+128*.743, Y+128*.669); [c.line_to(X+110*.743-26*math.cos(a+q), Y+110*.669-26*math.sin(a+q)) for q in (.7, -.7)]; c.close_path(); c.fill(); text('the camera looks this way, always', -11.2, -16.6, 22, (.80, .76, .66), 0)
    c.set_source_rgb(.055, .050, .045); c.rectangle(0, 0, W*K, PAD); c.fill()
    def head(s, x, y, z, col, b=0): c.select_font_face('DejaVu Sans', 0, b); c.set_font_size(z); c.set_source_rgb(*col); c.move_to(x, y); c.show_text(s)
    head('Greyhaven around its tavern square', 40, 62, 42, (.95, .90, .80), 1); head('Packet 017 as agreed on 26 December and laid out in the level files. Not yet built in Unreal.', 40, 108, 25, (.74, .69, .60))
    for i, (s, f) in enumerate((('new', (.33, .27, .225)), ('stays where it is', (.24, .34, .38)), ('moves', (.36, .25, .22)))): x = 1395+[0, 120, 400][i]; c.set_source_rgb(*f); c.rectangle(x, 50, 26, 26); c.fill_preserve(); c.set_source_rgb(.7, .64, .55); c.set_line_width(2); c.stroke(); head(s, x+38, 72, 23, (.88, .84, .74))
    X, Y = 1395, 118; c.set_source_rgb(.8, .76, .66); c.set_line_width(4); c.move_to(X, Y); c.line_to(X+5*K, Y); c.stroke(); head('5 metres', X+5*K+16, Y+8, 23, (.88, .84, .74)); S.write_to_png(out)
def block(out):
    import bpy, cv2; from mathutils import Vector; O = []; views = [('Entering the square', 5.6, .8), ('In the square', 11.2, 1.5), ('By the well and the merchant', 17.4, 1.0), ('At the smithy', 24.2, 1.4)]
    for name, px_, py in views:
        bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
        def mat(n, col): m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = .9; return m
        G = {k: mat(k, v) for k, v in dict(ground=(.10, .092, .08), road=(.065, .058, .05), sq=(.17, .16, .145), wall=(.30, .28, .25), roof=(.12, .125, .135), tav=(.34, .24, .15), troof=(.17, .10, .07), kept=(.13, .20, .23), man=(.65, .30, .06), wood=(.12, .09, .06)).items()}
        def mesh(V, F, m): me = bpy.data.meshes.new('m'); me.from_pydata([(x, -y, z) for x, y, z in V], [], [f[::-1] for f in F]); o = bpy.data.objects.new('m', me); S.collection.objects.link(o); me.materials.append(G[m]); return o
        mesh([(-14, -18, 0), (36, -18, 0), (36, 23, 0), (-14, 23, 0)], [(0, 1, 2, 3)], 'ground'); mesh([(-14, -1.7, .01), (36, -1.7, .01), (36, 1.7, .01), (-14, 1.7, .01)], [(0, 1, 2, 3)], 'road'); mesh([(*p, .02) for p in SQUARE], [tuple(range(len(SQUARE)))], 'sq')
        def bx(q, z0, z1, m): mesh([(*p, z) for z in (z0, z1) for p in q], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m)
        for n, x, y, l, d, e, r, yaw, st in HOUSES:
            t = n == 'Tavern'; bx(corners(x, y, l, d, yaw), 0, e, 'tav' if t else 'wall'); q = corners(x, y, l, d, yaw, .45); a = math.radians(yaw); c, s = math.cos(a), math.sin(a); f = (l/2+.45); R = [(x-f*c, y-f*s, r), (x+f*c, y+f*s, r)]; e0 = e-.35; mesh([(*p, e0) for p in q]+R, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], 'troof' if t else 'roof'); cx, cy = x+(l*.28)*c+.6*s, y+(l*.28)*s-.0*c; bx(corners(cx, cy, .8, .8, yaw), 0, r+.9, 'wall')
            if t: [bx(corners(x+u*c+(d/2+.02)*s, y+u*s-(d/2+.02)*c, w, .12, yaw), z0, z1, 'man' if False else 'wood') for u, w, z0, z1 in ((-.6, 1.5, 0, 2.3), (-3.6, 1., 1., 2.2), (2.4, 1., 1., 2.2), (4.2, 1., 1., 2.2), (-3.6, .9, 3.2, 4.2), (-.6, .9, 3.2, 4.2), (2.4, .9, 3.2, 4.2))]; [bx(corners(tx, ty, 1.7, .8, 6*tx), .7, .8, 'wood') for tx, ty in ((6.2, 3.3), (12.9, 3.5))]
        for n, x, y, l, d, h in KEPT: bx(corners(x, y, l, d, 0), 0 if n in ('Well', 'Board') else h-.25, 1. if n == 'Well' else h, 'kept'); n in ('Merchant', 'Smithy') and bx(corners(x, y, l*.9, .8, 0), 0, 1., 'kept')
        bpy.ops.mesh.primitive_cylinder_add(radius=.28, depth=1.8, location=(px_, -py, .9)); bpy.context.object.data.materials.append(G['man'])
        l = bpy.data.lights.new('s', 'SUN'); l.energy = 2.6; l.angle = .2; l.color = (.86, .92, 1.); o = bpy.data.objects.new('s', l); S.collection.objects.link(o); o.rotation_euler = Vector((-.55, -.60, -.75)).to_track_quat('-Z', 'Y').to_euler(); S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .58, .7, 1); S.world.node_tree.nodes['Background'].inputs[1].default_value = .55
        y_, p_ = math.radians(42), math.radians(-50); f = Vector((math.cos(y_)*math.cos(p_), -math.sin(y_)*math.cos(p_), math.sin(p_))); at = Vector((px_, -py, .9)); cd = bpy.data.cameras.new('c'); cd.lens_unit = 'FOV'; cd.angle = math.radians(40); co = bpy.data.objects.new('c', cd); S.collection.objects.link(co); co.location = at-f*18.5; co.rotation_euler = f.to_track_quat('-Z', 'Y').to_euler(); S.camera = co; S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.render.resolution_x, S.render.resolution_y = 960, 540; S.view_settings.view_transform = 'AgX'; S.render.filepath = '/tmp/h1/_b.png'; bpy.ops.render.render(write_still=True); i = cv2.imread('/tmp/h1/_b.png'); cv2.rectangle(i, (0, 0), (960, 40), (14, 13, 12), -1); cv2.putText(i, name, (16, 28), cv2.FONT_HERSHEY_SIMPLEX, .75, (200, 215, 225), 1, cv2.LINE_AA); O.append(i)
    cv2.imwrite(out, np.vstack([np.hstack(O[:2]), np.hstack(O[2:4])]), [1, 92])
def clear(): # no two buildings in each other, and room to pass between them
    from shapely.geometry import Polygon; B = [(h[0], Polygon(corners(*h[1:5], h[7]))) for h in HOUSES]+[(k[0], Polygon(corners(*k[1:5], 0))) for k in KEPT]; print(sorted((round(a[1].distance(b[1]), 2), a[0], b[0]) for i, a in enumerate(B) for b in B[i+1:])[:9])
clear()
if __name__ == "__main__": dict(plan=plan, block=block)[sys.argv[1]](sys.argv[2])

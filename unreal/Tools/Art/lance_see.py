# Blood Lance as FX/AOESpellVFX.cpp draws it, frozen at a moment, for village.py:  EXTRA=lance_see.py python3 village.py see OUT samples "x,y,z" [distance]
# The same sums as the game's code, done again here. A check of shape and weight made outside Unreal: never show it as the game.
def _blood():
    rg = np.random.default_rng(5); from mathutils import Euler
    def mat(name, core, rim, rough, spec=.5):
        m = bpy.data.materials.new(name); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; nz_ = N.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 14.; mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*core, 1); mx.inputs[7].default_value = (*rim, 1); mt = N.new('ShaderNodeMath'); mt.operation = 'MULTIPLY_ADD'; K.new(lw.outputs[1], mt.inputs[0]); mt.inputs[1].default_value = .8; K.new(nz_.outputs[0], mt.inputs[2]); ad = N.new('ShaderNodeMath'); ad.operation = 'SUBTRACT'; ad.use_clamp = True; K.new(mt.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = .32; K.new(ad.outputs[0], mx.inputs[0]); K.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; return m
    hard, wet = mat('Hard', (.016, .0012, .0015), (.30, .016, .014), .24), mat('Wet', (.022, .0014, .0018), (.24, .012, .012), .25, .4)
    fog = bpy.data.materials.new('Fog'); fog.use_nodes = True; N, K = fog.node_tree.nodes, fog.node_tree.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (.020, .0028, .0036, 1); b.inputs['Roughness'].default_value = 1; tc = N.new('ShaderNodeTexCoord'); vl = N.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'; sb = N.new('ShaderNodeVectorMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = (.5, .5, 0); K.new(tc.outputs['UV'], sb.inputs[0]); K.new(sb.outputs[0], vl.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .48; mr.inputs[2].default_value = .05; mr.inputs[4].default_value = .8; K.new(vl.outputs['Value'], mr.inputs[0]); ns_ = N.new('ShaderNodeTexNoise'); ns_.inputs['Scale'].default_value = 3.; ob = N.new('ShaderNodeObjectInfo'); av = N.new('ShaderNodeVectorMath'); K.new(tc.outputs['UV'], av.inputs[0]); K.new(ob.outputs['Location'], av.inputs[1]); K.new(av.outputs[0], ns_.inputs[0]); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; K.new(mr.outputs[0], mu.inputs[0]); K.new(ns_.outputs[0], mu.inputs[1]); K.new(mu.outputs[0], b.inputs['Alpha'])
    W = lambda p: Vector((p[0], -p[1], p[2])) # metres in the game's directions, to the picture's
    def cord(pts, w): # widths are half the cord, in cm
        c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .01; c.bevel_resolution = 4; s = c.splines.new('POLY'); s.points.add(len(pts)-1)
        for q, p, r in zip(s.points, pts, w): q.co = (*W(p), 1); q.radius = max(float(r), .05)*(.76+.48*rg.random())
        c.materials.append(wet); S.collection.objects.link(bpy.data.objects.new('c', c))
    def drop(p, v, size):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=7, radius=.5, location=W(p)); o = bpy.context.object; o.data.materials.append(wet); L_ = 1+min(np.linalg.norm(v)*.0035, 7); o.scale = (size*.01, size*.01, size*.01*L_); o.rotation_euler = W(v).to_track_quat('Z', 'Y').to_euler()
    cam_ = Vector((-(math.cos(math.radians(42))*math.cos(math.radians(50))), math.sin(math.radians(42))*math.cos(math.radians(50)), math.sin(math.radians(50))))
    def puff(p, size): bpy.ops.mesh.primitive_plane_add(size=1, location=W(p)); o = bpy.context.object; o.scale = (size*.01,)*3; o.rotation_euler = cam_.to_track_quat('Z', 'Y').to_euler(); o.rotation_euler.rotate_axis('Z', rg.uniform(0, 6)); o.data.materials.append(fog); o.visible_shadow = False
    def burst(at, way, n, cone, speed, size, life): # thrown at different moments, falling
        way = np.array(way, float); way /= np.linalg.norm(way)
        for _ in range(n): d = rg.normal(size=3); d -= way*(d@way); d /= np.linalg.norm(d); a = math.radians(cone)*math.sqrt(rg.random()); v = (way*math.cos(a)+d*math.sin(a))*speed*rg.uniform(.25, 1); t = rg.uniform(0, .75)*life; drop(np.array(at)+(v*t+np.array([0, 0, -450*t*t]))*.01, v+[0, 0, -900*t], size*rg.uniform(.6, 1.25))
    def lance(p, way, turn, scale, tail=True, charge=0.):
        way = np.array(way, float); way /= np.linalg.norm(way)
        with bpy.data.libraries.load('/tmp/h1/SM_BloodLance.blend') as (a, b): b.objects = ['SM_BloodLance']
        o = b.objects[0]; S.collection.objects.link(o); o.data.materials.clear(); o.data.materials.append(hard); o.matrix_world = Matrix.Translation(W(p))@W(way).to_track_quat('Z', 'Y').to_matrix().to_4x4()@Matrix.Rotation(turn, 4, 'Z')@Matrix.Scale(.01*scale, 4)
        if not tail: return
        n = 12+round(5*charge); back = np.array(p)-way*.39*scale; R_ = np.cross([0, 0, 1.], way); R_ /= np.linalg.norm(R_); U_ = np.cross(way, R_); big = 1+.75*charge
        for k in range(2):
            pts, w = [], []
            for i in range(n): q = back-way*.17*i; sh = i/(n-1); an = float((q@way))*100*.045+k*math.pi; out = (2.6+11.*sh)*big*.01; pts.append(q+(R_*math.cos(an)+U_*math.sin(an))*out-[0, 0, .09*sh*sh]); w.append((7.4 if k == 0 else 4.4)*big*(1-sh)*min(1, .35+sh*5.5)*(.75+.25*math.sin(an*2.7)))
            cord(pts, w)
        for _ in range(26): t = rg.uniform(0, .5); q = back-way*25*t*rg.uniform(.6, 1)*.42; drop(q+rg.normal(size=3)*.03+np.array([0, 0, -.35*t-4.5*t*t*.55]), -way*60+[0, 0, -120-900*t], rg.uniform(2.6, 5.2))
        for i in range(5): puff(back-way*(.25+.34*i)+rg.normal(size=3)*.05, 30+11*i)
    return cord, drop, puff, burst, lance, rg
_c, _d, _p, _b, _l, _g = _blood()
exec(open(os.environ['MOMENT']).read())

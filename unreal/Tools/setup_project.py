"""Brings the art into Unreal: textures, models, movements, sounds, materials and the Greyhaven map.

Build and Open.bat runs this by itself. By hand: Tools > Execute Python Script.
Safe to run again: everything is replaced. What happened is written to SetupResult.json.
To run only some stages, put their names in Tools/run_setup.txt, for example: knight effects
"""
import json
import os
import sys
import time
import traceback

import unreal

ROOT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
ART = os.path.join(ROOT, "SourceArt")
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty
notes = []


def note(text):
    notes.append(text)
    unreal.log("AOE setup: " + text)


# ---------------------------------------------------------------- importing

def run_import(file, folder, name, options=None, factory=None):
    if not os.path.exists(file):
        raise RuntimeError("missing file " + file)
    task = unreal.AssetImportTask()
    task.filename = file
    task.destination_path = folder
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = False
    if options:
        task.options = options
    if factory:
        task.factory = factory
    TOOLS.import_asset_tasks([task])
    asset = EAL.load_asset(folder + "/" + name)
    if not asset:
        raise RuntimeError("nothing arrived at %s/%s; got %s" % (folder, name, list(task.imported_object_paths)))
    return asset


def texture(file, folder, kind="color", size=0, name=None):
    """kind: color, normal, data (several greys in one picture), or grey."""
    name = name or os.path.splitext(os.path.basename(file))[0]
    asset = run_import(file, folder, name)
    settings = unreal.TextureCompressionSettings
    asset.set_editor_property("srgb", kind == "color")
    asset.set_editor_property("compression_settings", {"color": settings.TC_DEFAULT, "normal": settings.TC_NORMALMAP, "data": settings.TC_MASKS, "grey": settings.TC_GRAYSCALE}[kind])
    if kind == "normal":
        asset.set_editor_property("flip_green_channel", False)
    if size:
        asset.set_editor_property("max_texture_size", size)
    EAL.save_loaded_asset(asset)
    return asset


def fbx_options(skeletal=False, skeleton=None, animation=False):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("automated_import_should_detect_type", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("import_as_skeletal", skeletal or animation)
    if animation:
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
        ui.set_editor_property("import_mesh", False)
        ui.set_editor_property("import_animations", True)
        ui.set_editor_property("skeleton", skeleton)
        data = ui.get_editor_property("anim_sequence_import_data")
        data.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
        data.set_editor_property("use_default_sample_rate", False)
        data.set_editor_property("remove_redundant_keys", False)
    elif skeletal:
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_animations", False)
        ui.set_editor_property("create_physics_asset", True)
        if skeleton:
            ui.set_editor_property("skeleton", skeleton)
        data = ui.get_editor_property("skeletal_mesh_import_data")
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        data.set_editor_property("import_morph_targets", False)
    else:
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_animations", False)
        data = ui.get_editor_property("static_mesh_import_data")
        data.set_editor_property("combine_meshes", True)
        data.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
        data.set_editor_property("auto_generate_collision", False)
        data.set_editor_property("generate_lightmap_u_vs", False)
        data.set_editor_property("build_nanite", False)
    return ui


def fbx(file, folder, name, **kind):
    # The older importer, on purpose: it knows that a Blender armature is not a bone.
    return run_import(file, folder, name, fbx_options(**kind), unreal.FbxFactory())


def assign(mesh, materials):
    """materials: a map from the start of a slot's name to a material."""
    skeletal = isinstance(mesh, unreal.SkeletalMesh)
    slots = list(mesh.get_editor_property("materials" if skeletal else "static_materials"))
    for index, slot in enumerate(slots):
        label = str(slot.get_editor_property("imported_material_slot_name")) or str(slot.get_editor_property("material_slot_name"))
        found = next((materials[key] for key in sorted(materials, key=len, reverse=True) if label.lower().startswith(key.lower())), None)
        if not found:
            note("no material for slot %s of %s" % (label[:40], mesh.get_name()))
            continue
        if skeletal:
            slot.set_editor_property("material_interface", found)
            slots[index] = slot
        else:
            mesh.set_material(index, found)
    if skeletal:
        mesh.set_editor_property("materials", slots)


# ---------------------------------------------------------------- materials

class Graph:
    """A material written as code: textures and parameters in, one piece of HLSL, results out."""

    def __init__(self, path, blend=None, unlit=False, two_sided=False, usage=()):
        folder, name = path.rsplit("/", 1)
        self.path = path
        self.m = EAL.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        MEL.delete_all_material_expressions(self.m)
        self.m.set_editor_property("blend_mode", blend or unreal.BlendMode.BLEND_OPAQUE)
        self.m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT if unlit else unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
        self.m.set_editor_property("two_sided", two_sided)
        for use in usage:
            MEL.set_base_material_usage(self.m, use, True)
        self.y = 0

    def node(self, kind, **props):
        n = MEL.create_material_expression(self.m, kind, -900, self.y)
        self.y += 170
        for key, value in props.items():
            n.set_editor_property(key, value)
        return n

    def link(self, a, b, pin, out=""):
        if not MEL.connect_material_expressions(a, out, b, pin):
            raise RuntimeError("%s: could not join %s.%s to %s.%s, which has %s" % (self.path, a.get_name(), out, b.get_name(), pin, list(MEL.get_material_expression_input_names(b))))

    def out(self, node, prop, pin=""):
        if not MEL.connect_material_property(node, pin, prop):
            raise RuntimeError("%s: could not reach %s from %s" % (self.path, prop, node.get_name()))

    def tex(self, asset, kind="color"):
        kinds = unreal.MaterialSamplerType
        return self.node(unreal.MaterialExpressionTextureObject, texture=asset, sampler_type={"color": kinds.SAMPLERTYPE_COLOR, "normal": kinds.SAMPLERTYPE_NORMAL, "data": kinds.SAMPLERTYPE_MASKS, "grey": kinds.SAMPLERTYPE_LINEAR_GRAYSCALE}[kind])

    def number(self, name, value):
        return self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=value)

    def code(self, text, result, inputs, extra=()):
        """inputs: (name, node) or (name, node, output pin). extra: further outputs as (name, type)."""
        types = {1: unreal.CustomMaterialOutputType.CMOT_FLOAT1, 2: unreal.CustomMaterialOutputType.CMOT_FLOAT2, 3: unreal.CustomMaterialOutputType.CMOT_FLOAT3, 4: unreal.CustomMaterialOutputType.CMOT_FLOAT4}
        c = MEL.create_material_expression(self.m, unreal.MaterialExpressionCustom, -350, self.y // 3)
        pins = []
        for item in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", item[0])
            pins.append(pin)
        c.set_editor_property("inputs", pins)
        more = []
        for name, size in extra:
            o = unreal.CustomOutput()
            o.set_editor_property("output_name", name)
            o.set_editor_property("output_type", types[size])
            more.append(o)
        c.set_editor_property("additional_outputs", more)
        c.set_editor_property("output_type", types[result])
        c.set_editor_property("code", text)
        for item in inputs:
            self.link(item[1], c, item[0], item[2] if len(item) > 2 else "")
        return c

    def to_pixel(self, node, out=""):
        """Some things are only known at the corners of a triangle; this carries them across it."""
        v = self.node(unreal.MaterialExpressionVertexInterpolator)
        names = list(MEL.get_material_expression_input_names(v))
        self.link(node, v, str(names[0]) if names else "", out)
        return v

    def done(self):
        errors = [str(e) for e in (MEL.recompile_material(self.m) or [])]
        EAL.save_loaded_asset(self.m)
        if errors:
            raise RuntimeError("%s: %s" % (self.path, " | ".join(errors)[:900]))
        return self.m


NOISE = """
struct F {
  float h(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float n(float3 x) { float3 i = floor(x), f = frac(x); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(h(i), h(i + float3(1,0,0)), f.x), lerp(h(i + float3(0,1,0)), h(i + float3(1,1,0)), f.x), f.y),
                lerp(lerp(h(i + float3(0,0,1)), h(i + float3(1,0,1)), f.x), lerp(h(i + float3(0,1,1)), h(i + float3(1,1,1)), f.x), f.y), f.z); }
  float b(float3 p) { return n(p) * 0.5 + n(p * 2.03 + 7.1) * 0.27 + n(p * 4.1 + 3.7) * 0.15 + n(p * 8.3) * 0.08; }
} fn;
"""
# Walls between the isometric camera and the knight open in a soft, dithered circle. Their shadows stay whole.
CUTAWAY = """
float3 a = Eye, ab = Cut.xyz + float3(0, 0, 30) - a; float far_ = length(ab); ab /= far_; float along = dot(World - a, ab); float r = length(World - a - ab * along);
float open_ = smoothstep(360.0, 210.0, r) * smoothstep(far_ - 90.0, far_ - 170.0, along) * smoothstep(-30.0, 40.0, World.z - Cut.z) * Cut.w;
float2 px = Parameters.SvPosition.xy + 5.588238 * float(View.StateFrameIndexMod8); return (open_ > 0.001 && frac(52.9829189 * frac(dot(px, float2(0.06711056, 0.00583715)))) < open_ * 1.02) ? 0.0 : Solid;
"""


def view_parameters():
    path = "/Game/World/MPC_View"
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    asset = TOOLS.create_asset("MPC_View", "/Game/World", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    cut = unreal.CollectionVectorParameter()
    cut.set_editor_property("parameter_name", "Cutaway")
    cut.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0))
    asset.set_editor_property("vector_parameters", [cut])
    EAL.save_loaded_asset(asset)
    return asset


def cutaway(g, solid=None, pin="", clip=0.02):
    """solid: what the mask was before, for leaves; nothing for walls."""
    g.m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    g.m.set_editor_property("opacity_mask_clip_value", clip)
    solid = solid or g.node(unreal.MaterialExpressionConstant, r=1.0)
    where = g.node(unreal.MaterialExpressionCollectionParameter)
    where.set_editor_property("collection", view_parameters())
    where.set_editor_property("parameter_name", "Cutaway")
    hole = g.code(CUTAWAY, 1, [("Eye", g.node(unreal.MaterialExpressionCameraPositionWS)), ("Cut", where), ("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Solid", solid, pin)])
    both = g.node(unreal.MaterialExpressionShadowReplace)
    g.link(hole, both, "Default")
    g.link(solid, both, "Shadow", pin)
    g.out(both, P.MP_OPACITY_MASK)


SKIN = [unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH]
INSTANCED = [unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES]


def painted(path, base, normal, orm, usage=SKIN, glow=None, two_sided=True, body="", extra=()):
    """Colour, relief, and shade-roughness-metal from pictures. body may change c, orm or e."""
    g = Graph(path, two_sided=two_sided, usage=usage)
    uv = g.node(unreal.MaterialExpressionTextureCoordinate)
    inputs = [("Uv", uv), ("Base", g.tex(base)), ("Orm", g.tex(orm, "data"))]
    if glow:
        inputs.append(("Glow", g.tex(glow, "grey")))
    inputs += [(name, g.number(name, value)) for name, value in extra]
    c = g.code(NOISE + "float3 c = Texture2DSample(Base, BaseSampler, Uv).rgb; float3 orm = Texture2DSample(Orm, OrmSampler, Uv).rgb; float3 e = 0;\n"
               + ("float gl = Texture2DSample(Glow, GlowSampler, Uv).r;\n" if glow else "") + body + "\nEmit = e; Rough = orm.g; Metal = orm.b; Shade = orm.r; return c;", 3, inputs,
               [("Emit", 3), ("Rough", 1), ("Metal", 1), ("Shade", 1)])
    g.out(c, P.MP_BASE_COLOR)
    g.out(c, P.MP_EMISSIVE_COLOR, "Emit")
    g.out(c, P.MP_ROUGHNESS, "Rough")
    g.out(c, P.MP_METALLIC, "Metal")
    g.out(c, P.MP_AMBIENT_OCCLUSION, "Shade")
    n = g.node(unreal.MaterialExpressionTextureSample, texture=normal, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    g.link(uv, n, "UVs")
    g.out(n, P.MP_NORMAL, "RGB")
    return g.done()


# ---------------------------------------------------------------- stages

def knight():
    src, to = os.path.join(ART, "Characters", "VoidKnight"), "/Game/Characters/VoidKnight"
    t = {k: texture(os.path.join(src, "T_VoidKnight_%s.png" % k), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"), ("Glow", "grey"))}
    steel = painted(to + "/M_VoidKnight", t["BaseColor"], t["Normal"], t["ORM"], glow=t["Glow"], extra=[("Pulse", 0.0)],
                    body="e = float3(0.30, 0.06, 1.0) * gl * gl * (5.0 + 16.0 * Pulse);")

    # The wound: a night sky with real depth. Each pixel looks along its own line into the chest.
    g = Graph(to + "/M_VoidCore", usage=SKIN, two_sided=True)
    place = g.to_pixel(g.node(unreal.MaterialExpressionPreSkinnedPosition))
    look = g.node(unreal.MaterialExpressionTransform, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    g.link(g.node(unreal.MaterialExpressionCameraVectorWS), look, str(MEL.get_material_expression_input_names(look)[0]))
    c = g.code(NOISE + """
float3 p = Place * 0.11; float3 d = -normalize(Look); float3 sum = 0; float left = 1; float jit = fn.h(Place * 9.7);
for (int i = 0; i < 9; ++i) {
  float3 q = p + d * (float(i) + jit) * 0.42; q.xy += 0.35 * sin(q.zx * 0.8 + T * 0.13);
  float a = fn.b(q * 0.9 + float3(0, 0, T * 0.05)); float wisp = pow(saturate(1.0 - abs(a - 0.5) * 7.5), 3.0) * smoothstep(0.36, 0.62, fn.n(q * 0.55 + 4.0));
  sum += left * wisp * lerp(float3(0.16, 0.03, 0.75), float3(0.80, 0.30, 1.0), saturate(a * 1.6 - 0.35)) * 0.95; left *= 0.86; }
for (int k = 0; k < 3; ++k) { float3 q = (p + d * (1.2 + k * 1.3)) * (3.6 + k); float3 c0 = floor(q); float r = fn.h(c0 + k * 13.0); float3 o = frac(q) - 0.5 - 0.3 * (float3(fn.h(c0 + 3.1), fn.h(c0 + 5.7), fn.h(c0 + 9.2)) - 0.5);
  sum += step(0.80, r) * smoothstep(0.13, 0.0, length(o)) * (2.0 + 5.0 * frac(r * 57.0)) * (0.75 + 0.25 * sin(T * 2.0 + r * 90.0)) * float3(0.75, 0.66, 1.0); }
float eyes = Shade.r; return sum * (1.0 + 2.2 * Pulse) + eyes * float3(5.5, 1.5, 17.0) * (1.0 + Pulse);""", 3,
               [("Place", place), ("Look", look), ("T", g.node(unreal.MaterialExpressionTime)), ("Pulse", g.number("Pulse", 0.0)), ("Shade", g.node(unreal.MaterialExpressionVertexColor))])
    g.out(c, P.MP_EMISSIVE_COLOR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=0.0), P.MP_BASE_COLOR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=0.0), P.MP_SPECULAR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=1.0), P.MP_ROUGHNESS)
    core = g.done()

    g = Graph(to + "/M_Obsidian", usage=INSTANCED)
    g.out(g.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0.012, 0.009, 0.02, 1)), P.MP_BASE_COLOR)
    g.out(g.node(unreal.MaterialExpressionConstant, r=0.22), P.MP_ROUGHNESS)
    g.done()

    mesh = fbx(os.path.join(src, "SK_VoidKnight.fbx"), to, "SK_VoidKnight", skeletal=True)
    assign(mesh, {"M_VoidKnight": steel, "M_VoidCore": core})
    EAL.save_loaded_asset(mesh)
    box = mesh.get_bounds().box_extent
    note("knight is %.0f cm tall and %.0f cm wide" % (box.z * 2, max(box.x, box.y) * 2))
    if not 150 < box.z * 2 < 280:
        raise RuntimeError("the knight arrived at the wrong size")
    moves(mesh, os.path.join(src, "Anims"), to + "/Anims")
    EAL.save_directory(to)


def moves(mesh, src, to):
    skeleton = mesh.get_editor_property("skeleton")
    EAL.save_loaded_asset(skeleton)
    lengths = []
    for file in sorted(os.listdir(src)):
        if file.endswith(".fbx"):
            name = file[:-4]
            clip = fbx(os.path.join(src, file), to, name, animation=True, skeleton=skeleton)
            lengths.append("%s %.2fs" % (name, clip.get_play_length()))
            EAL.save_loaded_asset(clip)
    note("movements: " + ", ".join(lengths))


def staff():
    src, to = os.path.join(ART, "Weapons"), "/Game/Weapons/Staff"
    t = {k: texture(os.path.join(src, "T_Staff_%s.png" % k), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"), ("Glow", "grey"))}
    m = painted(to + "/M_Staff", t["BaseColor"], t["Normal"], t["ORM"], usage=[], glow=t["Glow"], two_sided=False, extra=[("Heat", 0.35)], body="e = float3(1.0, 0.24, 0.035) * gl * (0.6 + 13.0 * Heat);")
    mesh = fbx(os.path.join(src, "SM_Staff.fbx"), to, "SM_Staff")
    assign(mesh, {"M_Staff": m})
    EAL.save_loaded_asset(mesh)
    size = mesh.get_bounding_box()
    note("staff runs from %.0f to %.0f cm" % (size.min.z, size.max.z))


def husk():
    src, to = os.path.join(ART, "Characters", "Husk"), "/Game/Characters/Husk"
    t = {k: texture(os.path.join(src, "T_Husk_%s.png" % k), to, kind) for k, kind in (("BaseColor", "color"), ("Normal", "normal"), ("ORM", "data"))}
    m = painted(to + "/M_Husk", t["BaseColor"], t["Normal"], t["ORM"], extra=[("Burn", 0.0), ("HitFlash", 0.0)], body="""
float a = fn.b(float3(Uv * 26.0, 1.0)); float edge = smoothstep(Burn * 1.25 - 0.20, Burn * 1.25, a); c = lerp(c * 0.05, c, Burn > 0.001 ? edge : 1.0);
e = Burn > 0.001 ? float3(1.0, 0.20, 0.02) * 22.0 * smoothstep(0.10, 0.0, abs(a - Burn * 1.25 + 0.06)) * (1.0 - 0.6 * Burn) : 0; e += float3(1.0, 0.35, 0.12) * HitFlash * 1.6;""")
    mesh = fbx(os.path.join(src, "SK_Husk.fbx"), to, "SK_Husk", skeletal=True)
    assign(mesh, {"M_Husk": m})
    EAL.save_loaded_asset(mesh)
    note("husk is %.0f cm tall" % (mesh.get_bounds().box_extent.z * 2))
    moves(mesh, os.path.join(src, "Anims"), to + "/Anims")
    EAL.save_directory(to)


def effects():
    def sheet(name, blend, code):
        g = Graph("/Game/FX/" + name, blend=blend, unlit=True, two_sided=True, usage=INSTANCED)
        def data(i):
            return g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=i, const_default_value=0.5)
        two = g.node(unreal.MaterialExpressionAppendVector)
        g.link(data(0), two, "A"); g.link(data(1), two, "B")
        four = g.node(unreal.MaterialExpressionAppendVector)
        g.link(two, four, "A"); g.link(data(5), four, "B")
        rgb = g.node(unreal.MaterialExpressionPerInstanceCustomData3Vector, data_index=2)
        c = g.code(NOISE + "float2 u = Uv * 2.0 - 1.0; float age = A.x, seed = A.y, power = A.z; float r = length(u); float alpha = 0; float3 col = 0;\n" + code + "\nOpacity = saturate(alpha); return col;", 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("T", g.node(unreal.MaterialExpressionTime)), ("A", g.to_pixel(four)), ("Tint", g.to_pixel(rgb))], [("Opacity", 1)])
        g.out(c, P.MP_EMISSIVE_COLOR)
        fade = g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=14.0)
        g.link(c, fade, "Opacity", "Opacity")
        if blend == unreal.BlendMode.BLEND_ADDITIVE:
            mul = g.node(unreal.MaterialExpressionMultiply)
            g.link(c, mul, "A"); g.link(fade, mul, "B")
            g.out(mul, P.MP_EMISSIVE_COLOR)
        g.out(fade, P.MP_OPACITY)
        g.done()

    add, see = unreal.BlendMode.BLEND_ADDITIVE, unreal.BlendMode.BLEND_TRANSLUCENT
    # Ragged tongues that are eaten away as they age: white-hot, then orange, then a dull red edge.
    sheet("M_FxFlame", add, """
float2 q = u; q.y += age * 0.35; float3 s = float3(q * 1.7, seed * 31.0 + T * 0.9); q += (float2(fn.b(s + 3.0), fn.b(s + 11.0)) - 0.5) * 0.85;
float body = 1.0 - length(q * float2(1.15, 0.92)); float n1 = fn.b(float3(u * 2.6 + float2(0, -T * 1.1), seed * 57.0)); float heat = body * 1.25 + (n1 - 0.52) * 1.5 - age * 0.80;
alpha = smoothstep(0.0, 0.30, heat) * smoothstep(1.0, 0.86, r) * power; float h = saturate(heat * 1.25);
col = lerp(float3(0.55, 0.045, 0.004), float3(1.0, 0.27, 0.035), smoothstep(0.05, 0.42, h)); col = lerp(col, float3(1.0, 0.72, 0.34), smoothstep(0.50, 0.95, h)); col *= 13.0 * (0.35 + h);""")
    sheet("M_FxEmber", add, "float2 q = u * float2(1.0, 2.4); float core = exp(-dot(q, q) * 7.0); alpha = core * (1.0 - age * age) * power * smoothstep(1.0, 0.8, r); col = lerp(Tint, 1.0, core * 0.45) * 26.0 * (1.15 - age);")
    sheet("M_FxSmoke", see, """
float3 s = float3(u * 1.5, seed * 41.0 + T * 0.12); float d = fn.b(s + fn.b(s * 1.8 + 5.0) * 1.3); alpha = smoothstep(0.30, 0.75, d + (1.0 - r) * 0.55 - 0.28) * smoothstep(1.0, 0.45, r) * power * smoothstep(0.0, 0.12, age) * (1.0 - age); col = Tint * (0.5 + d) * 1.2;""")
    EAL.save_directory("/Game/FX")


def sounds():
    src = os.path.join(ART, "Audio")
    done = []
    for file in sorted(os.listdir(src)):
        if file.endswith(".wav"):
            name = file[:-4]
            wave = run_import(os.path.join(src, file), "/Game/Audio", name)
            if name in ("menu", "wind", "greyhaven", "dusk"):
                wave.set_editor_property("looping", True)
            EAL.save_loaded_asset(wave)
            done.append(name)
    note("sounds: " + ", ".join(done))


def greyhaven():
    src, to = os.path.join(ART, "World", "Greyhaven"), "/Game/World/Greyhaven"
    tex = {}
    for file in sorted(os.listdir(os.path.join(src, "Textures"))):
        key = file[5:-4]
        kind = "normal" if key.endswith("_Normal") else "data" if key in ("Noise", "Mask") else "color"
        tex[key] = texture(os.path.join(src, "Textures", file), to + "/Textures", kind)
    clamp = unreal.TextureAddress.TA_CLAMP
    tex["Mask"].set_editor_property("address_x", clamp); tex["Mask"].set_editor_property("address_y", clamp)

    def surface(name, base, normal, scale, tint, rough, bump, spread=0.62, wet=0.25):
        g = Graph(to + "/M_GH_" + name, two_sided=False)
        c = g.code("""
float2 w = Uv * %f; float3 t = Texture2DSample(Base, BaseSampler, w).rgb; float3 big = Texture2DSample(Noise, NoiseSampler, World.xy * 0.00043 + World.z * 0.0005).rgb; float3 fine = Texture2DSample(Noise, NoiseSampler, Uv * 0.23 + World.z * 0.0007).rgb;
float3 a = t * %f * float3(%f, %f, %f) * (0.70 + 0.62 * big.g) * (0.62 + 0.80 * fine.r); float grime = smoothstep(0.40, 0.75, fine.g * 0.7 + big.r * 0.4); a = lerp(a, a * float3(0.36, 0.31, 0.27), grime * 0.7);
a = lerp(dot(a, float3(0.3, 0.55, 0.15)), a, %f); a *= 0.35 + 0.95 * Shade.r; float damp = saturate(grime * 0.7 + smoothstep(180.0, 0.0, World.z) * 0.35) * %f;
a *= 1.0 - 0.45 * damp; Rough = saturate(%f + (0.5 - t.g) * 0.25 - damp * 0.45); Ao = saturate(Shade.r * 1.25);
float3 n = Texture2DSample(Relief, ReliefSampler, w).xyz; n = float3(n.xy * 2.0 - 1.0, 0); n.xy *= %f; n.z = sqrt(saturate(1.0 - dot(n.xy, n.xy))) + 0.15; Bump = normalize(n); return a;""" % (scale, 1.9, *tint, spread, wet, rough, bump), 3,
                   [("Uv", g.node(unreal.MaterialExpressionTextureCoordinate)), ("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Shade", g.node(unreal.MaterialExpressionVertexColor)), ("Base", g.tex(tex[base])), ("Relief", g.tex(tex[normal], "normal")), ("Noise", g.tex(tex["Noise"], "data"))],
                   [("Rough", 1), ("Ao", 1), ("Bump", 3)])
        g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao"); g.out(c, P.MP_NORMAL, "Bump")
        cutaway(g)
        return g.done()

    mats = {"M_GH_Wall": surface("Wall", "Rock_BaseColor", "Rock_Normal", .50, (.40, .38, .37), .82, 1.35), "M_GH_Wood": surface("Wood", "Wood_BaseColor", "Wood_Normal", .55, (.42, .37, .34), .80, 1.2, .5),
            "M_GH_Plaster": surface("Plaster", "Plaster_BaseColor", "Plaster_Normal", .42, (.44, .41, .37), .90, .8, .5), "M_GH_Thatch": surface("Thatch", "Thatch_BaseColor", "Thatch_Normal", .70, (.95, .86, .72), .95, 1.3, .6, .1),
            "M_GH_Metal": surface("Metal", "Rock_BaseColor", "Rock_Normal", 1.3, (.11, .095, .09), .48, .7, .5), "M_GH_Cloth": surface("Cloth", "Wood_BaseColor", "Cloth_Normal", 1.6, (.10, .045, .04), .95, .8, .8), "M_GH_Bark": surface("Bark", "Bark_BaseColor", "Bark_Normal", .70, (.44, .41, .39), .88, 1.5, .5)}

    g = Graph(to + "/M_GH_Ground")
    g.m.set_editor_property("tangent_space_normal", False)
    c = g.code("""
float2 p = World.xy * 0.01; float3 k = Texture2DSample(Mask, MaskSampler, (p - float2(-40, -32)) / float2(80, 64)).rgb; float3 big = Texture2DSample(Noise, NoiseSampler, p * 0.031).rgb, mid = Texture2DSample(Noise, NoiseSampler, p * 0.17).rgb;
float3 g1 = Texture2DSample(Grass, GrassSampler, p * 0.36).rgb, g2 = Texture2DSample(Moss, MossSampler, p * 0.21 + 0.3).rgb, m1 = Texture2DSample(Dirt, DirtSampler, p * 0.42).rgb; g1 *= 0.45 + 1.7 * Texture2DSample(Grass, GrassSampler, p.yx * 0.113 + 0.4).g; g1 = lerp(dot(g1, float3(0.3, 0.55, 0.15)), g1, 0.5);
float3 gr = lerp(g1, g2 * 0.8, smoothstep(0.35, 0.65, big.g * 0.6 + mid.r * 0.4)) * float3(0.72, 0.72, 0.62) * (0.5 + 0.8 * big.b); float hm = m1.g + mid.g * 0.25, hg = g1.g * 0.8 + mid.b * 0.25; float w = saturate((k.r * 1.5 - 0.30 + (hm - hg) * 0.55) * 2.2);
float3 mud = m1 * float3(0.62, 0.57, 0.53) * (0.55 + 0.75 * big.r); mud *= 1.0 - 0.42 * k.r * (1.0 - smoothstep(0.42, 0.58, mid.r)); float3 a = lerp(gr, mud, w); a = lerp(a, mud * 0.8, k.g * (1.0 - k.r) * 0.8);
float pud = smoothstep(0.46, 0.66, k.b * 1.10 - m1.g * 0.70 + (mid.g - 0.5) * 0.85 + (Texture2DSample(Noise, NoiseSampler, p * 0.55).b - 0.5) * 0.35 + 0.10 * k.r) * w; float damp = w * (0.55 + 0.45 * k.b);
float3 n = lerp(Texture2DSample(GrassN, GrassNSampler, p * 0.36).xyz, Texture2DSample(DirtN, DirtNSampler, p * 0.42).xyz, w); n.xy = (n.xy * 2.0 - 1.0) * lerp(1.7, 2.1, w) * (1.0 - 0.97 * pud);
float3 gn = normalize(lerp(Up, float3(0, 0, 1), pud)); Bump = normalize(gn + float3(n.x, n.y, 0) * 0.8 + pud * float3(sin(p.x * 9.0 + T * 1.4), cos(p.y * 11.0 + T * 1.1), 0) * 0.010);
a *= (0.35 + 0.95 * Shade.r) * (1.0 - 0.40 * damp); a = lerp(a, a * 0.22, pud * 0.9); Rough = lerp(0.95, 0.06, max(pud, damp * 0.50)); Ao = saturate(Shade.r * 1.25); return a;""", 3,
               [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("Up", g.node(unreal.MaterialExpressionVertexNormalWS)), ("T", g.node(unreal.MaterialExpressionTime)), ("Shade", g.node(unreal.MaterialExpressionVertexColor)), ("Mask", g.tex(tex["Mask"], "data")), ("Noise", g.tex(tex["Noise"], "data")), ("Grass", g.tex(tex["Grass_BaseColor"])), ("Moss", g.tex(tex["Moss_BaseColor"])), ("Dirt", g.tex(tex["Dirt_BaseColor"])), ("GrassN", g.tex(tex["Grass_Normal"], "normal")), ("DirtN", g.tex(tex["Dirt_Normal"], "normal"))],
               [("Rough", 1), ("Ao", 1), ("Bump", 3)])
    g.out(c, P.MP_BASE_COLOR); g.out(c, P.MP_ROUGHNESS, "Rough"); g.out(c, P.MP_AMBIENT_OCCLUSION, "Ao"); g.out(c, P.MP_NORMAL, "Bump")
    mats["M_GH_Ground"] = g.done()

    g = Graph(to + "/M_GH_Glass", unlit=True, two_sided=True)
    g.out(g.code("float a = Texture2DSample(Noise, NoiseSampler, World.xz * 0.0035 + World.y * 0.003 + float2(0, T * 0.02)).r; float b = Texture2DSample(Noise, NoiseSampler, World.xz * 0.016).g; return float3(2.6, 0.62, 0.10) * (0.35 + 1.2 * a) * (0.5 + 0.7 * b) * (0.9 + 0.1 * sin(T * 7.0 + World.x * 0.02));", 3,
                 [("World", g.node(unreal.MaterialExpressionWorldPosition)), ("T", g.node(unreal.MaterialExpressionTime)), ("Noise", g.tex(tex["Noise"], "data"))]), P.MP_EMISSIVE_COLOR)
    mats["M_GH_Glass"] = g.done()

    for name, picture, sway, tint in (("Tuft", "Tufts", 13.0, "float3(0.62, 0.60, 0.50) * (0.45 + 0.75 * saturate(1.0 - Uv2.y))"), ("Leaf", "Branch", 5.0, "lerp(float3(0.55, 0.52, 0.44), float3(0.95, 0.36, 0.18), Shade.r * 0.6)")):
        g = Graph(to + "/M_GH_" + name, blend=unreal.BlendMode.BLEND_MASKED, two_sided=True)
        g.m.set_editor_property("opacity_mask_clip_value", 0.38)
        uv, shade, world, time_ = g.node(unreal.MaterialExpressionTextureCoordinate), g.node(unreal.MaterialExpressionVertexColor), g.node(unreal.MaterialExpressionWorldPosition), g.node(unreal.MaterialExpressionTime)
        c = g.code("float4 t = Texture2DSample(Pic, PicSampler, Uv); float2 Uv2 = frac(Uv * %s); Cut = t.a; return lerp(dot(t.rgb, float3(0.3, 0.55, 0.15)), t.rgb, 0.65) * %s * (0.75 + 0.45 * Shade.g);" % ("2.0" if name == "Tuft" else "1.0", tint), 3, [("Uv", uv), ("Shade", shade), ("Pic", g.tex(tex[picture]))], [("Cut", 1)])
        g.out(c, P.MP_BASE_COLOR); cutaway(g, c, "Cut", 0.38)
        g.out(g.node(unreal.MaterialExpressionConstant, r=0.95), P.MP_ROUGHNESS); g.out(g.node(unreal.MaterialExpressionConstant, r=0.1), P.MP_SPECULAR)
        up = "saturate(1.0 - frac(Uv.y * 2.0 - 0.0001))" if name == "Tuft" else "1.0"
        g.out(g.code("float k = %s; k *= k; float s = sin(T * 1.7 + World.x * 0.007 + World.y * 0.005) * 0.5 + sin(T * 0.6 + World.x * 0.0021) * 0.8 + 0.35; return float3(s, s * 0.35, -abs(s) * 0.15) * k * %f;" % (up, sway), 3, [("Uv", uv), ("World", world), ("T", time_)]), P.MP_WORLD_POSITION_OFFSET)
        mats["M_GH_" + name] = g.done()

    g = Graph(to + "/M_GH_Sky", unlit=True, two_sided=True)
    g.m.set_editor_property("is_sky", True)
    g.out(g.code("""float3 d = normalize(-Look); float2 uv = float2(atan2(d.y, d.x) / 6.2831853 + 0.63, acos(clamp(max(d.z, 0.012), -1.0, 1.0)) / 3.14159265); float3 s = Texture2DSampleLevel(Sky, SkySampler, uv, 0).rgb;
s = lerp(dot(s, float3(0.3, 0.55, 0.15)), s, 0.55) * float3(1.0, 0.86, 0.84); float n = Texture2DSampleLevel(Noise, NoiseSampler, d.xy / (d.z + 0.25) * 0.22 + T * 0.0012, 0).g; return s * (0.45 + 0.75 * n) * 0.95;""", 3,
                 [("Look", g.node(unreal.MaterialExpressionCameraVectorWS)), ("Sky", g.tex(tex["SkyDusk"])), ("Noise", g.tex(tex["Noise"], "data")), ("T", g.node(unreal.MaterialExpressionTime))]), P.MP_EMISSIVE_COLOR)
    sky = g.done()

    layout = json.load(open(os.path.join(src, "layout.json")))
    meshes = []
    for name in layout["meshes"]:
        mesh = fbx(os.path.join(src, name + ".fbx"), to + "/Pieces", name)
        assign(mesh, mats)
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(mesh)
        meshes.append(mesh)
    note("%d village pieces" % len(meshes))
    EAL.save_directory(to)
    build_map(layout, meshes, sky)


def build_map(layout, meshes, sky):
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    path = "/Game/Maps/Greyhaven"
    if EAL.does_asset_exist(path):
        levels.load_level(path)
        for actor in actors.get_all_level_actors():
            actors.destroy_actor(actor)
    else:
        levels.new_level(path)
    V, R = unreal.Vector, unreal.Rotator

    def put(kind, at=(0, 0, 0), turn=(0, 0, 0), label=None, folder=None):
        actor = actors.spawn_actor_from_class(kind, V(*at), R(roll=turn[0], pitch=turn[1], yaw=turn[2]))
        if label:
            actor.set_actor_label(label)
        if folder:
            actor.set_folder_path(folder)
        return actor

    def model(mesh, at=(0, 0, 0), size=(1, 1, 1), label=None, folder="Village", solid=True, shadow=True):
        actor = put(unreal.StaticMeshActor, at, label=label or mesh.get_name(), folder=folder)
        part = actor.static_mesh_component
        part.set_mobility(unreal.ComponentMobility.STATIC)
        part.set_static_mesh(mesh)
        actor.set_actor_scale3d(V(*size))
        part.set_collision_profile_name("BlockAll" if solid else "NoCollision")
        part.set_cast_shadow(shadow)
        return actor

    for mesh in meshes:
        card = "Tuft" in mesh.get_name() or "Leaf" in mesh.get_name()
        model(mesh, solid=not card, shadow=not card)

    def light(kind, at, turn, label, **props):
        actor = put(kind, at, turn, label, "Light")
        part = actor.get_component_by_class(unreal.LightComponentBase)
        part.set_mobility(unreal.ComponentMobility.MOVABLE)
        for key, value in props.items():
            part.set_editor_property(key, value)
        return part

    def colour(r, g, b):
        return unreal.LinearColor(r, g, b, 1).to_rgbe() if False else unreal.Color(int(b * 255), int(g * 255), int(r * 255), 255)

    light(unreal.DirectionalLight, (0, 0, 3000), (0, -11, 152), "Last sun", intensity=12.0, light_color=colour(1.0, 0.56, 0.36), dynamic_shadow_distance_movable_light=6500.0, dynamic_shadow_cascades=3, light_source_angle=1.2)
    dome = model(EAL.load_asset("/Engine/BasicShapes/Sphere"), size=(900, 900, 900), label="Sky", folder="Light", solid=False, shadow=False)
    dome.static_mesh_component.set_material(0, sky)
    light(unreal.SkyLight, (0, 0, 800), (0, 0, 0), "Sky light", intensity=4.5, real_time_capture=False, sky_distance_threshold=15000.0, light_color=colour(0.80, 0.82, 1.0), lower_hemisphere_is_black=False)
    fog = put(unreal.ExponentialHeightFog, (0, 0, -60), label="Cold fog", folder="Light").get_component_by_class(unreal.ExponentialHeightFogComponent)
    for key, value in dict(fog_density=0.05, fog_height_falloff=0.11, start_distance=250.0, fog_max_opacity=0.94, fog_inscattering_luminance=unreal.LinearColor(0.14, 0.13, 0.17, 1), directional_inscattering_luminance=unreal.LinearColor(0.50, 0.17, 0.07, 1), directional_inscattering_exponent=7.0).items():
        try:
            fog.set_editor_property(key, value)
        except Exception as error:
            note("fog: %s" % error)
    units = unreal.LightUnits.CANDELAS
    for i, (x, y, z, size, kind) in enumerate(layout["lights"]):
        if kind == "g":
            light(unreal.PointLight, (x, y, z), (0, 0, 0), "Window %02d" % i, intensity_units=units, intensity=5.0 * size, light_color=colour(1.0, 0.42, 0.14), attenuation_radius=520.0, cast_shadows=False, source_radius=12.0)
    for i, (x, y, z) in enumerate(layout["lamps"]):
        light(unreal.PointLight, (x, y, z), (0, 0, 0), "Lamp %02d" % i, intensity_units=units, intensity=15.0, light_color=colour(1.0, 0.45, 0.16), attenuation_radius=850.0, cast_shadows=i in (0, 1), source_radius=6.0)

    volume = put(unreal.PostProcessVolume, label="Look", folder="Light")
    volume.set_editor_property("unbound", True)
    look = volume.get_editor_property("settings")
    for key, value in dict(auto_exposure_min_brightness=0.05, auto_exposure_max_brightness=1.6, auto_exposure_bias=0.9, bloom_intensity=0.75, vignette_intensity=0.55, film_grain_intensity=0.18, ambient_occlusion_intensity=0.75, ambient_occlusion_radius=90.0,
                           color_saturation=unreal.Vector4(0.86, 0.86, 0.90, 1.0), color_contrast=unreal.Vector4(1.10, 1.10, 1.10, 1.0), motion_blur_amount=0.0).items():
        try:
            look.set_editor_property("override_" + key, True)
            look.set_editor_property(key, value)
        except Exception as error:
            note("look: %s" % error)
    volume.set_editor_property("settings", look)

    x0, y0, x1, y1 = layout["bounds"]
    cube = EAL.load_asset("/Engine/BasicShapes/Cube")
    for at, size in (((x0, 0, 300), (.5, 60, 12)), ((x1, 0, 300), (.5, 60, 12)), ((0, y0, 300), (70, .5, 12)), ((0, y1, 300), (70, .5, 12))):
        model(cube, at, size, "Edge of the village", "Edges", True, False).set_actor_hidden_in_game(True)

    x, y, z = layout["start"]
    put(unreal.PlayerStart, (x + 120, y, z + 110), (0, 0, -8), "Start here")
    enemy = unreal.load_class(None, "/Script/AshesOfEternity.AOEEnemy")
    for i, (hx, hy, hz) in enumerate(layout["husks"] if HUSKS_READY else []):
        put(enemy, (hx, hy, hz + 95), (0, 0, 40 * i), "Husk %d" % i, "Husks")
    mood = put(unreal.load_class(None, "/Script/AshesOfEternity.AOELevelMood"), label="Mood")
    mood.set_editor_property("music", "greyhaven")
    mood.set_editor_property("ambience", "wind")
    mood.set_editor_property("opens_on_title", False)  # straight into the village while we are testing
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.load_class(None, "/Script/AshesOfEternity.AOEGameMode"))
    if not levels.save_current_level():
        raise RuntimeError("the map could not be saved")
    note("map saved with %d things in it" % len(actors.get_all_level_actors()))


# The husk stage waits until its new body has been approved. See Docs/CreatureDirection.md.
STAGES = [knight, staff, effects, sounds, greyhaven]
HUSKS_READY = False


def main():
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    order = os.path.join(ROOT, "Tools", "run_setup.txt")  # which stages to run, or "all"
    wanted = open(order).read().split() if os.path.exists(order) else sys.argv[1:]
    wanted = [w for w in wanted if w != "all" and not w.startswith("-")]
    result = {}
    for stage in STAGES:
        if wanted and stage.__name__ not in wanted:
            continue
        begun = time.time()
        try:
            stage()
            result[stage.__name__] = "ok in %d s" % (time.time() - begun)
        except Exception:
            result[stage.__name__] = "FAILED: " + traceback.format_exc()[-1800:]
            unreal.log_error("AOE setup, %s: %s" % (stage.__name__, traceback.format_exc()))
        with open(os.path.join(ROOT, "SetupResult.json"), "w") as f:
            json.dump(dict(result=result, notes=notes), f, indent=1)
    unreal.log("AOE setup finished: " + json.dumps(result)[:1500])


main()

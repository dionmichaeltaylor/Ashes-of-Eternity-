extends SceneTree
var n:=0
var game:Node3D
func check(ok:bool,label:String)->void:
 n+=1
 if not ok:push_error("LIGHTING CHECK FAILED: "+label);quit(1);assert(ok,label)
func _initialize()->void:call_deferred("run")
func run()->void:
 game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame;game.menu.visible=false;game.menu.set_process(false);game.set_process(false);game.begin_campaign(0,true)
 var w:GreyhavenWorld=game.greyhaven_world
 var active:=not OS.get_cmdline_user_args().has("--lighting-baseline")
 var r2:=active and not OS.get_cmdline_user_args().has("--lighting-r1")
 var r3:=r2 and not OS.get_cmdline_user_args().has("--lighting-r2")
 var read_fill:=1.7 if r3 else (1.0 if r2 else 0.0)
 check(w.lighting_review_active==active and w.lighting_r2_active==r2 and w.lighting_r3_active==r3,"correct isolated profile")
 check(ProjectSettings.get_setting("rendering/renderer/rendering_method")=="mobile","project Mobile renderer")
 check(ProjectSettings.get_setting("rendering/anti_aliasing/quality/msaa_3d")==1,"original 2x MSAA retained")
 check(is_equal_approx(w.env.tonemap_exposure,1.12),"same exposure")
 check(w.env.tonemap_mode==(Environment.TONE_MAPPER_ACES if active and not r2 else Environment.TONE_MAPPER_AGX),"verified actual enum")
 check(w.sun.light_color==(Color(.90,.91,.92) if r3 else (Color(.91,.90,.87) if r2 else (Color(.69,.79,1.0) if active else Color(.78,.85,.97)))),"profile direct key colour")
 check(w.env.ambient_light_color==(Color(.76,.78,.81) if r2 else (Color(.69,.75,.88) if active else Color(.57,.64,.75))),"profile sky fill colour")
 check(w.env.glow_enabled and w.env.glow_bloom==0.0,"bounded glow")
 check(not w.env.ssao_enabled and not w.env.ssil_enabled and not w.env.ssr_enabled and not w.env.sdfgi_enabled and not w.env.volumetric_fog_enabled,"unsupported effects disabled")
 check(w.sun.shadow_enabled and w.sun.directional_shadow_max_distance<=46,"one bounded sun")
 var lights:=0
 for om in w.find_children("*","OmniLight3D",true,false):
  lights+=1
  check(not om.shadow_enabled,"no expensive shadowed practical: "+om.name)
  check(om.omni_range<=6.3,"bounded practical radius "+om.name)
 var uv2_surfaces:=0;var total_surfaces:=0
 for mi in w.structure_meshes:
  if not is_instance_valid(mi) or mi.mesh==null:continue
  for i in mi.mesh.get_surface_count():
   var arr:=mi.mesh.surface_get_arrays(i)
   if arr.is_empty():continue
   total_surfaces+=1
   if arr[Mesh.ARRAY_TEX_UV2]!=null and not arr[Mesh.ARRAY_TEX_UV2].is_empty():uv2_surfaces+=1
 check(total_surfaces>0,"actual placed static surface audit")
 check(is_equal_approx(float(w.floor_material.get_shader_parameter("contact_darkness")),.23 if r2 else (.27 if active else .18)),"same context mask with reversible contact strength")
 check(is_equal_approx(float(w.floor_material.get_shader_parameter("ground_style_r2")),1.0 if r2 else 0.0),"ground art style reversibility")
 check(is_equal_approx(float(w.floor_material.get_shader_parameter("ground_style_r3")),1.0 if r3 else 0.0),"R3 ground correction reversibility")
 check(is_equal_approx(game.greyhaven_r2_readability(),read_fill),"actor review fill scoped to Greyhaven")
 if game.player.mesh.material_override.shader.resource_path=="res://shaders/body.gdshader":
  check(is_equal_approx(float(game.player.mesh.get_instance_shader_parameter("greyhaven_readability")),read_fill),"actual Vessel material instance fill")
 for e in game.enemies:
  if e.mesh.material_override is ShaderMaterial and e.mesh.material_override.shader.resource_path=="res://shaders/body.gdshader":
   check(is_equal_approx(float(e.mesh.get_instance_shader_parameter("greyhaven_readability")),read_fill),"actual enemy pool material instance fill")
 check(w.floor_material.get_shader_parameter("ground_context")!=null and w.floor_material.get_shader_parameter("street_mask")!=null,"existing actual footprint and ground context")
 for phase in [false,true,false,true]:
  w.set_liberated(phase)
  check(is_equal_approx(w.env.tonemap_exposure,1.12),"phase unchanged exposure")
  check(is_equal_approx(w.env.ambient_light_energy,(.54 if phase else .51) if r2 else ((.65 if phase else .62) if active else (.37 if phase else .40))),"phase ambient fill")
  check(is_equal_approx(w.sun.light_energy,(1.32 if phase else 1.45) if r2 else ((1.08 if phase else 1.19) if active else (1.25 if phase else 1.37))),"phase sky key")
  check(is_equal_approx(w.env.fog_density,(.0044 if phase else .0054) if r2 else ((.0037 if phase else .0050) if active else (.0055 if phase else .0065))),"phase haze")
  for lamp in w.dense_lamps:
   check(is_equal_approx(lamp.light_energy,float(lamp.get_meta("recovery_energy")) if phase else 0.0),"restored sconce phase")
  check(w.room.solid.size()==(116 if phase else 121),"same authoritative collision count")
 check(lights==14,"exact existing local light count")
 game.begin_campaign(GreyhavenSiege.STAGES.size())
 check(game.kills==72 and game.room.solid.size()==116,"retained campaign outcome")
 for resident in game.residents.values():
  check(is_equal_approx(float(resident.mesh.get_instance_shader_parameter("greyhaven_readability")),read_fill),"actual service resident instance fill")
 for actor in game.recovery_residents.values():
  check(is_equal_approx(float(actor.mesh.get_instance_shader_parameter("greyhaven_readability")),read_fill),"actual recovery resident instance fill")
 game.begin_crypt()
 check(game.greyhaven_r2_readability()==0.0,"crypt uses exact prior light")
 if game.player.mesh.material_override.shader.resource_path=="res://shaders/body.gdshader":
  check(float(game.player.mesh.get_instance_shader_parameter("greyhaven_readability"))==0.0,"actual player fill reset after returning to crypt")
 print("GREYHAVEN LIGHTING PASS ",n," assertions profile=",active," R2=",r2," R3=",r3," local unshadowed lights=",lights," actual placed surfaces with UV2=",uv2_surfaces,"/",total_surfaces," (not verified nonoverlapping charting)")
 game.mode="menu";game.combat_audio.sync_game();game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)

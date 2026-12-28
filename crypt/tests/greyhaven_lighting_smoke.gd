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
 check(w.lighting_review_active==active,"correct isolated profile")
 check(ProjectSettings.get_setting("rendering/renderer/rendering_method")=="mobile","project Mobile renderer")
 check(is_equal_approx(w.env.tonemap_exposure,1.12),"same exposure")
 check(w.env.tonemap_mode==(Environment.TONE_MAPPER_ACES if active else Environment.TONE_MAPPER_AGX),"verified actual enum")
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
 check(is_equal_approx(float(w.floor_material.get_shader_parameter("contact_darkness")),.27 if active else .18),"same context mask with reversible contact strength")
 check(w.floor_material.get_shader_parameter("ground_context")!=null and w.floor_material.get_shader_parameter("street_mask")!=null,"existing actual footprint and ground context")
 for phase in [false,true,false,true]:
  w.set_liberated(phase)
  check(is_equal_approx(w.env.tonemap_exposure,1.12),"phase unchanged exposure")
  check(is_equal_approx(w.env.ambient_light_energy,(.65 if phase else .62) if active else (.37 if phase else .40)),"phase ambient fill")
  check(is_equal_approx(w.sun.light_energy,(1.08 if phase else 1.19) if active else (1.25 if phase else 1.37)),"phase sky key")
  check(is_equal_approx(w.env.fog_density,(.0037 if phase else .0050) if active else (.0055 if phase else .0065)),"phase haze")
  for lamp in w.dense_lamps:
   check(is_equal_approx(lamp.light_energy,float(lamp.get_meta("recovery_energy")) if phase else 0.0),"restored sconce phase")
  check(w.room.solid.size()==(116 if phase else 121),"same authoritative collision count")
 print("GREYHAVEN LIGHTING PASS ",n," assertions profile=",active," local unshadowed lights=",lights," actual placed surfaces with UV2=",uv2_surfaces,"/",total_surfaces," (not verified nonoverlapping charting)")
 game.mode="menu";game.combat_audio.sync_game();game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)

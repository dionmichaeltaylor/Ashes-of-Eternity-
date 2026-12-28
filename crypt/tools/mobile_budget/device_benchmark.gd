extends Node
## Developer-only alternate main scene; never part of the normal game start.
## Export only in a separate test build. Does not write player saves/settings.
const Profile=preload("graphics_profile.gd")
const Chunk=preload("ground_chunk_experiment.gd")
const Probe=preload("render_probe.gd")
const Inventory=preload("world_inventory.gd")
@export var profile_tier: String = "" # empty = existing game quality
@export var samples_per_view := 180
@export var warmup_per_view := 60
@export var compare_ground_chunks := false # explicit opt-in; no normal-game change
@export var occupied_phase := false
@export var save_review_frames := true
@export var apply_startup_shadow_budget := false # one-time developer comparison only
func _ready()->void:
	call_deferred("run")
func run()->void:
	if DisplayServer.get_name()=="headless":
		print("Device benchmark requires real rendering; headless refused.");get_tree().quit(2);return
	var renderer:=RenderingServer.get_current_rendering_method()
	var plan:=Profile.settings(profile_tier,renderer)
	if apply_startup_shadow_budget and not plan.is_empty():
		# Only once, before spawning the review world; never adaptive. Keep
		# current 1024 positional atlas baseline until a separate test.
		RenderingServer.directional_shadow_atlas_set_size(int(plan.startup_shadow_atlas_plan),false)
		RenderingServer.viewport_set_positional_shadow_atlas_size(get_viewport().get_viewport_rid(),1024,false)
	seed(710271);RenderingServer.render_loop_enabled=false
	var game:Node3D=load("res://main.tscn").instantiate()
	game.save_write_enabled=false;game.pilot=true;add_child(game);await get_tree().process_frame
	game.menu.visible=false;game.menu.set_process(false);game.set_process(false)
	var stage_count:int=load("res://scripts/greyhaven_siege.gd").STAGES.size()
	game.begin_campaign(0 if occupied_phase else stage_count,true);game.player.god=true
	var world=game.greyhaven_world
	var ground:MeshInstance3D=world.get_node("Ground")
	var report={"schema":1,"phase":"occupied" if occupied_phase else "liberated","exact_game_colliders":game.room.solid.size(),"profile":profile_tier if not profile_tier.is_empty() else "existing game quality","compare_ground_chunks":compare_ground_chunks,"startup_shadow_plan_applied":apply_startup_shadow_budget and not plan.is_empty(),"samples":[],"note":"Developer fixed-camera static measurement. Not sustained real combat or thermal benchmark. GPU timing depends on device support."}
	var keys=["main_street","tavern","well"]
	var variants=[false,true]if compare_ground_chunks else [false]
	for chunks in variants:
		var group:Node3D=null
		if chunks:group=Chunk.attach(ground)
		for key in keys:
			var p:Vector3=game.hub_points[key] if game.hub_points.has(key) else world.review_points[key]
			assert(not game.blocked(p),"actual review point must stay walkable")
			await game.review_at(p)
			if plan.is_empty():game.apply_quality()
			else:Profile.apply(get_viewport(),world.env,profile_tier,renderer)
			RenderingServer.render_loop_enabled=true
			var name:String=("chunks"if chunks else "single")+"_"+String(key)
			var record:Dictionary=await Probe.sample(get_viewport(),get_tree(),samples_per_view,warmup_per_view,name)
			record["scene_resource_upper_bounds"]=Inventory.inspect(game)
			record["camera_point"]=[p.x,p.y,p.z];record["ground_chunk_count"]=group.get_child_count()if chunks else 1
			report.samples.append(record)
			if save_review_frames:
				var image:=get_viewport().get_texture().get_image();image.save_jpg("user://aoe_benchmark_"+name+".jpg",.92)
			print("DEVICE BENCHMARK ",name," ",record.get("metrics",{}))
		if chunks:Chunk.restore(ground,group);await get_tree().process_frame
	# Actual scene and audio cleanup; no original save/settings write.
	game.mode="menu";game.combat_audio.sync_game();await get_tree().create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await get_tree().process_frame
	var f:=FileAccess.open("user://aoe_render_budget_report.json",FileAccess.WRITE);f.store_string(JSON.stringify(report,"  "));f.close()
	var canvas:=CanvasLayer.new();add_child(canvas)
	var label:=Label.new();label.position=Vector2(40,40);label.text="Ashes of Eternity • Developer render benchmark complete\nReport: aoe_render_budget_report.json\nOptional same-camera review images saved beside report.\nThis test did not alter your gameplay save.";label.add_theme_font_size_override("font_size",22);canvas.add_child(label)

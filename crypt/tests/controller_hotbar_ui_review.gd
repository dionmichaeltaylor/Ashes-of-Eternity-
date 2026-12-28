extends SceneTree
# Native UI-only fixture: production renderer, production assets, no world.
# Stub state is intentionally synthetic. The gameplay smoke test separately
# drives actual Player, charge, damage and cooldown through Input events.
class ReviewPlayer extends RefCounted:
	var el := 2
	var mana := 100.0
	var dead := false
	var charging := false
	var charge := 0.0
	var meteor_cd := 0.0
	var dash_cd := 0.0
	func can_charge_school() -> bool:
		return true

class ReviewSurface extends Control:
	var font: Font = load("res://art/body.woff2")
	var title: Font = load("res://art/grenze_gotisch_semibold.ttf")
	var pics := {}
	var player := ReviewPlayer.new()
	var hotbar := ControllerHotbar.new()
	var gem_t := 0.0
	var family := "xbox"
	func _ready():
		for n in ["i_hit","i_fire","i_blood","i_earth","i_storm","i_stars","i_step"]:
			pics[n]=load("res://art/ui_%s.png"%n)
		player.el=2
	func controller_basic_held()->bool:
		return false
	func _draw():
		var v=get_viewport_rect().size
		draw_rect(Rect2(Vector2.ZERO,v),Color("333132"))
		draw_string(title,Vector2(25,43),"ASHES OF ETERNITY  ·  NATIVE HUD REVIEW",HORIZONTAL_ALIGNMENT_LEFT,-1,23,Color("c1ac8a"))
		draw_string(font,Vector2(25,65),"UI-only fixture • actual production draw code • synthetic "+family+" input identity",HORIZONTAL_ALIGNMENT_LEFT,-1,16,Color("b0a9a1"))
		hotbar.draw(self,Rect2(Vector2.ZERO,v),player,family,2)
var surface: ReviewSurface
var output := ""
func _initialize():
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			output=arg.trim_prefix("--out=")
	call_deferred("run")
func shot(name: String) -> void:
	surface.queue_redraw()
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	assert(not im.is_empty())
	assert(im.save_jpg(output.path_join(name+"_full.jpg"),0.95)==OK)
	var l := ControllerHotbar.layout(Rect2(Vector2.ZERO,Vector2(im.get_size())))
	var rect: Rect2 = l.rect
	var crop := Rect2i(Vector2i(rect.position-Vector2(18,10)),Vector2i(rect.size+Vector2(36,20)))
	assert(im.get_region(crop).save_png(output.path_join(name+"_crop.png"))==OK)
	print("NATIVE UI CAPTURE ",name," full ",im.get_size()," crop ",crop.size)
func run():
	if output.is_empty():
		push_error("Pass --out=ABSOLUTE_OUTPUT_DIRECTORY to save real native UI-only captures")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(output)
	surface=ReviewSurface.new()
	root.add_child(surface)
	await shot("hotbar_xbox_ui_only")
	surface.family="playstation"
	await shot("hotbar_ps5_ui_only")
	surface.player.charging=true
	surface.player.charge=0.64
	await shot("hotbar_ps5_charge_ui_only")
	surface.player.charging=false
	surface.player.meteor_cd=1.2
	surface.player.dash_cd=0.8
	await shot("hotbar_ps5_cooldown_ui_only")
	surface.queue_free()
	await process_frame
	quit(0)

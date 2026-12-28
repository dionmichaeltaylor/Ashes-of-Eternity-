extends SceneTree
## Actual real game native capture using identical normal camera/asset/phase.
## Baseline and candidate each use the same deterministic entrypoint & positions.
var game:Node3D
var out:=""
func _initialize()->void:
 for arg in OS.get_cmdline_user_args():
  if arg.begins_with("--out="):out=arg.trim_prefix("--out=")
 call_deferred("run")
func at(pt:Vector3,label:String="")->void:
 assert(not game.blocked(pt),"actual walkable point "+label)
 await game.review_at(pt)
 if not label.is_empty():await game.snap(out.path_join(label))
func run()->void:
 assert(not out.is_empty());seed(728917);RenderingServer.render_loop_enabled=false
 game=load("res://main.tscn").instantiate();game.save_write_enabled=false;game.pilot=true;root.add_child(game);await process_frame
 game.menu.visible=false;game.menu.set_process(false);game.set_process(false);DirAccess.make_dir_recursive_absolute(out)
 game.begin_campaign(0,true);game.player.god=true;assert(game.room.solid.size()==121)
 print("LIGHTING REAL SCENE READY review=",game.greyhaven_world.lighting_review_active)
 # Same sequence as exact cohesive native review (unselected views settle without saving).
 await at(Vector3(0,0,-1.5))
 await at(Vector3(22.1,0,-20.6))
 await at(Vector3(8.1,0,-28.2))
 await at(Vector3(0.,0,18.8),"light_03_occupied_gate")
 game.begin_campaign(GreyhavenSiege.STAGES.size());game.player.god=true
 assert(game.kills==72 and game.room.solid.size()==116)
 await at(Vector3(8.1,0,-28.2),"light_02_liberated_square")
 await at(Vector3(21.5,0,-27.7))
 await at(Vector3(0.,0,-13.2),"light_01_liberated_tavern")
 print("LIGHTING REAL REVIEW PASS ",game.greyhaven_world.lighting_review_active)
 game.mode="menu";game.combat_audio.sync_game();await create_timer(.25).timeout;game.combat_audio.shutdown();game.queue_free();await process_frame;quit(0)

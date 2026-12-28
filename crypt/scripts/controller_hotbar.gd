class_name ControllerHotbar extends RefCounted
## Presentation-only hotbar for the actions that actually exist. The HUD owns
## all gameplay input; this renderer never fires, rebinds or reserves actions.
const INK := Color(0.91, 0.84, 0.68)
const GOLD := Color(0.67, 0.50, 0.28)
const DARK := Color(0.028, 0.022, 0.025, 0.94)
const ICONS := ["i_fire", "i_blood", "i_earth", "i_storm", "i_stars"]
const ACTIONS := ["Basic attack", "Charged cast", "Evade", "Magic school"]

## Godot's standardized joy indices describe physical button positions.
## Unknown hardware uses positional symbols, never a guessed brand.
static func family_for(name: String) -> String:
	var low := name.to_lower()
	if "dualsense" in low or "dualshock" in low or "playstation" in low or "ps4 controller" in low or "ps5 controller" in low:
		return "playstation"
	if "xbox" in low or "xinput" in low or "x-box" in low:
		return "xbox"
	if "nintendo" in low or "joy-con" in low or "switch pro" in low:
		return "nintendo"
	return "standard"

static func face_labels(family: String) -> Dictionary:
	match family:
		"playstation": return {south = "cross", east = "circle", west = "square", north = "triangle", right_shoulder = "R1", right_trigger = "R2", left_shoulder = "L1", back = "Share"}
		"xbox": return {south = "A", east = "B", west = "X", north = "Y", right_shoulder = "RB", right_trigger = "RT", left_shoulder = "LB", back = "View"}
		"nintendo": return {south = "B", east = "A", west = "Y", north = "X", right_shoulder = "R", right_trigger = "ZR", left_shoulder = "L", back = "−"}
		_: return {south = "pos_s", east = "pos_e", west = "pos_w", north = "pos_n", right_shoulder = "R1", right_trigger = "R2", left_shoulder = "L1", back = "Back"}

static func layout(area: Rect2) -> Dictionary:
	var width := minf(688.0, maxf(1.0, area.size.x - 32.0))
	var scale := minf(1.0, width / 688.0)
	var h := 148.0 * scale
	var rect := Rect2(Vector2(area.get_center().x - width * 0.5, area.end.y - h - 12.0), Vector2(width, h))
	var slots: Array[Rect2] = []
	var slot_w := 157.0 * scale
	for i in 4:
		slots.append(Rect2(rect.position + Vector2((18.5 + 164.0 * i) * scale, 30.0 * scale), Vector2(slot_w, 109.0 * scale)))
	return {rect = rect, scale = scale, slots = slots}

static func _frame(hud: Control, r: Rect2, bevel: float, fill: Color, edge: Color) -> void:
	var a := r.position
	var b := r.end
	var q := PackedVector2Array([Vector2(a.x+bevel,a.y),Vector2(b.x-bevel,a.y),Vector2(b.x,a.y+bevel),Vector2(b.x,b.y-bevel),Vector2(b.x-bevel,b.y),Vector2(a.x+bevel,b.y),Vector2(a.x,b.y-bevel),Vector2(a.x,a.y+bevel)])
	hud.draw_colored_polygon(q, fill)
	q.append(q[0])
	hud.draw_polyline(q, edge, 1.5, true)

static func _text(hud, text: String, rect: Rect2, fs: int, col: Color, heading := false) -> void:
	var f: Font = hud.title if heading else hud.font
	var y := rect.position.y + (rect.size.y - f.get_height(fs)) * 0.5 + f.get_ascent(fs)
	hud.draw_string(f, Vector2(rect.position.x, y), text, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, fs, col)

static func _badge(hud, label: String, at: Vector2, scale: float, emphasis := false) -> void:
	var w := 33.0 * scale
	if label.length() > 2 and not label in ["cross","circle","square","triangle"] and not label.begins_with("pos_"):
		w = 51.0 * scale
	var r := Rect2(at - Vector2(w*0.5, 11.0*scale), Vector2(w,22.0*scale))
	_frame(hud, r, 4.0*scale, Color(0.12,0.105,0.105,0.96) if emphasis else DARK, GOLD.lightened(0.25) if emphasis else GOLD.darkened(0.30))
	var s := 5.6*scale
	var color := INK
	if label.begins_with("pos_"):
		for face in ["n","e","s","w"]:
			var direction: Vector2 = {"n":Vector2.UP,"e":Vector2.RIGHT,"s":Vector2.DOWN,"w":Vector2.LEFT}[face]
			var center := at+direction*6.0*scale
			hud.draw_circle(center,2.8*scale,color if label=="pos_"+face else GOLD.darkened(0.40),true,-1,true)
		return
	match label:
		"cross":
			hud.draw_line(at - Vector2(s,s), at + Vector2(s,s), color, 2.0*scale, true)
			hud.draw_line(at + Vector2(-s,s), at + Vector2(s,-s), color, 2.0*scale, true)
		"circle":
			hud.draw_arc(at,s+1.0*scale,0,TAU,24,color,2.0*scale,true)
		"square":
			hud.draw_rect(Rect2(at-Vector2(s,s),Vector2(s,s)*2.0),color,false,2.0*scale)
		"triangle":
			hud.draw_polyline(PackedVector2Array([at+Vector2(0,-s-1),at+Vector2(s+1,s),at+Vector2(-s-1,s),at+Vector2(0,-s-1)]),color,2.0*scale,true)
		_: _text(hud,label,r,maxi(9,roundi(14*scale)),color)

static func _school_hint(hud, r: Rect2, scale: float) -> void:
	# D-pad previous/next (the north face button is an alternative next).
	var cy := r.get_center().y
	var left := Vector2(r.position.x+8*scale,cy)
	var right := Vector2(r.end.x-8*scale,cy)
	var c := INK.darkened(0.15)
	hud.draw_colored_polygon(PackedVector2Array([left+Vector2(-4,0)*scale,left+Vector2(2,-4)*scale,left+Vector2(2,4)*scale]),c)
	hud.draw_colored_polygon(PackedVector2Array([right+Vector2(4,0)*scale,right+Vector2(-2,-4)*scale,right+Vector2(-2,4)*scale]),c)
	_text(hud,"D-pad  Prev / Next",r,maxi(9,roundi(12*scale)),c)

func draw(hud, area: Rect2, player, family: String, device: int) -> void:
	var l := layout(area)
	var r: Rect2 = l.rect
	var k: float = l.scale
	var slots: Array[Rect2] = l.slots
	var labels := face_labels(family)
	var tint: Color = Magic.TINT[player.el]
	hud.draw_rect(Rect2(r.position+Vector2(2,4)*k,r.size),Color(0,0,0,0.35))
	_frame(hud,r,13.0*k,DARK,GOLD)
	_frame(hud,r.grow(-4*k),9*k,Color(0.04,0.03,0.034,0.42),GOLD.darkened(0.48))
	var heading: String = Magic.NAMES[player.el].to_upper() + "  •  AETHER DISCIPLINE"
	_text(hud,heading,Rect2(r.position+Vector2(16,6)*k,Vector2(468,20)*k),maxi(10,roundi(15*k)),tint.lightened(0.45),true)
	var family_name := family.to_upper() if family != "standard" else "STANDARD PAD"
	_text(hud,family_name,Rect2(r.position+Vector2(491,6)*k,Vector2(178,20)*k),maxi(9,roundi(12*k)),INK.darkened(0.15))
	var on := [Input.is_joy_button_pressed(device,JOY_BUTTON_RIGHT_SHOULDER) or Input.get_joy_axis(device,JOY_AXIS_TRIGGER_RIGHT)>0.4,player.charging,Input.is_joy_button_pressed(device,JOY_BUTTON_A) or Input.is_joy_button_pressed(device,JOY_BUTTON_B),hud.gem_t>0.0]
	var icons := ["i_hit",ICONS[player.el],"i_step",ICONS[player.el]]
	var cds := [0.0,player.meteor_cd/1.6,player.dash_cd/1.6,0.0]
	var binds: Array = [[labels.right_shoulder,labels.right_trigger],[labels.west],[labels.south,labels.east],[labels.north]]
	for i in 4:
		var s: Rect2 = slots[i]
		var edge := GOLD.lightened(0.25) if on[i] else GOLD.darkened(0.25)
		_frame(hud,s,7.0*k,Color(0.10,0.068,0.04,0.92) if on[i] else Color(0.020,0.018,0.023,0.95),edge)
		var center := s.position+Vector2(s.size.x*0.5,44*k)
		var icon_rect := Rect2(center-Vector2(27,27)*k,Vector2(54,54)*k)
		var color := Color.WHITE
		if i==1 and player.mana<25: color=Color(0.50,0.50,0.50)
		if float(cds[i])>0.03: color=color.darkened(0.40)
		hud.draw_texture_rect(hud.pics[icons[i]],icon_rect,false,color)
		if float(cds[i])>0.03:
			hud.draw_rect(Rect2(icon_rect.position+Vector2(0,icon_rect.size.y*(1-clampf(cds[i],0,1))),Vector2(icon_rect.size.x,icon_rect.size.y*clampf(cds[i],0,1))),Color(0,0,0,0.65))
		if i==1 and player.charging:
			hud.draw_arc(center,31*k,-PI/2,-PI/2+TAU*player.charge,32,tint.lightened(0.5),2.8*k,true)
		for b in binds[i].size():
			var off := (float(b) - float(binds[i].size()-1)*0.5)*38*k
			_badge(hud,binds[i][b],s.position+Vector2(s.size.x*0.5+off,13*k),k,on[i])
		_text(hud,ACTIONS[i],Rect2(s.position+Vector2(2,76)*k,Vector2(s.size.x-4*k,18*k)),maxi(10,roundi(15*k)),INK)
		var detail := ["Hold", "Hold / release", "Either button", ""][i] as String
		if i == 3:
			_school_hint(hud,Rect2(s.position+Vector2(2,93)*k,Vector2(s.size.x-4*k,13*k)),k)
		else:
			_text(hud,detail,Rect2(s.position+Vector2(2,93)*k,Vector2(s.size.x-4*k,13*k)),maxi(9,roundi(12*k)),INK.darkened(0.20))

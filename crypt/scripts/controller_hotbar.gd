class_name ControllerHotbar extends RefCounted
## Presentation-only hotbar for the actions that actually exist. The HUD owns
## all gameplay input; this renderer never fires, rebinds or reserves actions.
const INK := Color(0.88, 0.85, 0.80)
const BRONZE := Color(0.43, 0.39, 0.37)
const IRON := Color(0.31, 0.30, 0.34)
const VIOLET_ETCH := Color(0.29, 0.21, 0.34)
const DARK := Color(0.023, 0.022, 0.029, 0.96)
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
		"playstation": return {south = "cross", east = "circle", west = "square", north = "triangle", right_shoulder = "R1", right_trigger = "R2", left_shoulder = "L1", back = "Create / Share"}
		"xbox": return {south = "A", east = "B", west = "X", north = "Y", right_shoulder = "RB", right_trigger = "RT", left_shoulder = "LB", back = "View"}
		"nintendo": return {south = "B", east = "A", west = "Y", north = "X", right_shoulder = "R", right_trigger = "ZR", left_shoulder = "L", back = "−"}
		_: return {south = "pos_s", east = "pos_e", west = "pos_w", north = "pos_n", right_shoulder = "R1", right_trigger = "R2", left_shoulder = "L1", back = "Back"}

# Keep the physical JOY_BUTTON_BACK binding; select accurate display text
# only when the standardized device name identifies the generation.
static func back_label_for(family: String, device_name: String) -> String:
	if family == "playstation":
		var low := device_name.to_lower()
		if "dualsense" in low or "ps5" in low:
			return "Create"
		if "dualshock" in low or "ps4" in low:
			return "Share"
	return str(face_labels(family).get("back", "Back"))

# The HUD has four actual action groups, not an unlocked-spell inventory.
# Keep the icon rail approximately 264x84 design pixels at 1180x820. It
# occupies <4% of the viewport; no tutorial heading, brand title or cards.
const BAR_WIDTH := 264.0
const BAR_HEIGHT := 84.0

static func layout(area: Rect2) -> Dictionary:
	var scale := minf(1.0, minf(maxf(1.0, area.size.x - 24.0) / BAR_WIDTH, maxf(1.0, area.size.y - 24.0) / BAR_HEIGHT))
	var width := BAR_WIDTH * scale
	var h := BAR_HEIGHT * scale
	var rect := Rect2(Vector2(area.get_center().x - width * 0.5, area.end.y - h - 12.0), Vector2(width, h))
	# Four nearly contiguous square icon slots; actual bindings sit below.
	var slots: Array[Rect2] = []
	for i in 4:
		slots.append(Rect2(rect.position+Vector2(6+64*i,5)*scale,Vector2(60,60)*scale))
	return {rect = rect, scale = scale, slots = slots}

static func _frame(hud: Control, r: Rect2, bevel: float, fill: Color, edge: Color, line_width := 1.0) -> void:
	var a := r.position
	var b := r.end
	var q := PackedVector2Array([Vector2(a.x+bevel,a.y),Vector2(b.x-bevel,a.y),Vector2(b.x,a.y+bevel),Vector2(b.x,b.y-bevel),Vector2(b.x-bevel,b.y),Vector2(a.x+bevel,b.y),Vector2(a.x,b.y-bevel),Vector2(a.x,a.y+bevel)])
	hud.draw_colored_polygon(q, fill)
	q.append(q[0])
	hud.draw_polyline(q, edge, line_width, true)

static func _text(hud, text: String, rect: Rect2, fs: int, col: Color, heading := false) -> void:
	var f: Font = hud.title if heading else hud.font
	var y := rect.position.y + (rect.size.y - f.get_height(fs)) * 0.5 + f.get_ascent(fs)
	hud.draw_string(f, Vector2(rect.position.x, y), text, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x, fs, col)

static func _badge(hud, label: String, at: Vector2, scale: float, emphasis := false) -> void:
	# Small, distinct enamel keycaps; alternate inputs remain individually
	# identified instead of replacing their physical position with a guess.
	var r := Rect2(at - Vector2(12.5, 8.5)*scale, Vector2(25,17)*scale)
	var w := maxf(0.8, 1.0*scale)
	_frame(hud, r, 3*scale, Color(0.105,0.078,0.122,0.98) if emphasis else DARK, INK.darkened(0.43) if emphasis else IRON.lightened(0.10), w)
	var s := 4.1*scale
	var color := INK
	if label.begins_with("pos_"):
		for face in ["n","e","s","w"]:
			var direction: Vector2 = {"n":Vector2.UP,"e":Vector2.RIGHT,"s":Vector2.DOWN,"w":Vector2.LEFT}[face]
			var center := at+direction*4.5*scale
			hud.draw_circle(center,1.8*scale,color if label=="pos_"+face else BRONZE.darkened(0.40),true,-1,true)
		return
	match label:
		"cross":
			hud.draw_line(at - Vector2(s,s), at + Vector2(s,s), color, maxf(1.0,1.7*scale), true)
			hud.draw_line(at + Vector2(-s,s), at + Vector2(s,-s), color, maxf(1.0,1.7*scale), true)
		"circle":
			hud.draw_arc(at,s+0.5*scale,0,TAU,20,color,maxf(1.0,1.5*scale),true)
		"square":
			hud.draw_rect(Rect2(at-Vector2(s,s),Vector2(s,s)*2.0),color,false,maxf(1.0,1.5*scale))
		"triangle":
			hud.draw_polyline(PackedVector2Array([at+Vector2(0,-s-0.6),at+Vector2(s+0.6,s),at+Vector2(-s-0.6,s),at+Vector2(0,-s-0.6)]),color,maxf(1.0,1.5*scale),true)
		_: _text(hud,label,r,maxi(9,roundi(12*scale)),color)

static func _diamond(hud, c: Vector2, radius: float, col: Color) -> void:
	hud.draw_colored_polygon(PackedVector2Array([c+Vector2(0,-radius),c+Vector2(radius,0),c+Vector2(0,radius),c+Vector2(-radius,0)]),col)

static func _discipline_gem(hud, center: Vector2, k: float, tint: Color) -> void:
	# An original faceted school jewel distinguishes switching schools from
	# the charged spell artwork. A discrete position indicator helps identify
	# the selected school without adding labels or relying only on colour.
	var a := center + Vector2(0,-13)*k
	var b := center + Vector2(13,0)*k
	var c := center + Vector2(0,13)*k
	var d := center + Vector2(-13,0)*k
	var m := center + Vector2(-3,-1)*k
	hud.draw_colored_polygon(PackedVector2Array([a,b,c,d]),tint.darkened(0.28))
	hud.draw_colored_polygon(PackedVector2Array([a,m,d]),tint.lightened(0.55))
	hud.draw_colored_polygon(PackedVector2Array([a,b,m]),tint.lightened(0.18))
	hud.draw_colored_polygon(PackedVector2Array([b,c,m]),tint.darkened(0.45))
	hud.draw_colored_polygon(PackedVector2Array([c,d,m]),tint.darkened(0.15))
	hud.draw_polyline(PackedVector2Array([a,b,c,d,a]),tint.lightened(0.35),maxf(1.0,k),true)
	_diamond(hud,a+Vector2(0,3)*k,2*k,INK)

static func _arrow(hud, at: Vector2, flip: float, k: float, color: Color) -> void:
	hud.draw_polyline(PackedVector2Array([at+Vector2(-3*flip,-3)*k,at+Vector2(1*flip,0)*k,at+Vector2(-3*flip,3)*k]),color,maxf(1.0,1.2*k),true)

static func _dpad_lr(hud, at: Vector2, k: float) -> void:
	# Positional D-pad with highlighted horizontal direction alternatives.
	# North face button remains a separate badge.
	var dark := Color(0.27,0.25,0.30,0.96)
	var bright := INK.darkened(0.12)
	hud.draw_rect(Rect2(at-Vector2(2,6)*k,Vector2(4,12)*k),dark)
	hud.draw_rect(Rect2(at-Vector2(7,2)*k,Vector2(14,4)*k),bright)
	_arrow(hud,at+Vector2(-9,0)*k,-1,k,bright)
	_arrow(hud,at+Vector2(9,0)*k,1,k,bright)

static func _slot(hud, s: Rect2, k: float, lit: bool, edge: Color) -> void:
	var w := maxf(0.8,1.2*k)
	_frame(hud,Rect2(s.position+Vector2(0,3)*k,s.size),6*k,Color(0.0,0.0,0.0,0.48),Color(0.0,0.0,0.0,0.5),w)
	_frame(hud,s,6*k,Color(0.055,0.041,0.064,0.98) if lit else DARK,edge,w)
	var inset := s.grow(-3*k)
	_frame(hud,inset,4*k,Color(0.023,0.021,0.029,0.70),VIOLET_ETCH.darkened(0.18),maxf(0.7,k))
	# Worn bone-metal glint only on the narrow top bevel; the spell art is
	# the brightest colour, never a polished gold outline.
	hud.draw_line(s.position+Vector2(8,1)*k,Vector2(s.end.x-8*k,s.position.y+k),edge.lerp(INK,0.16),maxf(0.75,k),true)
	for x in [s.position.x+4*k,s.end.x-4*k]:
		_diamond(hud,Vector2(x,s.get_center().y),1.25*k,edge)

static func presentation_state(player) -> Dictionary:
	# Read gameplay values without modifying them. The charge icon displays
	# the same eligibility/cooldown as Player.hold(), including Blood's guard.
	return {cast_ready = player.mana>=25.0 and not player.dead and player.can_charge_school(),
		cast_cooldown = clampf(player.meteor_cd/1.6,0.0,1.0),
		evade_cooldown = clampf(player.dash_cd/1.6,0.0,1.0),
		charge = clampf(player.charge,0.0,1.0) if player.charging else 0.0}

func draw(hud, area: Rect2, player, family: String, device: int) -> void:
	var l := layout(area)
	var r: Rect2 = l.rect
	var k: float = l.scale
	var slots: Array[Rect2] = l.slots
	var labels := face_labels(family)
	var tint: Color = Magic.TINT[player.el]
	var state := presentation_state(player)
	# One thin antique-metal rail, not a full-height tutorial box. The lower
	# glyphs sit against the world outside the icon frames.
	var rail := Rect2(r.position+Vector2(3,2)*k,Vector2(258,65)*k)
	_frame(hud,rail,5*k,Color(0.028,0.025,0.035,0.84),IRON.darkened(0.05),maxf(0.8,k))
	hud.draw_line(r.position+Vector2(11,2)*k,r.position+Vector2(253,2)*k,BRONZE.darkened(0.24),maxf(0.8,k),true)
	var on := [hud.controller_basic_held(),player.charging,Input.is_joy_button_pressed(device,JOY_BUTTON_B),hud.gem_t>0.0]
	var icons := ["i_hit",ICONS[player.el],"i_step"]
	var cds := [0.0,state.cast_cooldown,state.evade_cooldown]
	var remaining := [0.0,player.meteor_cd,player.dash_cd]
	var binds: Array = [[labels.south],[labels.west],[labels.east],[labels.north]]
	for i in 4:
		var s: Rect2 = slots[i]
		var edge := BRONZE.lerp(IRON,0.56)
		if i==1: edge=BRONZE.lerp(VIOLET_ETCH,0.37)
		if on[i]: edge=INK.darkened(0.35) if i!=1 else tint.lightened(0.38)
		_slot(hud,s,k,on[i],edge)
		var center := s.get_center()
		if i==3:
			_discipline_gem(hud,center+Vector2(0,-4)*k,k,tint)
			# Five fixed pips: active pip differs in size as well as colour.
			for school in 5:
				var at := center+Vector2(-16+school*8,19)*k
				_diamond(hud,at,(2.7 if school==player.el else 1.6)*k,INK if school==player.el else BRONZE.darkened(0.40))
		else:
			var size := 52.0*k
			var icon_rect := Rect2(center-Vector2(size,size)*0.5,Vector2(size,size))
			var color := Color.WHITE
			if i==1 and not state.cast_ready: color=Color(0.48,0.48,0.48)
			if float(cds[i])>0.03: color=color.darkened(0.30)
			hud.draw_texture_rect(hud.pics[icons[i]],icon_rect,false,color)
			if float(cds[i])>0.0:
				var wipe := Rect2(icon_rect.position+Vector2(0,icon_rect.size.y*(1.0-float(cds[i]))),Vector2(icon_rect.size.x,icon_rect.size.y*float(cds[i])))
				hud.draw_rect(wipe,Color(0.0,0.0,0.0,0.66))
				var seconds := "%.1f" % maxf(0.1,float(remaining[i]))
				var fs := maxi(10,roundi(14*k))
				var f: Font = hud.font
				var y := center.y+f.get_ascent(fs)-f.get_height(fs)*0.5
				hud.draw_string_outline(f,Vector2(icon_rect.position.x,y),seconds,HORIZONTAL_ALIGNMENT_CENTER,icon_rect.size.x,fs,3,Color(0.0,0.0,0.0,0.8))
				hud.draw_string(f,Vector2(icon_rect.position.x,y),seconds,HORIZONTAL_ALIGNMENT_CENTER,icon_rect.size.x,fs,INK)
			if i==1 and player.charging:
				var radius := 26.5*k
				hud.draw_arc(center,radius,-PI/2,-PI/2+TAU,36,tint.darkened(0.75),3*k,true)
				if state.charge>0.0:
					hud.draw_arc(center,radius,-PI/2,-PI/2+TAU*state.charge,36,tint.lightened(0.5),3*k,true)
		# Controller glyphs always align on the same lower baseline and
		# remain readable independently of icon cooldown/availability.
		var yy := r.position.y+75*k
		if i==3:
			_badge(hud,binds[i][0],Vector2(center.x-14*k,yy),k,on[i])
			_dpad_lr(hud,Vector2(center.x+17*k,yy),k)
		else:
			for b in binds[i].size():
				var off := (float(b)-float(binds[i].size()-1)*0.5)*27*k
				_badge(hud,binds[i][b],Vector2(center.x+off,yy),k,on[i])

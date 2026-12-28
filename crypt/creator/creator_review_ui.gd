class_name CreatorReviewUI extends Control
## Original native character creation. Only actual staff-casting beta is playable; other class choices remain explicitly unavailable.
signal class_reviewed(index: int)
signal appearance_requested(index: int)
signal exit_requested
signal begin_requested
const GOLD:=Color(0.70,0.55,0.37)
const INK:=Color(0.91,0.86,0.77)
const DIM:=Color(0.67,0.64,0.59)
const NAMES:=["Warrior (locked)","Archer / Rogue (locked)","Vessel · Arcane"]
const DESCRIPTIONS: Array[String]=[
	"Proposed melee path. Dedicated class combat is not implemented in this build.",
	"Proposed ranged and agile path. Class combat is not implemented in this build.",
	"Playable beta: staff combat and the five disciplines. Class-specific progression remains in development."
]
class Crest extends Control:
	var kind:=0
	func _draw() -> void:
		var c:=size*0.5;var k:=minf(size.x,size.y)/45.0
		var ink:=Color(0.82,0.70,0.52)
		var draw_path:=func(p:Array)->void:
			var v:=PackedVector2Array()
			for x in p:v.append(c+Vector2(x[0],x[1])*k)
			draw_polyline(v,ink,1.5*k,true)
		if kind==0:
			draw_path.call([[0,-20],[3,-14],[3,12],[0,17],[-3,12],[-3,-14],[0,-20]])
			draw_path.call([[-10,-6],[10,-6]]);draw_path.call([[0,17],[0,21]])
			for side in [-1,1]:
				draw_path.call([[side*9,15],[side*17,7],[side*19,-5]])
		elif kind==1:
			draw_path.call([[-17,17],[17,-17],[11,-16],[17,-17],[16,-11]])
			draw_path.call([[17,17],[-17,-17],[-11,-16],[-17,-17],[-16,-11]])
			draw_path.call([[-10,-11],[0,-20],[10,-11],[7,-5],[0,-12],[-7,-5],[-10,-11]])
		else:
			draw_path.call([[-19,12],[-19,-2],[-7,-5],[0,0],[7,-5],[19,-2],[19,12],[7,9],[0,15],[-7,9],[-19,12]])
			draw_path.call([[0,0],[0,15]]);draw_path.call([[0,-5],[-4,-10],[0,-16],[-1,-21],[6,-12],[2,-7]])
class Ornament extends Control:
	func _draw() -> void:
		var c:=Color(0.61,0.45,0.28)
		for side in [-1.0,1.0]:
			for vertical in [-1.0,1.0]:
				var origin:=Vector2(size.x if side<0 else 0.0,size.y if vertical<0 else 0.0)
				var pts:=PackedVector2Array()
				for p in [Vector2(32,0),Vector2(14,4),Vector2(4,14),Vector2(0,32)]:
					pts.append(origin+Vector2(side*p.x,vertical*p.y))
				draw_polyline(pts,c,1.6,true)
				draw_line(origin+Vector2(side*20,vertical*3),origin+Vector2(side*3,vertical*20),c.darkened(0.3),1.0,true)

var body:Font
var heading:Font
var title_label:=Label.new()
var subtitle:=Label.new()
var panel:=Panel.new()
var texture_panel:=TextureRect.new()
var panel_crest:=Ornament.new()
var panel_title:=Label.new()
var review_note:=Label.new()
var lore:=Label.new()
var class_buttons:Array[Button]=[]
var sigils:Array[Crest]=[]
var appearance_label:=Label.new()
var male:=Button.new()
var female:=Button.new()
var begin:=Button.new()
var back:=Button.new()
var inspect:=Label.new()
var status:=Label.new()
var selected_class:=2
var selected_appearance:=0
var female_ready:=false
var visible_button_rects:Array[Rect2]=[]
var interaction_count:=0
var controller_family := ""

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter=MOUSE_FILTER_IGNORE
	body=load("res://art/body.woff2")
	heading=load("res://art/title.woff2")
	for label in [title_label,subtitle,panel_title,review_note,lore,appearance_label,inspect,status]:
		label.mouse_filter=MOUSE_FILTER_IGNORE
		label.add_theme_font_override("font",body)
		label.add_theme_color_override("font_color",INK)
		label.add_theme_color_override("font_shadow_color",Color(0,0,0,0.90))
		label.add_theme_constant_override("shadow_offset_x",1)
		label.add_theme_constant_override("shadow_offset_y",2)
		label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	title_label.text="ASHES OF ETERNITY"
	subtitle.text="C R E A T E   Y O U R   V E S S E L"
	panel_title.text="CHOOSE YOUR CLASS"
	review_note.text="Select the available combat path"
	review_note.modulate=DIM
	lore.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	lore.horizontal_alignment=HORIZONTAL_ALIGNMENT_LEFT
	lore.text=DESCRIPTIONS[selected_class]
	panel.mouse_filter=MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel",frame(Color(0.022,0.019,0.018,0.93),GOLD.darkened(0.25),2))
	panel_crest.mouse_filter=MOUSE_FILTER_IGNORE
	add_child(title_label);add_child(subtitle);add_child(panel)
	texture_panel.texture=load("res://creator/materials/aged_stone_albedo.webp")
	texture_panel.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	texture_panel.stretch_mode=TextureRect.STRETCH_SCALE
	texture_panel.modulate=Color(0.27,0.22,0.18,0.55)
	texture_panel.mouse_filter=MOUSE_FILTER_IGNORE
	panel.add_child(texture_panel)
	panel.add_child(panel_title);panel.add_child(review_note)
	for i in 3:
		var b:=Button.new()
		b.text=NAMES[i].to_upper()
		b.alignment=HORIZONTAL_ALIGNMENT_CENTER
		b.toggle_mode=true
		b.pressed.connect(select_class.bind(i))
		panel.add_child(b);class_buttons.append(b)
		var crest:=Crest.new();crest.kind=i;crest.mouse_filter=MOUSE_FILTER_IGNORE
		b.add_child(crest);sigils.append(crest)
	panel.add_child(lore);panel.add_child(panel_crest)
	appearance_label.text="APPEARANCE"
	male.text="MALE";female.text="FEMALE"
	male.toggle_mode=true;female.toggle_mode=true
	male.pressed.connect(request_appearance.bind(0))
	female.pressed.connect(request_appearance.bind(1))
	begin.text="BEGIN JOURNEY"
	begin.disabled=false
	begin.pressed.connect(func(): begin_requested.emit())
	back.text="‹  BACK"
	back.pressed.connect(func():exit_requested.emit())
	inspect.text="Drag vessel to inspect  ·  Right stick"
	status.text="Starter rags  ·  Staff combat beta"
	status.modulate=DIM
	for child in [appearance_label,male,female,begin,back,inspect,status]:add_child(child)
	resized.connect(place)
	refresh()
	place()
	class_buttons[2].grab_focus()

static func frame(fill:Color,edge:Color,width:int=1)->StyleBoxFlat:
	var f:=StyleBoxFlat.new()
	f.bg_color=fill
	f.set_border_width_all(width);f.border_color=edge
	f.corner_radius_top_left=2;f.corner_radius_top_right=2;f.corner_radius_bottom_left=2;f.corner_radius_bottom_right=2
	f.shadow_color=Color(0,0,0,0.40);f.shadow_size=2
	f.content_margin_left=8;f.content_margin_right=8
	return f

func style(b:Button,active:bool)->void:
	b.add_theme_font_override("font",body)
	b.add_theme_color_override("font_color",INK if not active else Color(1.0,0.91,0.74))
	b.add_theme_color_override("font_pressed_color",Color(1.0,0.91,0.74))
	b.add_theme_color_override("font_hover_color",Color(1.0,0.91,0.74))
	b.add_theme_color_override("font_focus_color",INK)
	b.add_theme_color_override("font_disabled_color",Color(0.55,0.50,0.43))
	b.add_theme_stylebox_override("normal",frame(Color(0.039,0.036,0.032,0.94),GOLD.darkened(0.37),1))
	b.add_theme_stylebox_override("pressed",frame(Color(0.18,0.112,0.060,0.98),GOLD.lightened(0.26),2))
	b.add_theme_stylebox_override("hover",frame(Color(0.10,0.068,0.034,0.97),GOLD.lightened(0.14),2))
	b.add_theme_stylebox_override("focus",frame(Color(0,0,0,0),GOLD.lightened(0.28),2))
	b.add_theme_stylebox_override("disabled",frame(Color(0.032,0.026,0.022,0.9),GOLD.darkened(0.45),1))
	if active:
		b.add_theme_stylebox_override("normal",frame(Color(0.17,0.103,0.054,0.98),GOLD.lightened(0.26),2))

func plate_texture(active:bool,disabled_:=false)->StyleBoxTexture:
	var f:=StyleBoxTexture.new()
	f.texture=load("res://art/plate_hot.png" if active else "res://art/plate.png")
	f.modulate_color=Color(0.56,0.52,0.46,0.9) if disabled_ else Color(1.0,0.96,0.86)
	return f

func refresh()->void:
	for i in 3:
		class_buttons[i].set_pressed_no_signal(i==selected_class)
		style(class_buttons[i],i==selected_class)
		class_buttons[i].add_theme_stylebox_override("normal",plate_texture(i==selected_class))
		class_buttons[i].add_theme_stylebox_override("pressed",plate_texture(true))
		class_buttons[i].add_theme_stylebox_override("hover",plate_texture(i==selected_class))
	male.set_pressed_no_signal(selected_appearance==0);female.set_pressed_no_signal(selected_appearance==1)
	female.disabled=not female_ready
	female.tooltip_text="Real rigged female appearance not yet included in this art-review source." if not female_ready else "Preview female equipped rags."
	style(male,selected_appearance==0);style(female,selected_appearance==1)
	style(begin,selected_class==2);style(back,false)
	begin.disabled = selected_class != 2
	begin.tooltip_text = "This class is not implemented yet." if begin.disabled else "Begin the Greyhaven campaign with your chosen Vessel."
	begin.add_theme_stylebox_override("normal",plate_texture(true))
	begin.add_theme_stylebox_override("disabled",plate_texture(true,true))
	back.add_theme_stylebox_override("normal",plate_texture(false))
	lore.text=DESCRIPTIONS[selected_class]

func select_class(index:int)->void:
	if index<0 or index>=NAMES.size():return
	selected_class=index;interaction_count+=1
	refresh();place();class_buttons[index].grab_focus();class_reviewed.emit(index)

func set_controller_family(family: String) -> void:
	controller_family = family
	inspect.text = ControllerMenuNav.glyph_hint(family, "Right stick: rotate")

func request_appearance(index:int)->void:
	if index==1 and not female_ready:return
	appearance_requested.emit(index)

func set_appearance(index:int,has_female:bool)->void:
	selected_appearance=index;female_ready=has_female;refresh();place()

func panel_bounds()->Rect2:
	return panel.get_global_rect()

func preview_bounds()->Rect2:
	return Rect2(Vector2(size.x*0.39,size.y*0.15),Vector2(size.x*0.39,size.y*0.71))

func set_rect(c:Control,r:Rect2)->void:
	c.position=r.position;c.size=r.size

func place()->void:
	if size.x<20:return
	var w:=size.x;var h:=size.y
	var k:=minf(w/1180.0,h/820.0)
	var scale:=maxf(0.55,k)
	title_label.add_theme_font_size_override("font_size",roundi(44*scale))
	subtitle.add_theme_font_size_override("font_size",roundi(20*scale))
	set_rect(title_label,Rect2(0,6*scale,w,59*scale))
	set_rect(subtitle,Rect2(0,66*scale,w,30*scale))
	var psize:=Vector2(minf(w*0.356,420*scale),h*0.60)
	set_rect(panel,Rect2(Vector2(w*0.023,h*0.19),psize))
	set_rect(panel_crest,Rect2(Vector2.ZERO,psize))
	set_rect(texture_panel,Rect2(Vector2(2,2),psize-Vector2(4,4)))
	panel_title.add_theme_font_size_override("font_size",roundi(24*scale))
	review_note.add_theme_font_size_override("font_size",roundi(14*scale))
	set_rect(panel_title,Rect2(8*scale,12*scale,psize.x-16*scale,32*scale))
	set_rect(review_note,Rect2(8*scale,43*scale,psize.x-16*scale,21*scale))
	var bh:=psize.y*0.148
	for i in 3:
		var b:=class_buttons[i]
		set_rect(b,Rect2(18*scale,75*scale+i*(bh+9*scale),psize.x-36*scale,bh))
		b.add_theme_font_size_override("font_size",roundi(21*scale))
		b.add_theme_constant_override("outline_size",0)
		# Shift label away from the real drawn crest at left.
		b.add_theme_stylebox_override("normal",plate_texture(i==selected_class))
		for n in ["normal","pressed","hover","focus"]:
			var sb:StyleBox=b.get_theme_stylebox(n)
			sb.content_margin_left=52*scale
		set_rect(sigils[i],Rect2(13*scale,(bh-46*scale)*0.5,46*scale,46*scale))
		b.focus_neighbor_top=class_buttons[maxi(0,i-1)].get_path()
		b.focus_neighbor_bottom=class_buttons[mini(2,i+1)].get_path()
	var detail_y:=75*scale+3*(bh+9*scale)+8*scale
	lore.add_theme_font_size_override("font_size",roundi(19*scale))
	set_rect(lore,Rect2(24*scale,detail_y,psize.x-48*scale,maxf(10,psize.y-detail_y-12*scale)))
	var ax:=w*0.785;var aw:=w*0.19
	appearance_label.add_theme_font_size_override("font_size",roundi(14*scale))
	set_rect(appearance_label,Rect2(ax,h*0.46,aw,22*scale))
	for b in [male,female]:b.add_theme_font_size_override("font_size",roundi(17*scale))
	set_rect(male,Rect2(ax,h*0.50,aw*0.48,38*scale))
	set_rect(female,Rect2(ax+aw*0.52,h*0.50,aw*0.48,38*scale))
	begin.add_theme_font_size_override("font_size",roundi(28*scale))
	set_rect(begin,Rect2(w*0.334,h*0.891,w*0.332,52*scale))
	back.add_theme_font_size_override("font_size",roundi(19*scale))
	set_rect(back,Rect2(w*0.026,h*0.90,w*0.12,44*scale))
	inspect.add_theme_font_size_override("font_size",roundi(15*scale))
	set_rect(inspect,Rect2(w*0.39,h*0.849,w*0.39,23*scale))
	status.add_theme_font_size_override("font_size",roundi(13*scale))
	set_rect(status,Rect2(w*0.30,h*0.953,w*0.40,22*scale))
	queue_redraw()

func _draw()->void:
	var k:=minf(size.x/1180.0,size.y/820.0)
	var cx:=size.x*0.5
	var y:=64.0*k
	var col:=GOLD.darkened(0.18)
	draw_line(Vector2(cx-255*k,y),Vector2(cx-12*k,y),col,1.0,true)
	draw_line(Vector2(cx+12*k,y),Vector2(cx+255*k,y),col,1.0,true)
	draw_polyline(PackedVector2Array([Vector2(cx,y-7*k),Vector2(cx+7*k,y),Vector2(cx,y+7*k),Vector2(cx-7*k,y),Vector2(cx,y-7*k)]),col,1.3,true)

func touch_button(at:Vector2)->bool:
	for i in 3:
		if class_buttons[i].get_global_rect().has_point(at):
			select_class(i);class_buttons[i].grab_focus();return true
	for i in 2:
		var b:Button=male if i==0 else female
		if b.get_global_rect().has_point(at):
			if not b.disabled:request_appearance(i)
			return true
	if begin.get_global_rect().has_point(at):
		if not begin.disabled: begin_requested.emit()
		return true
	if back.get_global_rect().has_point(at):exit_requested.emit();return true
	return panel_bounds().has_point(at)

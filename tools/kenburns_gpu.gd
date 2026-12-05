extends Node2D

var img_path := ""
var out_dir := ""
var dur_sec := 2.0
var z0 := 1.0
var z1 := 1.08
var focus_x := 0.5
var focus_y := 0.5
var fade_in_black := 0.0
var fade_out_white := 0.0
var fade_out_black := 0.0
var add_vignette := false

var total_frames := 120
var sprite: Sprite2D = null
var fade_rect: ColorRect = null
var base_scale := 1.0
var img_size := Vector2(1920, 1080)
var sub_vp: SubViewport = null


func _enter_tree() -> void:
	if DisplayServer.get_name() != "headless":
		get_window().set_flag(Window.FLAG_NO_FOCUS, true)
		get_window().position = Vector2i(-32000, -32000)


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--img="):
			img_path = arg.substr(6)
		elif arg.begins_with("--out="):
			out_dir = arg.substr(6)
		elif arg.begins_with("--dur="):
			dur_sec = float(arg.substr(6))
		elif arg.begins_with("--z0="):
			z0 = float(arg.substr(5))
		elif arg.begins_with("--z1="):
			z1 = float(arg.substr(5))
		elif arg.begins_with("--fx="):
			focus_x = float(arg.substr(5))
		elif arg.begins_with("--fy="):
			focus_y = float(arg.substr(5))
		elif arg.begins_with("--fib="):
			fade_in_black = float(arg.substr(6))
		elif arg.begins_with("--fow="):
			fade_out_white = float(arg.substr(6))
		elif arg.begins_with("--fob="):
			fade_out_black = float(arg.substr(6))
		elif arg == "--vig":
			add_vignette = true

	var img := Image.load_from_file(img_path)
	if img == null or img.is_empty():
		push_error("Failed to load image: " + img_path)
		get_tree().quit(2)
		return
	img.generate_mipmaps()
	var tex := ImageTexture.create_from_image(img)
	img_size = Vector2(img.get_width(), img.get_height())

	# Dedicated offscreen 1920x1080 GPU SubViewport -> ALWAYS exact 1920x1080 regardless of OS/project window size!
	sub_vp = SubViewport.new()
	sub_vp.size = Vector2i(1920, 1080)
	sub_vp.disable_3d = true
	sub_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(sub_vp)

	var bg := ColorRect.new()
	bg.color = Color.BLACK
	bg.size = Vector2(1920, 1080)
	sub_vp.add_child(bg)

	sprite = Sprite2D.new()
	sprite.texture = tex
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	sprite.centered = true
	base_scale = maxf(1920.0 / img_size.x, 1080.0 / img_size.y)
	sub_vp.add_child(sprite)

	if add_vignette:
		var vig := ColorRect.new()
		vig.size = Vector2(1920, 1080)
		var sh := Shader.new()
		sh.code = """
shader_type canvas_item;
void fragment() {
	vec2 d = (UV - vec2(0.5)) * vec2(1.15, 1.0);
	float r = length(d);
	float a = smoothstep(0.38, 0.82, r) * 0.62;
	COLOR = vec4(0.02, 0.04, 0.03, a);
}
"""
		var mat := ShaderMaterial.new()
		mat.shader = sh
		vig.material = mat
		sub_vp.add_child(vig)

	fade_rect = ColorRect.new()
	fade_rect.size = Vector2(1920, 1080)
	fade_rect.color = Color(0, 0, 0, 0)
	sub_vp.add_child(fade_rect)

	total_frames = int(round(dur_sec * 60.0))
	DirAccess.make_dir_recursive_absolute(out_dir)
	call_deferred("_render_all")


func _apply_frame(i: int) -> void:
	var t := float(i) / 60.0
	var p := float(i) / maxf(1.0, float(total_frames - 1))
	var ease_val := 2.0 * p * p if p < 0.5 else 1.0 - pow(-2.0 * p + 2.0, 2.0) * 0.5
	var zoom := lerpf(z0, z1, ease_val)
	var sc := base_scale * zoom
	sprite.scale = Vector2(sc, sc)

	var vp := Vector2(1920.0, 1080.0)
	var focal_offset := Vector2(focus_x - 0.5, focus_y - 0.5) * img_size
	var pan_shift := -focal_offset * (sc - base_scale)
	sprite.position = vp * 0.5 + pan_shift

	var col := Color(0, 0, 0, 0)
	if fade_in_black > 0.0 and t < fade_in_black:
		col = Color(0, 0, 0, clampf(1.0 - t / fade_in_black, 0.0, 1.0))
	var rem := dur_sec - t
	if fade_out_white > 0.0 and rem < fade_out_white:
		var frac := clampf(1.0 - maxf(0.0, rem) / fade_out_white, 0.0, 1.0)
		col = Color(1, 1, 1, frac * frac)
	elif fade_out_black > 0.0 and rem < fade_out_black:
		var frac := clampf(1.0 - maxf(0.0, rem) / fade_out_black, 0.0, 1.0)
		col = Color(0, 0, 0, frac)
	fade_rect.color = col


func _render_all() -> void:
	for i in range(total_frames):
		_apply_frame(i)
		await RenderingServer.frame_post_draw
		var out_img := sub_vp.get_texture().get_image()
		if out_img.get_format() != Image.FORMAT_RGB8:
			out_img.convert(Image.FORMAT_RGB8)
		var hdr := ("P6\n%d %d\n255\n" % [out_img.get_width(), out_img.get_height()]).to_ascii_buffer()
		var f := FileAccess.open(out_dir.path_join("f_%04d.ppm" % i), FileAccess.WRITE)
		f.store_buffer(hdr)
		f.store_buffer(out_img.get_data())
		f.close()
	print("KENBURNS_DONE frames=%d size=%dx%d" % [total_frames, sub_vp.size.x, sub_vp.size.y])
	get_tree().quit(0)

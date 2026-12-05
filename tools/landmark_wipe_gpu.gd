extends Node2D

var real_path := ""
var game_path := ""
var label_real_path := ""
var label_game_path := ""
var out_dir := ""
var dur_sec := 2.20
var wipe_start := 0.48
var wipe_end := 1.32
var dark_sand := false
var sub_vp: SubViewport = null
var mat: ShaderMaterial = null
var total_frames := 132


func _enter_tree() -> void:
	if DisplayServer.get_name() != "headless":
		get_window().set_flag(Window.FLAG_NO_FOCUS, true)
		get_window().position = Vector2i(-32000, -32000)


func _load_tex(path: String, mipmaps := true) -> ImageTexture:
	var img := Image.load_from_file(path)
	if img == null or img.is_empty():
		push_error("Failed to load texture: " + path)
		return null
	if mipmaps:
		img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--real="):
			real_path = arg.substr(7)
		elif arg.begins_with("--game="):
			game_path = arg.substr(7)
		elif arg.begins_with("--lreal="):
			label_real_path = arg.substr(8)
		elif arg.begins_with("--lgame="):
			label_game_path = arg.substr(8)
		elif arg.begins_with("--out="):
			out_dir = arg.substr(6)
		elif arg.begins_with("--dur="):
			dur_sec = float(arg.substr(6))
		elif arg.begins_with("--wstart="):
			wipe_start = float(arg.substr(9))
		elif arg.begins_with("--wend="):
			wipe_end = float(arg.substr(7))
		elif arg == "--darksand":
			dark_sand = true

	var tex_real := _load_tex(real_path, true)
	var tex_game := _load_tex(game_path, true)
	var tex_lreal := _load_tex(label_real_path, false)
	var tex_lgame := _load_tex(label_game_path, false)
	if tex_real == null or tex_game == null or tex_lreal == null or tex_lgame == null:
		get_tree().quit(2)
		return

	sub_vp = SubViewport.new()
	sub_vp.size = Vector2i(1920, 1080)
	sub_vp.disable_3d = true
	sub_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(sub_vp)

	var rect := ColorRect.new()
	rect.size = Vector2(1920, 1080)
	var sh := Shader.new()
	sh.code = """
shader_type canvas_item;

uniform sampler2D tex_real : filter_linear_mipmap;
uniform sampler2D tex_game : filter_linear_mipmap;
uniform sampler2D tex_lreal : filter_linear;
uniform sampler2D tex_lgame : filter_linear;
uniform vec2 real_size;
uniform vec2 game_size;
uniform float split_x = 1.1;
uniform float zoom = 1.0;
uniform float fade_black = 0.0;
uniform float flash_white = 0.0;
uniform float dark_sand = 0.0;

vec2 cover_uv(vec2 uv, vec2 tex_sz, float z) {
	float vp_aspect = 1920.0 / 1080.0;
	float src_aspect = tex_sz.x / max(1.0, tex_sz.y);
	vec2 centered = (uv - vec2(0.5)) / z;
	if (src_aspect > vp_aspect) {
		centered.x *= vp_aspect / src_aspect;
	} else {
		centered.y *= src_aspect / vp_aspect;
	}
	return clamp(centered + vec2(0.5), vec2(0.001), vec2(0.999));
}

void fragment() {
	vec2 uv = UV;
	vec3 col_real = texture(tex_real, cover_uv(uv, real_size, zoom)).rgb;
	vec3 col_game = texture(tex_game, cover_uv(uv, game_size, zoom)).rgb;

	// Subtle cinematic contrast grade on real photo; when dark_sand > 0.5, suppress warm yellow streetlight spill on lower sand so Hac Sa matches dark mineral sand while keeping sky & coastal lights crisp!
	if (dark_sand > 0.5) {
		float sand_mask = smoothstep(0.50, 0.72, uv.y);
		float luma = dot(col_real, vec3(0.299, 0.587, 0.114));
		float warmth = clamp((col_real.r - col_real.b) * 2.2, 0.0, 1.0);
		vec3 cool_dark = vec3(luma) * vec3(0.74, 0.80, 0.88);
		vec3 sand_graded = mix(col_real, cool_dark, 0.78 * sand_mask + 0.14);
		float gamma_pow = mix(1.10, 1.95, sand_mask * (0.65 + 0.35 * warmth));
		col_real = pow(max(sand_graded, vec3(0.001)), vec3(gamma_pow)) * mix(vec3(0.95, 0.98, 1.03), vec3(0.60, 0.66, 0.74), sand_mask);
	} else {
		col_real = mix(col_real, col_real * vec3(0.97, 0.99, 1.03), 0.25);
	}

	// Smooth 3px anti-aliased transition across the moving gold split line
	float mask_game = smoothstep(split_x - 0.0018, split_x + 0.0018, uv.x);
	vec3 col = mix(col_real, col_game, mask_game);

	// Soft cinema edge vignette
	vec2 vd = (uv - vec2(0.5)) * vec2(1.12, 1.0);
	float vig = smoothstep(0.42, 0.86, length(vd)) * 0.44;
	col *= (1.0 - vig);

	// Glowing vertical brass-gold scanline beam when split_x is on screen
	float dist = abs(uv.x - split_x);
	float active = smoothstep(-0.04, 0.01, split_x) * (1.0 - smoothstep(0.99, 1.04, split_x));
	float core = exp(-dist * dist / (0.0013 * 0.0013)) * 1.15;
	float aura = exp(-dist / 0.018) * 0.55;
	vec3 gold = vec3(1.0, 0.89, 0.56);
	col += gold * (core + aura) * active;

	// Crisp corner labels (real label on left of split line, game label on right of split line!)
	vec4 lr = texture(tex_lreal, uv);
	vec4 lg = texture(tex_lgame, uv);
	float show_r = 1.0 - smoothstep(0.05, 0.16, 1.0 - split_x);
	float show_g = smoothstep(0.18, 0.34, 1.0 - split_x);
	// Actually keep real badge visible on the real side and game badge visible on the game side cleanly!
	float a_r = lr.a * (1.0 - mask_game);
	float a_g = lg.a * mask_game;
	col = mix(col, lr.rgb, a_r);
	col = mix(col, lg.rgb, a_g);

	col = mix(col, vec3(1.0), flash_white);
	col = mix(col, vec3(0.0), fade_black);
	COLOR = vec4(col, 1.0);
}
"""
	mat = ShaderMaterial.new()
	mat.shader = sh
	mat.set_shader_parameter("tex_real", tex_real)
	mat.set_shader_parameter("tex_game", tex_game)
	mat.set_shader_parameter("tex_lreal", tex_lreal)
	mat.set_shader_parameter("tex_lgame", tex_lgame)
	mat.set_shader_parameter("real_size", Vector2(tex_real.get_width(), tex_real.get_height()))
	mat.set_shader_parameter("game_size", Vector2(tex_game.get_width(), tex_game.get_height()))
	mat.set_shader_parameter("dark_sand", 1.0 if dark_sand else 0.0)
	rect.material = mat
	sub_vp.add_child(rect)

	total_frames = int(round(dur_sec * 60.0))
	DirAccess.make_dir_recursive_absolute(out_dir)
	call_deferred("_render_all")


func _render_all() -> void:
	for i in range(total_frames):
		var t := float(i) / 60.0
		var p := float(i) / maxf(1.0, float(total_frames - 1))
		var zoom := lerpf(1.00, 1.075, p)

		var split_x := 1.06
		if t >= wipe_start:
			var wp := clampf((t - wipe_start) / maxf(0.01, wipe_end - wipe_start), 0.0, 1.0)
			# Smooth quintic ease-in-out for cinema glide!
			var ease_w := wp * wp * wp * (wp * (wp * 6.0 - 15.0) + 10.0)
			split_x = lerpf(1.05, -0.05, ease_w)

		var fade_b := 0.0
		if t < 0.12:
			fade_b = clampf(1.0 - t / 0.12, 0.0, 1.0)
		elif dur_sec - t < 0.12:
			fade_b = clampf(1.0 - (dur_sec - t) / 0.12, 0.0, 1.0)

		mat.set_shader_parameter("split_x", split_x)
		mat.set_shader_parameter("zoom", zoom)
		mat.set_shader_parameter("fade_black", fade_b)
		mat.set_shader_parameter("flash_white", 0.0)

		await RenderingServer.frame_post_draw
		var out_img := sub_vp.get_texture().get_image()
		if out_img.get_format() != Image.FORMAT_RGB8:
			out_img.convert(Image.FORMAT_RGB8)
		var hdr := ("P6\n%d %d\n255\n" % [out_img.get_width(), out_img.get_height()]).to_ascii_buffer()
		var f := FileAccess.open(out_dir.path_join("f_%04d.ppm" % i), FileAccess.WRITE)
		f.store_buffer(hdr)
		f.store_buffer(out_img.get_data())
		f.close()
	print("WIPE_DONE frames=%d size=%dx%d" % [total_frames, sub_vp.size.x, sub_vp.size.y])
	get_tree().quit(0)

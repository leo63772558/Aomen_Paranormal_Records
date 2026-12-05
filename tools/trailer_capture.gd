extends Node

var shot_id := ""
var start_frame := -1
var active_scene: Node = null


func _enter_tree() -> void:
	if DisplayServer.get_name() != "headless":
		get_window().set_flag(Window.FLAG_NO_FOCUS, true)
		get_window().position = Vector2i(-32000, -32000)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			shot_id = arg.substr(7)
	get_tree().create_timer(45.0, true).timeout.connect(func():
		push_error("TRAILER_TIMEOUT shot=" + shot_id)
		get_tree().quit(2)
	)
	call_deferred("_run")


func _frames(count: int) -> void:
	for _i in range(count):
		await get_tree().process_frame


func _phys(count: int) -> void:
	for _i in range(count):
		await get_tree().physics_frame


func _mark_start() -> void:
	await _frames(2)
	start_frame = Engine.get_process_frames()
	print("TRAILER_START shot=%s frame=%d" % [shot_id, start_frame])


func _mark_end() -> void:
	await _frames(2)
	var end_frame := Engine.get_process_frames()
	print("TRAILER_MARK shot=%s start=%d end=%d" % [shot_id, start_frame, end_frame])
	get_tree().paused = false
	get_tree().quit(0)


func _hide_all_dialogs(scene: Node) -> void:
	if not is_instance_valid(scene):
		return
	var hud = scene.get("hud")
	if is_instance_valid(hud):
		if hud.get("panel_open"):
			if scene.has_method("close_dialog"):
				scene.close_dialog(false)
			elif scene.has_method("_close_panel"):
				scene._close_panel()
			elif scene.has_method("close_panel"):
				scene.close_panel()
			elif scene.has_method("_on_hud_close"):
				scene._on_hud_close()
			else:
				hud.close_panel()
		if is_instance_valid(hud.get("prompt")):
			hud.prompt.text = ""
			hud.prompt.visible = false
		if is_instance_valid(hud.get("objective")):
			hud.objective.visible = false
		if is_instance_valid(hud.get("state_text")):
			hud.state_text.visible = false
		for n in ["toast_panel", "toast", "defense_notice", "bag_toast_panel"]:
			var node = hud.get(n)
			if is_instance_valid(node):
				node.position = Vector2(-9999, -9999)
				node.scale = Vector2.ZERO
	get_tree().paused = false


func _smooth_aim(player: Node, from_angle: float, to_angle: float, num_frames: int) -> void:
	if not is_instance_valid(player):
		return
	player.aim_override = true
	for i in range(num_frames):
		var t := float(i) / maxf(1.0, float(num_frames - 1))
		var ang := lerp_angle(from_angle, to_angle, t)
		player.look_dir = Vector2.from_angle(ang)
		await get_tree().physics_frame


func _walk_dir(player: Node, actions: Array[String], look: Vector2, num_frames: int, sprint := false) -> void:
	if not is_instance_valid(player):
		return
	player.aim_override = true
	player.look_dir = look.normalized()
	for a in actions:
		Input.action_press(a, 1.0)
	if sprint:
		Input.action_press("sprint", 1.0)
	for _i in range(num_frames):
		if is_instance_valid(player):
			player.look_dir = look.normalized()
		await get_tree().physics_frame
	for a in actions:
		Input.action_release(a)
	if sprint:
		Input.action_release("sprint")


func _mount_scene(path: String) -> Node:
	var inst := (load(path) as PackedScene).instantiate()
	get_tree().root.add_child(inst)
	get_tree().current_scene = inst
	active_scene = inst
	return inst


func _run() -> void:
	GameState.reset_opening()
	GameState.opening_resume_checked = true
	GameState.reduced_flash = false
	match shot_id:
		"s01_bus_coin":
			await _shot_s01_bus_coin()
		"s02_s03_street":
			await _shot_s02_s03_street()
		"s04_ahhao":
			await _shot_s04_ahhao()
		"s05a_peephole":
			await _shot_s05a_peephole()
		"s05b_payphone":
			await _shot_s05b_payphone()
		"s06b1_bunker_gate":
			await _shot_s06b1_bunker_gate()
		"s06b2_99steps":
			await _shot_s06b2_99steps()
		"s07_crypt_priest":
			await _shot_s07_crypt_priest()
		"s08_balance_butcher":
			await _shot_s08_balance_butcher()
		"s09_beach_chase":
			await _shot_s09_beach_chase()
		"s10_pressure_valve":
			await _shot_s10_pressure_valve()
		"s11_bus33_anomaly":
			await _shot_s11_bus33_anomaly()
		"s11_handprint_hd":
			await _shot_s11_handprint_hd()
		"s12a_pipe_knock":
			await _shot_s12a_pipe_knock()
		"s12b_electric_arc":
			await _shot_s12b_electric_arc()
		"s13_sunrise_walk":
			await _shot_s13_sunrise_walk()
		_:
			push_error("Unknown shot_id: " + shot_id)
			get_tree().quit(3)
			return
	await _mark_end()


func _shot_s01_bus_coin() -> void:
	GameState.current_room_id = "ch0_bridge_bus"
	var scene := _mount_scene("res://levels/ch0_tanglau/bridge_bus_026.tscn")
	await _frames(8)
	if scene.has_method("_board_transmac_bus"):
		scene._board_transmac_bus()
	await _frames(8)
	var dlg = scene.get("bus_dialogue")
	if is_instance_valid(dlg):
		dlg.visible = false
	await _mark_start()
	await _frames(28)
	if scene.has_method("_pay_bus_fare"):
		scene._pay_bus_fare()
	if is_instance_valid(dlg):
		dlg.visible = false
	await _frames(170)


func _shot_s02_s03_street() -> void:
	GameState.current_room_id = "ch0_street"
	GameState.pending_entry_id = "arrival"
	var scene := _mount_scene("res://levels/ch0_tanglau/opening_street.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	var player: Node = scene.player
	player.position = Vector2(120, 268)
	player.reset_physics_interpolation()
	await _frames(4)
	await _mark_start()
	# S02 (3.0s): smooth stroll right past blue-white street sign & egg tart stall
	await _walk_dir(player, ["move_right"], Vector2(1.0, -0.15), 140, false)
	# S03 part 1 (2.0s): reach the golden photo spot LEFT of Jiamin (x ~ 295..310) facing Jiamin, Ah Hao & St. Paul's
	await _walk_dir(player, ["move_right", "move_up"], Vector2(0.85, -0.45), 70, false)
	player.position = Vector2(300, 250)
	player.reset_physics_interpolation()
	await _frames(55)
	# S03 part 2 (3.5s): open camera viewfinder (GREEN valid lock!) & frame all 3 + St. Paul's, then real shutter flash!
	scene.start_camera()
	var cv = scene.camera_view
	if is_instance_valid(cv):
		cv.center = Vector2(345, 224)
		for i in range(160):
			var t := float(i) / 159.0
			var ease_t := t * t * (3.0 - 2.0 * t)
			cv.center = Vector2(lerpf(345.0, 405.0, ease_t), lerpf(224.0, 201.0, ease_t))
			await get_tree().process_frame
	await _frames(32)
	scene.take_photo()
	await _frames(36)


func _shot_s04_ahhao() -> void:
	GameState.current_room_id = "ch0_ah_kin"
	GameState.pending_entry_id = "from_foyer"
	GameState.opening_flags.entered_foyer = true
	GameState.opening_flags.floor3_power = true
	var scene := _mount_scene("res://levels/ch0_tanglau/ahhao_sequence_v5.tscn")
	for _i in range(200):
		if is_instance_valid(scene.hud) and scene.hud.panel_open:
			break
		await get_tree().process_frame
	_hide_all_dialogs(scene)
	scene.player.position = Vector2(495, 260)
	scene.player.reset_physics_interpolation()
	await _frames(4)
	await _mark_start()
	# Part 1: flip breaker -> darkness + monster surge + frantic sprint left (~1.5s)
	scene._throw_breaker()
	for _i in range(34):
		if is_instance_valid(scene.hud) and scene.hud.panel_open:
			_hide_all_dialogs(scene)
		await get_tree().process_frame
	await _walk_dir(scene.player, ["move_left"], Vector2.LEFT, 48, true)
	# Part 2: jump into stairwell iron gate ambush -> bulbs burst, shadow pounces, Ah Hao collapses (~3.2s, blood pose <= 1.5s)
	scene.player.position = Vector2(98, 260)
	scene.player.reset_physics_interpolation()
	scene._escape_ah()
	for _i in range(280):
		if is_instance_valid(scene.hud) and scene.hud.panel_open:
			if GameState.opening_flags.ah_hao_dead:
				scene.hud.close_panel()
				get_tree().paused = false
				await _frames(50)
				return
			else:
				scene._close_panel()
		await get_tree().process_frame


func _shot_s05a_peephole() -> void:
	GameState.current_room_id = "ch0_room304"
	GameState.pending_entry_id = "from_corridor"
	GameState.opening_flags.entered_foyer = true
	GameState.opening_flags.ah_hao_dead = true
	GameState.opening_flags.dawen_304_escape_done = true
	var scene := _mount_scene("res://levels/ch0_tanglau/room304.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	await _mark_start()
	scene._show_room304_peephole_scare()
	await _frames(108)


func _shot_s05b_payphone() -> void:
	GameState.current_room_id = "ch0_exit_lane"
	GameState.pending_entry_id = "from_yard"
	var scene := _mount_scene("res://levels/ch0_tanglau/exit_laneway_012.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	var keypad := preload("res://ui/payphone_keypad.gd").new()
	scene.open_demo_widget(keypad)
	await _frames(6)
	await _mark_start()
	await _frames(14)
	keypad._press_key("9")
	await _frames(14)
	keypad._press_key("9")
	await _frames(14)
	keypad._press_key("9")
	await _frames(66)


func _shot_s06b1_bunker_gate() -> void:
	GameState.current_room_id = "ch2_shelter"
	GameState.pending_entry_id = "from_base"
	var scene := _mount_scene("res://levels/ch2_guia/hill_shelter_014.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	scene.player.position = Vector2(315, 275)
	scene.player.reset_physics_interpolation()
	await _frames(4)
	await _mark_start()
	await _smooth_aim(scene.player, -2.35, -0.80, 48)
	await _smooth_aim(scene.player, -0.80, -1.65, 36)


func _shot_s06b2_99steps() -> void:
	GameState.current_room_id = "ch2_hill_steps"
	GameState.pending_entry_id = "from_hall"
	var scene := _mount_scene("res://levels/ch2_guia/hill_steps_014.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	var stairs = preload("res://levels/ch2_guia/bunker_stair_art.gd")
	scene.player.position = Vector2(320, stairs.y_at(74))
	scene.player.aim_override = true
	scene.player.look_dir = Vector2.UP
	scene.player.reset_physics_interpolation()
	scene.landing_light.position = Vector2(320, scene.player.position.y - 60)
	scene.landing_light.energy = 0.95
	scene.ambient_node.color = Color("8c5d58")
	scene._spawn_stair_phantom(2)
	if is_instance_valid(scene.phantom_sprite):
		scene.phantom_sprite.position = Vector2(320, scene.player.position.y - 72)
		scene.phantom_sprite.play("wraith_full")
	await _frames(4)
	await _mark_start()
	# Keep look_dir UP (no instant look-back jumpscare!) so the real 99 stone steps + glowing stair wraith fill the frame!
	for i in range(110):
		if is_instance_valid(scene.phantom_sprite):
			scene.phantom_sprite.position.y += 0.35
			scene.phantom_light.position = scene.phantom_sprite.position
		scene.player.position.y += 0.32
		scene.player.look_dir = Vector2(sin(float(i) * 0.14) * 0.15, -1.0).normalized()
		await get_tree().physics_frame


func _shot_s07_crypt_priest() -> void:
	GameState.current_room_id = "ch1_crypt_hall"
	GameState.pending_entry_id = "from_entry"
	var scene := _mount_scene("res://levels/ch1_stpaul/crypt_hall_013.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	scene.start_priest_encounter()
	await _frames(6)
	scene.player.position = Vector2(215, 255)
	scene.player.reset_physics_interpolation()
	if is_instance_valid(scene.priest):
		scene.priest.position = Vector2(465, 248)
		scene.priest.reset_physics_interpolation()
	await _frames(4)
	await _mark_start()
	# 0.0-0.9s: sweep light across dark pillars, showing sharp real-time shadows & priest moving in the dark
	await _smooth_aim(scene.player, -2.5, -0.05, 52)
	# 0.9-1.7s: hold flashlight straight on the black-robed priest -> FREEZES dead in his tracks!
	await _smooth_aim(scene.player, -0.05, 0.02, 48)
	# 1.7-2.4s: tilt beam away -> priest surges closer!
	await _smooth_aim(scene.player, 0.02, -1.35, 42)
	# 2.4-3.2s: snap beam right back -> priest freezes close up!
	await _smooth_aim(scene.player, -1.35, 0.0, 48)


func _shot_s08_balance_butcher() -> void:
	GameState.current_room_id = "ch3_amparo_archive"
	GameState.pending_entry_id = "from_bunker"
	GameState.opening_flags.ch3_cold_door_seen = true
	GameState.opening_flags.ch3_balance_rule_seen = true
	var scene := _mount_scene("res://levels/ch3_amparo_alley/archive_room.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	scene.player.position = Vector2(360, 225)
	scene.player.reset_physics_interpolation()
	scene._open_balance_board()
	await _frames(6)
	var board = scene.balance_board
	if is_instance_valid(board):
		board._toggle_weight(0)
		board._toggle_weight(1)
	await _frames(12)
	await _mark_start()
	# 0.0-0.4s: show tilted brass scale with 2 weights
	await _frames(24)
	# 0.4s: drop 3rd weight ('贪') -> scale shifts
	if is_instance_valid(board):
		board._toggle_weight(2)
	await _frames(26)
	# 0.83s: submit -> beam swings level & unlocks, closing board and spawning Butcher!
	if is_instance_valid(board):
		board.submit_weight()
	for _i in range(95):
		if not is_instance_valid(scene.balance_board):
			break
		await get_tree().process_frame
	# Immediately hide any feedback toast if it obscures too much, and sprint right while cleaver Butcher charges!
	await _walk_dir(scene.player, ["move_right", "move_down"], Vector2(1.0, 0.1), 65, true)
	await _walk_dir(scene.player, ["move_right", "move_up"], Vector2(-0.8, 0.2), 95, true)


func _shot_s09_beach_chase() -> void:
	GameState.current_room_id = "ch5_hacsa_beach"
	GameState.current_chapter_id = "ch5_hacsa_beach"
	GameState.opening_flags.beach_headlights_on = true
	var scene := _mount_scene("res://levels/ch5_hacsa_beach/beach_scene.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	scene.set_headlights(true)
	scene.player.position = Vector2(675, 360)
	scene.player.reset_physics_interpolation()
	var cam := scene.player.get_node("Camera2D") as Camera2D
	if is_instance_valid(cam):
		cam.reset_smoothing()
	if is_instance_valid(scene.ghost):
		scene.ghost.position = Vector2(788, 378)
		scene.ghost.active = true
		scene.ghost.visible = true
		scene.ghost.reset_physics_interpolation()
	await _frames(6)
	await _mark_start()
	# Sprint up-left through the bright headlight cone with cleaver Butcher right on Dawen's heels!
	await _walk_dir(scene.player, ["move_left", "move_up"], Vector2(0.95, 0.20), 95, true)
	await _walk_dir(scene.player, ["move_left"], Vector2(0.98, 0.08), 80, true)


func _shot_s10_pressure_valve() -> void:
	GameState.current_room_id = "ch5_coastal_pressure_gallery"
	GameState.current_chapter_id = "ch5_hacsa_beach"
	GameState.pending_entry_id = "from_silt_tunnel"
	GameState.opening_flags.coastal_silt_route_verified = true
	GameState.opening_flags.coastal_pressure_intro_seen = true
	GameState.opening_flags.coastal_pressure_diagram_seen = true
	GameState.opening_flags.coastal_pressure_gauge_seen = true
	GameState.opening_flags.coastal_pressure_drain_seen = true
	GameState.opening_flags.coastal_pressure_inlet_closed = true
	GameState.opening_flags.coastal_pressure_bypass_open = true
	var scene := _mount_scene("res://levels/ch5_hacsa_beach/coastal_pressure_gallery_060.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	scene.player.position = Vector2(1045, 360)
	scene.player.aim_override = true
	scene.player.look_dir = scene.player.position.direction_to(scene.TARGETS.bleed)
	scene.player.reset_physics_interpolation()
	var cam := scene.player.get_node("Camera2D") as Camera2D
	if is_instance_valid(cam):
		cam.reset_smoothing()
	await _frames(4)
	# Open the real riveted pressure console
	var e_press := InputEventAction.new()
	e_press.action = "interact"
	e_press.pressed = true
	Input.parse_input_event(e_press)
	await _frames(4)
	var e_rel := InputEventAction.new()
	e_rel.action = "interact"
	e_rel.pressed = false
	Input.parse_input_event(e_rel)
	await _frames(6)
	await _mark_start()
	# Hold red gauge briefly (0.35s)
	await _frames(20)
	# Spin the final bleeder cast-iron wheel! Watch wheel turn + steam + kPa needle sweep to 0!
	if is_instance_valid(scene.widget):
		scene.widget.captions[2].pressed.emit()
	await _frames(100)
	# Close panel to show floodwater receding in the concrete gallery
	_hide_all_dialogs(scene)
	await _frames(85)


func _shot_s11_bus33_anomaly() -> void:
	GameState.current_room_id = "ch4_bus_loop"
	GameState.pending_entry_id = "loop_start"
	var scene := _mount_scene("res://levels/ch4_bus/bus_loop.tscn")
	await _frames(12)
	_hide_all_dialogs(scene)
	scene.current_anomaly = "stop_screen"
	scene._apply_anomaly_visuals()
	# Start right near the glowing crimson LED「下一站：枉死坡」at x=920!
	scene.player.position = Vector2(855, 283)
	scene.player.aim_override = true
	scene.player.look_dir = Vector2(0.65, -0.76).normalized()
	scene.player.reset_physics_interpolation()
	scene.camera.reset_smoothing()
	await _frames(6)
	await _mark_start()
	# Beat 1 (0.0-2.5s): walk right under glowing crimson「枉死坡」LED board sweeping flashlight across it
	await _walk_dir(scene.player, ["move_right"], Vector2(0.55, -0.83), 90, false)
	await _smooth_aim(scene.player, -0.95, -1.55, 60)
	# Beat 2 (2.5-4.1s): snap to mid-bus window (x=490) as pale wet handprints slap the glass right in the beam!
	scene.player.position = Vector2(490, 283)
	scene.player.reset_physics_interpolation()
	scene.camera.reset_smoothing()
	scene.hands_sprite.position = Vector2(460, 88)
	scene.hands_sprite.scale = Vector2.ONE * 0.15
	scene.hands_sprite.visible = true
	scene.hands_sprite.play("slap")
	await _smooth_aim(scene.player, -1.25, -1.75, 48)
	await _frames(45)
	# Beat 3 (4.1-6.7s): sprint left to the mounted red brass bell, pull it visibly, and rush to rear door!
	await _walk_dir(scene.player, ["move_left"], Vector2(-0.92, -0.25), 100, true)
	scene.player.position = Vector2(222, 283)
	scene._handle_interaction()
	await _frames(26)
	await _walk_dir(scene.player, ["move_left"], Vector2(-1.0, 0.0), 46, true)


func _shot_s11_handprint_hd() -> void:
	var out_dir := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out_dir = arg.substr(6)
	DisplayServer.window_set_size(Vector2i(1920, 1080))
	get_window().size = Vector2i(1920, 1080)
	GameState.current_room_id = "ch4_bus_loop"
	GameState.pending_entry_id = "loop_start"
	var scene := _mount_scene("res://levels/ch4_bus/bus_loop.tscn")
	await _frames(14)
	_hide_all_dialogs(scene)
	scene.current_anomaly = "window_hands"
	scene._apply_anomaly_visuals()
	scene.player.position = Vector2(490, 283)
	scene.player.aim_override = true
	scene.player.look_dir = Vector2.from_angle(-1.28)
	scene.player.reset_physics_interpolation()
	scene.camera.reset_smoothing()
	scene.hands_sprite.position = Vector2(460, 88)
	scene.hands_sprite.scale = Vector2.ONE * 0.15
	scene.hands_sprite.visible = false
	await _frames(6)
	await _mark_start()
	if out_dir != "":
		DirAccess.make_dir_recursive_absolute(out_dir)
		for i in range(108):
			if i < 18:
				var t := float(i) / 17.0
				scene.player.look_dir = Vector2.from_angle(lerp_angle(-1.28, -1.60, t))
			elif i == 18:
				scene.hands_sprite.visible = true
				scene.hands_sprite.play("slap")
			elif i < 66:
				var t2 := float(i - 18) / 47.0
				scene.player.look_dir = Vector2.from_angle(lerp_angle(-1.60, -1.72, t2))
			await get_tree().physics_frame
			await RenderingServer.frame_post_draw
			var shot_img := get_viewport().get_texture().get_image()
			if shot_img.get_format() != Image.FORMAT_RGB8:
				shot_img.convert(Image.FORMAT_RGB8)
			var hdr := ("P6\n%d %d\n255\n" % [shot_img.get_width(), shot_img.get_height()]).to_ascii_buffer()
			var f := FileAccess.open(out_dir.path_join("f_%04d.ppm" % i), FileAccess.WRITE)
			f.store_buffer(hdr)
			f.store_buffer(shot_img.get_data())
			f.close()
		print("HANDPRINT_HD_DONE frames=108 size=%dx%d" % [get_viewport().size.x, get_viewport().size.y])
		return
	await _smooth_aim(scene.player, -1.28, -1.60, 18)
	scene.hands_sprite.visible = true
	scene.hands_sprite.play("slap")
	await _smooth_aim(scene.player, -1.60, -1.72, 48)
	await _frames(60)


func _shot_s12a_pipe_knock() -> void:
	var fixture := preload("res://tests/ch6_rescue_061.gd").new()
	fixture._prepare_state()
	fixture.free()
	var scene := _mount_scene("res://levels/ch6_abandoned_vip/abandoned_vip_rescue_061.tscn")
	await _frames(24)
	_hide_all_dialogs(scene)
	scene.player.aim_override = true
	scene.player.position = Vector2(224, 312)
	scene.player.reset_physics_interpolation()
	(scene.player.get_node("Camera2D") as Camera2D).reset_smoothing()
	GameState.opening_flags.ch6_jiamin_pipe_found = true
	await _frames(6)
	await _mark_start()
	scene._send_jiamin_signal()
	await _frames(10)
	scene._strike_jiamin_pipe()
	await _frames(26)
	scene._strike_jiamin_pipe()
	await _frames(38)
	scene._strike_jiamin_pipe()
	await _frames(28)


func _shot_s12b_electric_arc() -> void:
	var fixture := preload("res://tests/ch6_rescue_061.gd").new()
	fixture._prepare_state()
	fixture.free()
	GameState.opening_flags.ch6_route_diagram_seen = true
	GameState.opening_flags.ch6_pipe_route_verified = true
	GameState.opening_flags.ch6_live_signal_received = true
	GameState.opening_flags.ch6_circuit_isolated = true
	GameState.opening_flags.ch6_entity_lured = true
	GameState.opening_flags.ch6_entity_bound = false
	var scene := _mount_scene("res://levels/ch6_abandoned_vip/abandoned_vip_rescue_061.tscn")
	await _frames(24)
	_hide_all_dialogs(scene)
	scene.player.position = scene.TARGETS["lock_lever"] + Vector2(0, 36)
	scene.player.look_dir = Vector2.UP
	scene.player.set_appearance("flashlight")
	scene.player.reset_physics_interpolation()
	var cam := scene.player.get_node("Camera2D") as Camera2D
	cam.position = Vector2(-40, -35)
	cam.reset_smoothing()
	if is_instance_valid(scene.shadow):
		scene.shadow.position = scene.lure_anchor.position
		scene.shadow.active = false
		scene.shadow.visible = true
		scene.shadow.reset_physics_interpolation()
	await _frames(8)
	await _mark_start()
	await _frames(20)
	if is_instance_valid(scene.shadow):
		scene.shadow.position = scene.lure_anchor.position
		scene.shadow.active = true
	scene._lock_entity()
	await _frames(88)


func _shot_s13_sunrise_walk() -> void:
	var fixture := preload("res://tests/ch6_rescue_061.gd").new()
	fixture._prepare_state()
	fixture.free()
	GameState.opening_flags.ch6_route_diagram_seen = true
	GameState.opening_flags.ch6_pipe_route_verified = true
	GameState.opening_flags.ch6_live_signal_received = true
	GameState.opening_flags.ch6_circuit_isolated = true
	GameState.opening_flags.ch6_entity_lured = true
	GameState.opening_flags.ch6_entity_bound = true
	GameState.opening_flags.ch6_jiamin_rescued = true
	GameState.opening_flags.ch6_reunion_seen = true
	GameState.take_demo_item("ahhao_camera")
	var scene := _mount_scene("res://levels/ch6_abandoned_vip/abandoned_vip_rescue_061.tscn")
	await _frames(24)
	_hide_all_dialogs(scene)
	scene._spawn_rescued_jiamin(false)
	scene.player.position = Vector2(980, 540)
	scene.player.set_appearance("flashlight")
	scene.player.reset_physics_interpolation()
	if is_instance_valid(scene.rescued_jiamin):
		scene.rescued_jiamin.position = Vector2(1015, 542)
		scene.rescued_jiamin.reset_physics_interpolation()
	(scene.player.get_node("Camera2D") as Camera2D).reset_smoothing()
	await _frames(8)
	await _mark_start()
	scene._play_assisted_departure()
	await _frames(225)

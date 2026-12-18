import collections
import struct
from pathlib import Path
import xcffib
import xcffib.xproto
from zenithwm import utils
from zenithwm import cursor_manager
import pygame



script_directory = Path(__file__).resolve().parent

conn = None
root = None
screen = None
close_sound = None
minimize_sound = None
restore_sound = None
fullscreen_sound = None
unfullscreen_sound = None


default_window_width_ratio = 0.75
default_window_height_ratio = 0.75
minimized_windows = {}
fullscreened_windows = {}
pinned_windows = set()
deferred = collections.deque()
wm_state_atom = None
current_cursor = None


mod4_down = False
control_down = False
button1_down = False
shift_down = False
move_held = False
resize_held = False



def set_cursor_state(cursor_name):
	global current_cursor
	if current_cursor == cursor_name:
		return


	cursor_manager.set_cursor(str(script_directory.parent / "assets" / "cursors" / f"{cursor_name}.svg"), 32, (0, 0))
	current_cursor = cursor_name



def init_sounds():
	global close_sound, minimize_sound, restore_sound, fullscreen_sound, unfullscreen_sound
	pygame.mixer.init()
	close_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "pop.mp3"))
	minimize_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "minimize.wav"))
	restore_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "restore.wav"))
	fullscreen_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "fullscreen-enter.wav"))
	unfullscreen_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "fullscreen-exit.wav"))



def play_close_sound():
	if close_sound is not None:
		close_sound.stop(); close_sound.play()



def is_dock_window(window):
	try:
		type_atom = conn.core.InternAtom(False, len("_NET_WM_WINDOW_TYPE"), "_NET_WM_WINDOW_TYPE").reply().atom
		dock_atom = conn.core.InternAtom(False, len("_NET_WM_WINDOW_TYPE_DOCK"), "_NET_WM_WINDOW_TYPE_DOCK").reply().atom
		reply = conn.core.GetProperty(
			False,
			window,
			type_atom,
			xcffib.xproto.Atom.ATOM,
			0,
			32
		).reply()
		return dock_atom in list(reply.value)
	except xcffib.Error:
		return False



def is_alive(window, viewable=False):
	try:
		attrs = conn.core.GetWindowAttributes(window).reply()
	except xcffib.Error:
		return False


	if viewable:
		return (attrs.map_state == xcffib.xproto.MapState.Viewable
			and not attrs.override_redirect
			and not is_dock_window(window))


	return True



def target_window(window=None):
	if window is None:
		window = utils.get_mouse_window(conn)
		if window in (0, root):
			window = conn.core.GetInputFocus().reply().focus


	if window in (0, 1, root):
		return None


	return window



def remove_tracked_window(window):
	minimized_windows.pop(window, None)
	fullscreened_windows.pop(window, None)
	pinned_windows.discard(window)



def set_wm_state(window, state):
	global wm_state_atom
	if wm_state_atom is None:
		wm_state_atom = conn.core.InternAtom(False, 8, 'WM_STATE').reply().atom


	conn.core.ChangeProperty(
		xcffib.xproto.PropMode.Replace, window, wm_state_atom, wm_state_atom,
		32, 2, struct.pack('II', state, 0)
	)



def all_windows(function=None):
	global conn, root
	if conn is None or root is None:
		return []
	windows = conn.core.QueryTree(root).reply().children
	if function is None:
		return windows


	for window in windows:
		function(window)



def minimize_window(window=None):
	if window is None and shift_down:
		all_windows(minimize_window)
		return


	window = target_window(window)
	if window is None or not is_alive(window, viewable=True):
		return


	try:
		if minimize_sound is not None:
			minimize_sound.stop(); minimize_sound.play()
		geom = utils.get_window_geometry(conn, window)
		minimized_windows[window] = [geom.x, geom.y, geom.width, geom.height]
		conn.core.UnmapWindow(window)
		set_wm_state(window, 3)
		conn.flush()
	except xcffib.Error:
		minimized_windows.pop(window, None)



def restore_window(window=None):
	if window is None and shift_down:
		for win in list(minimized_windows):
			restore_window(win)
		return


	if not minimized_windows:
		return


	if window is None:
		window = next(reversed(minimized_windows))


	if window not in minimized_windows:
		return


	x, y, target_w, target_h = minimized_windows.pop(window)
	if not is_alive(window):
		return


	try:
		if restore_sound is not None:
			restore_sound.stop(); restore_sound.play()
		conn.core.ConfigureWindow(
			window,
			xcffib.xproto.ConfigWindow.X |
			xcffib.xproto.ConfigWindow.Y |
			xcffib.xproto.ConfigWindow.Width |
			xcffib.xproto.ConfigWindow.Height,
			[x, y, target_w, target_h]
		)
		conn.core.MapWindow(window)
		set_wm_state(window, 1)
		conn.flush()
	except xcffib.Error:
		pass



def fullscreen_window(window=None):
	global conn, screen, fullscreened_windows


	if window is None and shift_down:
		all_windows(fullscreen_window)
		return


	if window is None:
		window = target_window()


	if window is None or window == 0:
		return


	if window in fullscreened_windows:
		original_width, original_height, original_x, original_y = fullscreened_windows[window]
		del fullscreened_windows[window]

		conn.core.ConfigureWindow(
			window,
			xcffib.xproto.ConfigWindow.X |
			xcffib.xproto.ConfigWindow.Y |
			xcffib.xproto.ConfigWindow.Width |
			xcffib.xproto.ConfigWindow.Height,
			[original_x, original_y, original_width, original_height]
		)

		if unfullscreen_sound is not None:
			unfullscreen_sound.stop(); unfullscreen_sound.play()

		conn.flush()
		return


	geometry = conn.core.GetGeometry(window).reply()
	fullscreened_windows[window] = (geometry.width, geometry.height, geometry.x, geometry.y)

	conn.core.ConfigureWindow(
		window,
		xcffib.xproto.ConfigWindow.X |
		xcffib.xproto.ConfigWindow.Y |
		xcffib.xproto.ConfigWindow.Width |
		xcffib.xproto.ConfigWindow.Height,
		[0, 0, screen.width_in_pixels, screen.height_in_pixels]
	)

	if fullscreen_sound is not None:
		fullscreen_sound.stop(); fullscreen_sound.play()

	conn.flush()



def focus_window(window):
	if window in (None, 0, 1, root):
		return


	try:
		conn.core.SetInputFocus(
			xcffib.xproto.InputFocus.PointerRoot,
			window,
			xcffib.xproto.Time.CurrentTime
		)


		conn.flush()
	except xcffib.Error:
		pass



def raise_window(window):
	global conn
	if window == 0:
		return


	conn.core.ConfigureWindow(
		window,
		xcffib.xproto.ConfigWindow.StackMode,
		[xcffib.xproto.StackMode.Above]
	)


	conn.flush()



def raise_pinned():
	global pinned_windows
	for win in list(pinned_windows):
		if not is_alive(win):
			pinned_windows.discard(win)
			continue


		raise_window(win)



def pin_window(window=None):
	global conn, pinned_windows
	if window is None:
		window = target_window()


	if window is not None and window != 0:
		if window in pinned_windows:
			pinned_windows.remove(window)
		else:
			pinned_windows.add(window)


	raise_pinned()



def move_window(window, position_x=None, position_y=None):
	global conn, fullscreened_windows
	if position_x is None and position_y is None and shift_down:
		all_windows(move_window)
		return


	if window is None:
		window = target_window()


	if window is None or window == 0:
		return


	if window in fullscreened_windows:
		return


	if position_x is None or position_y is None:
		pointer = conn.core.QueryPointer(root).reply()
		position_x = pointer.root_x
		position_y = pointer.root_y


	conn.core.ConfigureWindow(
		window,
		xcffib.xproto.ConfigWindow.X | xcffib.xproto.ConfigWindow.Y,
		[position_x, position_y]
	)


	conn.flush()



def resize_window(window, width, height):
	global conn, fullscreened_windows
	if window == 0 or window in fullscreened_windows:
		return


	conn.core.ConfigureWindow(
		window,
		xcffib.xproto.ConfigWindow.Width | xcffib.xproto.ConfigWindow.Height,
		[max(1, width), max(1, height)]
	)


	conn.flush()



def run(connection):
	global conn, root, screen, mod4_down, control_down, button1_down, shift_down, move_held, resize_held
	conn = connection
	screen = conn.get_setup().roots[0]
	root = screen.root
	init_sounds()
	f_keycode = utils.get_key_code(conn, 'f')
	p_keycode = utils.get_key_code(conn, 'p')
	q_keycode = utils.get_key_code(conn, 'q')
	r_keycode = utils.get_key_code(conn, 'r')


	pressed = False
	raise_pressed = False
	super_ctrl_pressed = False
	fullscreen_pressed = False
	pin_pressed = False
	minimize_pressed = False
	restore_pressed = False
	window = 0
	offset_x = 0
	offset_y = 0
	resizing = False
	resize_target = 0
	corner_size = 60
	active_corner = 0


	known_windows = set(all_windows())

	while True:
		pointer = conn.core.QueryPointer(root).reply()


		mod4_down = bool(pointer.mask & xcffib.xproto.KeyButMask.Mod4)
		control_down = bool(pointer.mask & xcffib.xproto.KeyButMask.Control)
		button1_down = bool(pointer.mask & xcffib.xproto.KeyButMask.Button1)
		shift_down = bool(pointer.mask & xcffib.xproto.KeyButMask.Shift)


		move_held = mod4_down and button1_down and not shift_down
		resize_held = mod4_down and shift_down and button1_down


		plain_click = (not mod4_down) and button1_down


		super_ctrl_held = (
			mod4_down and
			control_down and
			not (
				bool(pointer.mask & xcffib.xproto.KeyButMask.Button1) or
				bool(pointer.mask & xcffib.xproto.KeyButMask.Button2) or
				bool(pointer.mask & xcffib.xproto.KeyButMask.Button3)
			)
		)


		if super_ctrl_held and not super_ctrl_pressed:
			super_ctrl_pressed = True


		if not mod4_down or not control_down:
			super_ctrl_pressed = False


		f_down = f_keycode is not None and utils.is_key_pressed(conn, 'f')
		if mod4_down and f_down and not fullscreen_pressed:
			fullscreen_pressed = True
			fullscreen_window()


		if not mod4_down or not f_down:
			fullscreen_pressed = False


		p_down = p_keycode is not None and utils.is_key_pressed(conn, 'p')
		if mod4_down and p_down and not pin_pressed:
			pin_pressed = True
			pin_window()


		if not mod4_down or not p_down:
			pin_pressed = False


		q_down = q_keycode is not None and utils.is_key_pressed(conn, 'q')
		if mod4_down and q_down and not minimize_pressed:
			minimize_pressed = True
			minimize_window()


		if not mod4_down or not q_down:
			minimize_pressed = False


		r_down = r_keycode is not None and utils.is_key_pressed(conn, 'r')
		if mod4_down and r_down and not restore_pressed:
			restore_pressed = True
			restore_window()


		if not mod4_down or not r_down:
			restore_pressed = False


		if resize_held and not pressed:
			pressed = True
			target_window_id = utils.get_mouse_window(conn)
			if target_window_id != 0 and target_window_id not in fullscreened_windows:
				geometry = utils.get_window_geometry(conn, target_window_id)


				in_left = pointer.root_x < geometry.x + corner_size
				in_right = pointer.root_x > geometry.x + geometry.width - corner_size
				in_top = pointer.root_y < geometry.y + corner_size
				in_bottom = pointer.root_y > geometry.y + geometry.height - corner_size


				is_top_left = in_top and in_left
				is_top_right = in_top and in_right
				is_bottom_left = in_bottom and in_left
				is_bottom_right = in_bottom and in_right


				is_top = in_top and not in_left and not in_right
				is_bottom = in_bottom and not in_left and not in_right
				is_left = in_left and not in_top and not in_bottom
				is_right = in_right and not in_top and not in_bottom


				if is_top_left:
					resizing = True
					resize_target = target_window_id
					active_corner = 1


				elif is_top_right:
					resizing = True
					resize_target = target_window_id
					active_corner = 2


				elif is_bottom_left:
					resizing = True
					resize_target = target_window_id
					active_corner = 3


				elif is_bottom_right:
					resizing = True
					resize_target = target_window_id
					active_corner = 4


				elif is_top:
					resizing = True
					resize_target = target_window_id
					active_corner = 5


				elif is_bottom:
					resizing = True
					resize_target = target_window_id
					active_corner = 6


				elif is_left:
					resizing = True
					resize_target = target_window_id
					active_corner = 7


				elif is_right:
					resizing = True
					resize_target = target_window_id
					active_corner = 8


		if plain_click and not raise_pressed:
			raise_pressed = True
			target_window_id = utils.get_mouse_window(conn)

			if target_window_id != 0:
				if is_alive(target_window_id, viewable=True):
					focus_window(target_window_id)


				raise_window(target_window_id)
				raise_pinned()


		if not button1_down:
			raise_pressed = False
			resizing = False
			resize_target = 0
			active_corner = 0


		if move_held and not pressed:
			pressed = True
			window = utils.get_mouse_window(conn)


			if window != 0:
				geometry = utils.get_window_geometry(conn, window)
				offset_x = pointer.root_x - geometry.x
				offset_y = pointer.root_y - geometry.y


			set_cursor_state("all-scroll")


		if not move_held and not resize_held:
			pressed = False
			window = 0
			set_cursor_state("default")


		if resizing:
			geometry = utils.get_window_geometry(conn, resize_target)
			width = geometry.width
			height = geometry.height
			x = geometry.x
			y = geometry.y


			if active_corner == 1:
				width = geometry.width + (geometry.x - pointer.root_x)
				height = geometry.height + (geometry.y - pointer.root_y)
				x = pointer.root_x
				y = pointer.root_y


			elif active_corner == 2:
				width = pointer.root_x - geometry.x
				height = geometry.height + (geometry.y - pointer.root_y)
				y = pointer.root_y


			elif active_corner == 3:
				width = geometry.width + (geometry.x - pointer.root_x)
				height = pointer.root_y - geometry.y
				x = pointer.root_x


			elif active_corner == 4:
				width = pointer.root_x - geometry.x
				height = pointer.root_y - geometry.y


			elif active_corner == 5:
				height = geometry.height + (geometry.y - pointer.root_y)
				y = pointer.root_y


			elif active_corner == 6:
				height = pointer.root_y - geometry.y


			elif active_corner == 7:
				width = geometry.width + (geometry.x - pointer.root_x)
				x = pointer.root_x


			elif active_corner == 8:
				width = pointer.root_x - geometry.x

			resize_window(resize_target, width, height)
			move_window(resize_target, x, y)

		elif move_held and window != 0:
			move_window(window, pointer.root_x - offset_x, pointer.root_y - offset_y)


		raise_pinned()
		for opened_window in all_windows():
			if opened_window not in known_windows:
				default_width = max(1, int(screen.width_in_pixels * default_window_width_ratio))
				default_height = max(1, int(screen.height_in_pixels * default_window_height_ratio))
				default_x = (screen.width_in_pixels - default_width) // 2
				default_y = (screen.height_in_pixels - default_height) // 2
				conn.core.ConfigureWindow(
					opened_window,
					xcffib.xproto.ConfigWindow.X |
					xcffib.xproto.ConfigWindow.Y |
					xcffib.xproto.ConfigWindow.Width |
					xcffib.xproto.ConfigWindow.Height,
					[default_x, default_y, default_width, default_height]
				)
				conn.flush()
		known_windows = set(all_windows())
		yield

import xcffib
import xcffib.xproto
import xpybutil.keysymdef



def get_key_code(conn, symbol):
	min_keycode = conn.get_setup().min_keycode
	max_keycode = conn.get_setup().max_keycode
	keyboard_mapping = conn.core.GetKeyboardMapping(
		min_keycode, max_keycode - min_keycode + 1
	).reply()
	keysyms_per_keycode = keyboard_mapping.keysyms_per_keycode


	keysym = xpybutil.keysymdef.keysyms[symbol]

	for code in range(min_keycode, max_keycode + 1):
		for offset in range(0, keysyms_per_keycode):
			if keyboard_mapping.keysyms[(code - min_keycode) * keysyms_per_keycode + offset] == keysym:
				return code

	return None



def get_mouse_window(conn):
	root = conn.get_setup().roots[0].root
	return conn.core.QueryPointer(root).reply().child



def get_window_attributes(conn, window):
	return conn.core.GetWindowAttributes(window).reply()



def get_window_geometry(conn, window):
	return conn.core.GetGeometry(window).reply()



def get_window_ids(conn):
	root = conn.get_setup().roots[0].root
	return [
		w for w in conn.core.QueryTree(root).reply().children
		if get_window_attributes(conn, w).map_state == xcffib.xproto.MapState.Viewable
	]



def get_mouse_position_on_window(conn, window):
	pointer = conn.core.QueryPointer(window).reply()
	return pointer.win_x, pointer.win_y



def has_requested_geometry(conn, window, target_x, target_y, target_width, target_height):
	geom = get_window_geometry(conn, window)
	return (
		geom.x == target_x and
		geom.y == target_y and
		geom.width == target_width and
		geom.height == target_height
	)



def is_key_pressed(conn, symbol):
	keycode = get_key_code(conn, symbol)

	if keycode is None:
		return False

	keymap = conn.core.QueryKeymap().reply().keys
	return (keymap[keycode // 8] & (1 << (keycode % 8))) != 0



def get_pressed_binding(conn, bindings):
	for modifier, symbol, action in bindings:
		if is_key_pressed(conn, symbol):
			return action

	return None

import xcffib
import xcffib.xproto
from zenithwm import utils



connection = None
super_and_left_click = False
super_and_insert = False
mode = "horizontal"



def is_dock_window(connection, window):
	try:
		type_atom = connection.core.InternAtom(False, len("_NET_WM_WINDOW_TYPE"), "_NET_WM_WINDOW_TYPE").reply().atom
		dock_atom = connection.core.InternAtom(False, len("_NET_WM_WINDOW_TYPE_DOCK"), "_NET_WM_WINDOW_TYPE_DOCK").reply().atom
		reply = connection.core.GetProperty(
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



def get_windows(connection):
	result = []
	for w in utils.get_window_ids(connection):
		try:
			attrs = utils.get_window_attributes(connection, w)
			if attrs.override_redirect:
				continue
			if is_dock_window(connection, w):
				continue
			result.append(w)
		except xcffib.Error:
			pass
	return sorted(result)



def get_geometry_snapshot(connection, windows):
	snapshot = []
	for w in windows:
		try:
			geom = utils.get_window_geometry(connection, w)
			snapshot.append((w, geom.x, geom.y, geom.width, geom.height))
		except xcffib.Error:
			pass
	return snapshot



def handle_map_request(connection, event, screen, on_first_map=None):
	attrs = utils.get_window_attributes(connection, event.window)
	if attrs.override_redirect:
		return False

	if is_dock_window(connection, event.window):
		connection.core.MapWindow(event.window)
		return True

	width = 960
	height = 640
	x = (screen.width_in_pixels - width) // 2
	y = (screen.height_in_pixels - height) // 2
	connection.core.ConfigureWindow(
		event.window,
		xcffib.xproto.ConfigWindow.X |
		xcffib.xproto.ConfigWindow.Y |
		xcffib.xproto.ConfigWindow.Width |
		xcffib.xproto.ConfigWindow.Height,
		[x, y, width, height]
	)
	if on_first_map is not None:
		on_first_map(event.window)
	connection.core.MapWindow(event.window)
	return True



def handle_configure_request(connection, event, is_viewable):
	attrs = utils.get_window_attributes(connection, event.window)
	if not is_viewable or attrs.override_redirect or is_dock_window(connection, event.window):
		connection.core.ConfigureWindow(
			event.window,
			xcffib.xproto.ConfigWindow.X |
			xcffib.xproto.ConfigWindow.Y |
			xcffib.xproto.ConfigWindow.Width |
			xcffib.xproto.ConfigWindow.Height |
			xcffib.xproto.ConfigWindow.BorderWidth |
			xcffib.xproto.ConfigWindow.Sibling |
			xcffib.xproto.ConfigWindow.StackMode,
			[
				event.x, event.y, event.width, event.height,
				event.border_width, event.sibling, event.stack_mode
			]
		)
		return True

	divide(connection)
	return False



def divide(connection):
	setup = connection.get_setup()
	screen = setup.roots[connection.pref_screen]
	screen_width = screen.width_in_pixels
	screen_height = screen.height_in_pixels
	windows = get_windows(connection)
	number_of_windows = len(windows)
	spacing = 10

	window_position_x = []
	window_position_y = []



	if number_of_windows == 0:
		return




	if number_of_windows == 1:
		connection.core.ConfigureWindow(
			windows[0],
			xcffib.xproto.ConfigWindow.X | xcffib.xproto.ConfigWindow.Y | xcffib.xproto.ConfigWindow.Width | xcffib.xproto.ConfigWindow.Height,
			[0, 0, screen_width, screen_height]
		)
		connection.flush()
		return



	if number_of_windows % 2 != 0:
		effective_windows = number_of_windows + 1


	else:
		effective_windows = number_of_windows



	if mode == "horizontal":
		cols = effective_windows // 2
		usable_width = screen_width - spacing * (cols + 1)
		window_width = usable_width / cols
		usable_height = screen_height - spacing * 3
		window_height = usable_height / 2


	else:
		rows = effective_windows // 2
		usable_height = screen_height - spacing * (rows + 1)
		window_height = usable_height / rows
		usable_width = screen_width - spacing * 3
		window_width = usable_width / 2


	position_x = spacing
	position_y = spacing



	for window in range(number_of_windows):
		if mode == "horizontal":
			if position_x + window_width <= screen_width:
				window_position_x.append(position_x)
				window_position_y.append(position_y)
				position_x += window_width + spacing


			else:
				position_x = spacing
				position_y += window_height + spacing
				window_position_x.append(position_x)
				window_position_y.append(position_y)
				position_x += window_width + spacing


		else:
			if position_y + window_height <= screen_height:
				window_position_x.append(position_x)
				window_position_y.append(position_y)
				position_y += window_height + spacing


			else:
				position_y = spacing
				position_x += window_width + spacing
				window_position_x.append(position_x)
				window_position_y.append(position_y)
				position_y += window_height + spacing


	window_position = (window_position_x, window_position_y)
	window_size = (window_width, window_height)



	for i in range(number_of_windows):
		connection.core.ConfigureWindow(
			windows[i],
			xcffib.xproto.ConfigWindow.X |
			xcffib.xproto.ConfigWindow.Y |
			xcffib.xproto.ConfigWindow.Width |
			xcffib.xproto.ConfigWindow.Height,
			[
				int(window_position[0][i]),
				int(window_position[1][i]),
				int(window_size[0]),
				int(window_size[1])
			]
		)


	connection.flush()



def switch_windows():
	if not super_and_left_click:
		return


	first_window = utils.get_mouse_window(connection)

	if not first_window:
		return


	root = connection.get_setup().roots[connection.pref_screen].root
	second_window = None

	while True:
		qp = connection.core.QueryPointer(root).reply()
		super_held = bool(qp.mask & xcffib.xproto.ModMask._4)

		if not super_held:
			return

		second_window = utils.get_mouse_window(connection)

		if second_window and second_window != first_window:
			break


	if second_window is None or first_window == second_window:
		return


	try:
		first_geom = connection.core.GetGeometry(first_window).reply()
		first_geom.width += 2 * first_geom.border_width if first_geom.border_width else 0
		first_geom.height += 2 * first_geom.border_width if first_geom.border_width else 0

		second_geom = connection.core.GetGeometry(second_window).reply()
		second_geom.width += 2 * second_geom.border_width if second_geom.border_width else 0
		second_geom.height += 2 * second_geom.border_width if second_geom.border_width else 0

		connection.core.ConfigureWindow(
			first_window,
			xcffib.xproto.ConfigWindow.X | xcffib.xproto.ConfigWindow.Y,
			[second_geom.x, second_geom.y]
		)

		connection.core.ConfigureWindow(
			second_window,
			xcffib.xproto.ConfigWindow.X | xcffib.xproto.ConfigWindow.Y,
			[first_geom.x, first_geom.y]
		)

		connection.flush()
	except xcffib.Error:
		return



def run(conn):
	global connection, super_and_left_click , super_and_insert , mode
	connection = conn
	known = []
	known_geometry = []
	insert_was_down = False


	while True:
		try:
			windows = get_windows(connection)
			geometry = get_geometry_snapshot(connection, windows)


			if windows != known or (len(windows) > 1 and geometry != known_geometry):
				known = windows
				divide(connection)
				known_geometry = get_geometry_snapshot(connection, windows)
		except xcffib.Error:
			pass


		yield

		qp = connection.core.QueryPointer(connection.get_setup().roots[connection.pref_screen].root).reply()
		super_and_left_click = bool(qp.mask & xcffib.xproto.ModMask._4) and bool(qp.mask & xcffib.xproto.ButtonMask._1)
		super_and_insert = bool(qp.mask & xcffib.xproto.ModMask._4) and bool(connection.core.QueryKeymap().reply().keys[14] & 64)


		if super_and_left_click:
			switch_windows()


		if super_and_insert and not insert_was_down:
			mode = "horizontal" if mode == "vertical" else "vertical"
			divide(connection)
			known_geometry = get_geometry_snapshot(connection, get_windows(connection))


		insert_was_down = super_and_insert

import collections
import os
import select
import shlex
import struct
import subprocess
import time
from pathlib import Path
import pygame
import xcffib
import xcffib.xproto
import xpybutil.keybind
from zenithwm import cursor_manager
from zenithwm import division_management
from zenithwm.utils import (
	get_key_code,
	get_mouse_window,
	get_window_attributes,
	get_window_geometry,
	get_window_ids
)



script_directory = Path(__file__).resolve().parent

connection = None
root_window = None
screen = None
open_sound = None
exit_sound = None
close_sound = None
dbus_process = None
active_display = ":0"


deferred = collections.deque()
wm_state_atom = None


bindings = [
	(xcffib.xproto.KeyButMask.Mod4, '1', 'rofi'),
	(xcffib.xproto.KeyButMask.Mod4, 'Delete', 'exit'),
	(xcffib.xproto.KeyButMask.Mod4, 'w', 'close'),
	(xcffib.xproto.KeyButMask.Mod4, 'q', 'minimize'),
	(xcffib.xproto.KeyButMask.Mod4, 'r', 'restore')
]



def get_active_display(conn=None):
	env_display = os.environ.get("DISPLAY", "").strip()
	if env_display:
		return env_display
	display_string = getattr(conn, "display_string", None) if conn is not None else None
	if isinstance(display_string, str) and display_string.strip():
		return display_string.strip()
	return ":0"



def force_x11_env(display=None):
	resolved_display = display or get_active_display(connection)
	os.environ["DISPLAY"] = resolved_display
	os.environ["WAYLAND_DISPLAY"] = ""
	os.environ["GDK_BACKEND"] = "x11"
	os.environ["QT_QPA_PLATFORM"] = "xcb"
	os.environ["SDL_VIDEODRIVER"] = "x11"
	os.environ["GSK_RENDERER"] = "gl"



def ensure_dbus_session():
	global dbus_process
	try:
		proc = subprocess.Popen(
			["dbus-daemon", "--session", "--print-address", "--nofork"],
			stdout=subprocess.PIPE,
			stderr=subprocess.DEVNULL,
			text=True
		)
		address = proc.stdout.readline().strip() if proc.stdout else ""
		if address:
			os.environ["DBUS_SESSION_BUS_ADDRESS"] = address
			dbus_process = proc
	except OSError:
		pass



def stop_dbus_session():
	global dbus_process
	if dbus_process is not None:
		try:
			dbus_process.terminate()
			dbus_process.wait(timeout=1)
		except Exception:
			pass
		dbus_process = None



def set_ewmh_wm_name(conn, root, wm_name):
	supporting_win = conn.generate_id()
	conn.core.CreateWindow(
		0,
		supporting_win,
		root,
		-1, -1, 1, 1, 0,
		xcffib.xproto.WindowClass.InputOnly,
		0,
		0, []
	)

	check_atom = conn.core.InternAtom(False, len('_NET_SUPPORTING_WM_CHECK'), '_NET_SUPPORTING_WM_CHECK').reply().atom
	wm_name_atom = conn.core.InternAtom(False, len('_NET_WM_NAME'), '_NET_WM_NAME').reply().atom
	utf8_atom = conn.core.InternAtom(False, len('UTF8_STRING'), 'UTF8_STRING').reply().atom
	window_atom = xcffib.xproto.Atom.WINDOW


	win_bytes = struct.pack('I', supporting_win)
	name_bytes = wm_name.encode('utf-8')

	conn.core.ChangeProperty(xcffib.xproto.PropMode.Replace, root, check_atom, window_atom, 32, 1, win_bytes)
	conn.core.ChangeProperty(xcffib.xproto.PropMode.Replace, supporting_win, check_atom, window_atom, 32, 1, win_bytes)
	conn.core.ChangeProperty(xcffib.xproto.PropMode.Replace, supporting_win, wm_name_atom, utf8_atom, 8, len(name_bytes), name_bytes)
	conn.flush()
	return supporting_win



def set_border(width=2, active=0xDC143C, inactive=0x808080):
	if connection is None:
		return


	focused = connection.core.GetInputFocus().reply().focus
	for window in get_window_ids(connection):
		try:
			if get_window_attributes(connection, window).override_redirect:
				continue
			connection.core.ConfigureWindow(
				window,
				xcffib.xproto.ConfigWindow.BorderWidth,
				[width]
			)
			connection.core.ChangeWindowAttributes(
				window,
				xcffib.xproto.CW.BorderPixel,
				[active if window == focused else inactive]
			)
		except xcffib.Error:
			pass


	connection.flush()



def is_alive(window, viewable=False):
	try:
		attrs = connection.core.GetWindowAttributes(window).reply()
	except xcffib.Error:
		return False


	if viewable:
		return (attrs.map_state == xcffib.xproto.MapState.Viewable
			and not attrs.override_redirect)


	return True



def target_window(window=None):
	if window is None:
		window = get_mouse_window(connection)
		if window in (0, root_window):
			window = connection.core.GetInputFocus().reply().focus


	if window in (0, 1, root_window):
		return None


	return window



def focus_window(window):
	if connection is None or window in (None, 0, 1, root_window):
		return


	try:
		connection.core.SetInputFocus(
			xcffib.xproto.InputFocus.PointerRoot,
			window,
			xcffib.xproto.Time.CurrentTime
		)
	except xcffib.Error:
		pass



def set_wm_state(window, state):
	global wm_state_atom
	if wm_state_atom is None:
		wm_state_atom = connection.core.InternAtom(False, 8, 'WM_STATE').reply().atom


	connection.core.ChangeProperty(
		xcffib.xproto.PropMode.Replace, window, wm_state_atom, wm_state_atom,
		32, 2, struct.pack('II', state, 0)
	)



def close_window(window=None):
	if window is None:
		window = target_window(window)


	if window is None:
		return


	close_sound.stop(); close_sound.play()


	try:
		protocols_atom = xpybutil.core.intern_atom(0, 'WM_PROTOCOLS').reply().atom
		delete_atom = xpybutil.core.intern_atom(0, 'WM_DELETE_WINDOW').reply().atom


		property_reply = connection.core.GetProperty(
			False,
			window,
			protocols_atom,
			xcffib.xproto.Atom.ATOM,
			0,
			1024
		).reply()


		protocols = [value for value in property_reply.value]


		if delete_atom in protocols:
			data = xcffib.xproto.ClientMessageEvent(
				format=32,
				window=window,
				type=protocols_atom,
				data32=[delete_atom, xcffib.xproto.Time.CurrentTime, 0, 0, 0]
			)
			connection.core.SendEvent(
				False,
				window,
				xcffib.xproto.EventMask.NoEvent,
				data.pack()
			)
			connection.flush()
			return
	except Exception:
		pass


	connection.core.DestroyWindow(window)
	connection.flush()



def main():
	global connection, root_window, screen, open_sound, exit_sound, close_sound, active_display
	connection = xpybutil.conn
	active_display = get_active_display(connection)
	force_x11_env(active_display)
	ensure_dbus_session()
	screen = connection.get_setup().roots[0]
	root_window = screen.root


	cookie = connection.core.ChangeWindowAttributesChecked(
		root_window,
		xcffib.xproto.CW.EventMask,
		[
			xcffib.xproto.EventMask.SubstructureNotify |
			xcffib.xproto.EventMask.SubstructureRedirect
		]
	)


	try:
		cookie.check()
	except Exception:
		stop_dbus_session()
		return


	set_ewmh_wm_name(connection, root_window, 'ZenithWm')


	for modifier, symbol, _ in bindings:
		keycode = get_key_code(connection, symbol)


		if keycode is not None:
			for mod_comb in [modifier, modifier | xcffib.xproto.KeyButMask.Shift]:
				xpybutil.keybind.grab_key(root_window, mod_comb, keycode)


	cursor_manager.set_cursor(str(script_directory.parent / "assets" / "cursors" / "default.svg"), 32, (0, 0))
	pygame.mixer.init()
	open_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "blip.wav"))
	exit_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "exit.wav"))
	close_sound = pygame.mixer.Sound(str(script_directory.parent / "assets" / "sounds" / "pop.mp3"))


	active = True
	was_clicked = False


	try:
		for _ in division_management.run(connection):
			if not active:
				break


			try:
				pointer = connection.core.QueryPointer(root_window).reply()
				clicked = bool(pointer.mask & xcffib.xproto.KeyButMask.Button1)


				if clicked and not was_clicked:
					focus_window(get_mouse_window(connection))


				was_clicked = clicked


				if deferred:
					event = deferred.popleft()
				else:
					select.select([connection.get_file_descriptor()], [], [], 0.02)
					event = connection.poll_for_event()


				if isinstance(event, xcffib.xproto.KeyPressEvent):
					state = event.state & ~(
						xcffib.xproto.KeyButMask.Lock |
						xcffib.xproto.KeyButMask.Mod2 |
						xcffib.xproto.KeyButMask.Shift
					)
					shift_held = bool(event.state & xcffib.xproto.KeyButMask.Shift)


					for modifier, symbol, action in bindings:
						keycode = get_key_code(connection, symbol)


						if keycode == event.detail and modifier == state:
							if action == 'rofi':
								try:
									env = os.environ.copy()
									env["DISPLAY"] = active_display
									subprocess.Popen(['rofi', '-show', 'drun'], env=env)
								except OSError:
									pass


							if action == 'close':
								if shift_held:
									for window in get_window_ids(connection):
										close_window(window)
								else:
									close_window()


							if action == 'exit':
								exit_sound.stop(); exit_sound.play(); time.sleep(exit_sound.get_length())
								active = False


				if isinstance(event, xcffib.xproto.MapRequestEvent):
					attributes = get_window_attributes(connection, event.window)


					if not attributes.override_redirect:
						if not is_alive(event.window, viewable=True):
							open_sound.stop(); open_sound.play()
						connection.core.MapWindow(event.window)
						focus_window(event.window)


				if isinstance(event, xcffib.xproto.ConfigureRequestEvent) and not is_alive(event.window, viewable=True):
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


				set_border()
				connection.flush()
			except xcffib.ConnectionException:
				break
			except xcffib.Error:
				connection.flush()
	finally:
		stop_dbus_session()


	print("\033[2J\033[H", end="")



if __name__ == '__main__':
	main()


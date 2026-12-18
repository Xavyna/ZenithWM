import subprocess
from pathlib import Path



def set_cursor(svg_path, size=32, hotspot=(0, 0)):
	svg_file = Path(svg_path).expanduser().resolve()


	cache_folder = Path.home() / ".cache" / "zenithwm" / "cursors"
	cache_folder.mkdir(parents=True, exist_ok=True)

	cursor_file = cache_folder / "current_cursor"
	png_file = cursor_file.with_suffix(".png")
	config_file = cursor_file.with_suffix(".cfg")

	subprocess.run(
		["rsvg-convert", "-w", str(size), "-h", str(size), str(svg_file), "-o", str(png_file)],
		check=True
	)

	config_file.write_text("{} {} {} {}\n".format(size, hotspot[0], hotspot[1], png_file))

	subprocess.run(["xcursorgen", str(config_file), str(cursor_file)], check=True)

	subprocess.run(["xsetroot", "-xcf", str(cursor_file), str(size)], check=True)

#!/bin/sh

set -e

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)

ZENITHWM_DISPLAY_NAME="${ZENITHWM_DISPLAY:-:2}"

ZENITHWM_SCREEN_SIZE="${ZENITHWM_SCREEN:-1000x500}"

if ! command -v xinit >/dev/null 2>&1; then
	echo "run-nested.sh: xinit is missing. Installing xorg-xinit (Arch Linux)..." >&2
	if ! command -v pacman >/dev/null 2>&1; then
		echo "run-nested.sh: error: pacman not found." >&2
		exit 1
	fi
	sudo pacman -S --needed xorg-xinit
fi

if ! command -v Xephyr >/dev/null 2>&1; then
	echo "run-nested.sh: Xephyr is missing. Installing xorg-server-xephyr (Arch Linux)..." >&2
	if ! command -v pacman >/dev/null 2>&1; then
		echo "run-nested.sh: error: pacman not found." >&2
		exit 1
	fi
	sudo pacman -S --needed xorg-server-xephyr
fi

if ! command -v xinit >/dev/null 2>&1; then
	echo "run-nested.sh: xinit is still missing after installation." >&2
	exit 1
fi

if ! command -v Xephyr >/dev/null 2>&1; then
	echo "run-nested.sh: Xephyr is still missing after installation." >&2
	exit 1
fi

XEPHYR_BIN=$(command -v Xephyr)

exec xinit "$SCRIPT_DIR/xinitrc" -- "$XEPHYR_BIN" "$ZENITHWM_DISPLAY_NAME" -screen "$ZENITHWM_SCREEN_SIZE"

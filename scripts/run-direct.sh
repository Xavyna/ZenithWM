#!/bin/sh

set -e

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)

if ! command -v startx >/dev/null 2>&1; then
	echo "run-direct.sh: startx is missing. Installing xorg-xinit (Arch Linux)..." >&2
	if ! command -v pacman >/dev/null 2>&1; then
		echo "run-direct.sh: error: pacman not found." >&2
		exit 1
	fi
	sudo pacman -S --needed xorg-xinit
fi

if ! command -v startx >/dev/null 2>&1; then
	echo "run-direct.sh: startx is still missing after installation." >&2
	exit 1
fi

exec startx "$SCRIPT_DIR/xinitrc"

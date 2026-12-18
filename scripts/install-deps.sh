#!/usr/bin/env bash

RED='\033[0;31m'
RESET='\033[0m'

err() {
	printf '%bERROR: %s%b\n' "$RED" "$1" "$RESET" >&2
}

system_packages=(
	python
	xorg-server
	libxcb
	xorg-server-xephyr
	librsvg
	xorg-xcursorgen
	xorg-xsetroot
	dbus
	rofi
	git
)

python_packages=(
	xcffib
	pygame-ce
	xpybutil
)

read -r -p "Install ${#system_packages[@]} system packages? [y/N] " system_answer

if [[ "$system_answer" =~ ^[Yy]$ ]]; then
	if ! { sudo -v && sudo pacman -S --needed --noconfirm "${system_packages[@]}"; }; then
		err "pacman failed (try running sudo pacman -Syu)."
	fi
elif [[ "$system_answer" =~ ^[Nn]$ ]]; then
	echo "Cancelled."
	exit 0
else
	err "Please type y or n."
	exit 1
fi

script_dir="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$script_dir/.." || {
	err "Could not cd to ZenithWM parent directory."
	exit 1
}

if [[ ! -d .venv ]]; then
	python -m venv .venv || {
		err "Failed to create .venv."
		exit 1
	}
else
	echo ".venv already exists, skipping creation."
fi

read -r -p "Install ${#python_packages[@]} python packages? [y/N] " python_answer

if [[ "$python_answer" =~ ^[Yy]$ ]]; then
	if ! { .venv/bin/pip install --upgrade pip && .venv/bin/pip install "${python_packages[@]}"; }; then
		err "Failed to install Python packages in .venv."
		exit 1
	fi
elif [[ "$python_answer" =~ ^[Nn]$ ]]; then
	echo "Skipping Python packages."
else
	err "Please type y or n."
	exit 1
fi

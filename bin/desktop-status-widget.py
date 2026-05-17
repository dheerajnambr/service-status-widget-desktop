#!/usr/bin/env python3
"""Glass desktop widget: IP + home-library status (top-right, behind windows)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from ctypes import CDLL, RTLD_GLOBAL
from pathlib import Path

# Load gtk4-layer-shell before GTK/Wayland (fixes link-order / init failures).
_LAYER_LIB = Path("/usr/lib/x86_64-linux-gnu/libgtk4-layer-shell.so.0")
if _LAYER_LIB.is_file():
    try:
        CDLL(str(_LAYER_LIB), mode=RTLD_GLOBAL)
    except OSError:
        pass

import gi  # noqa: E402

# LayerShell must load before Gdk/Gtk so libgtk4-layer-shell links before libwayland-client.
try:
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gtk4LayerShell as LayerShell  # noqa: E402

    HAS_LAYER_SHELL = True
except (ImportError, ValueError):
    HAS_LAYER_SHELL = False
    LayerShell = None  # type: ignore[misc, assignment]

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

STATUS_JSON = Path.home() / ".config" / "conky" / "status.json"
UPDATE_SCRIPT = Path.home() / ".local/bin/desktop-status.sh"
REFRESH_SEC = 60
MARGIN_TOP = 48
MARGIN_RIGHT = 20

CSS = """
window.transparent-root {
    background-color: transparent;
}

.glass-card {
    background-color: alpha(#ffffff, 0.06);
    border: 1px solid alpha(#ffffff, 0.30);
    border-radius: 20px;
    padding: 18px 22px;
    box-shadow: 0 16px 48px alpha(#000000, 0.35);
    backdrop-filter: blur(36px) saturate(1.5);
}

.header-row { margin-bottom: 10px; }

.title {
    color: #e8f0ff;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.03em;
}

.header-icon {
    color: #79c0ff;
    min-width: 28px;
    min-height: 28px;
}

.row { padding: 7px 0; }

.row-label {
    color: alpha(#e8f0ff, 0.62);
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

.row-value {
    color: #f4f8ff;
    font-family: "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 12px;
    font-weight: 500;
}

.status-pill {
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
}

.status-up {
    background-color: alpha(#3fb950, 0.22);
    color: #7ee787;
    border: 1px solid alpha(#3fb950, 0.45);
}

.status-down {
    background-color: alpha(#f85149, 0.18);
    color: #ffa198;
    border: 1px solid alpha(#f85149, 0.40);
}

.svc-icon { min-width: 20px; min-height: 20px; }
.svc-icon-up { color: #7ee787; }
.svc-icon-down { color: alpha(#e8f0ff, 0.45); }

.divider {
    background-color: alpha(#ffffff, 0.12);
    min-height: 1px;
    margin: 4px 0 8px 0;
}

"""

BOOK_ICON_NAMES = (
    "open-book-symbolic",
    "book-symbolic",
    "library-symbolic",
    "text-x-generic-symbolic",
)


def pick_book_icon_name() -> str:
    theme = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
    for name in BOOK_ICON_NAMES:
        if theme.has_icon(name):
            return name
    return "folder-symbolic"


def run_update_script() -> None:
    if UPDATE_SCRIPT.is_file():
        subprocess.run([str(UPDATE_SCRIPT)], check=False, timeout=30)


def get_primary_monitor() -> Gdk.Monitor | None:
    """Gdk 4 / Wayland: primary monitor via GListModel (no get_primary_monitor)."""
    display = Gdk.Display.get_default()
    if display is None:
        return None
    monitors = display.get_monitors()
    if monitors is None or monitors.get_n_items() == 0:
        return None

    monitor: Gdk.Monitor | None = None
    for i in range(monitors.get_n_items()):
        item = monitors.get_item(i)
        if not isinstance(item, Gdk.Monitor):
            continue
        if hasattr(item, "is_primary") and item.is_primary():
            monitor = item
            break

    if monitor is None:
        first = monitors.get_item(0)
        if isinstance(first, Gdk.Monitor):
            monitor = first
    return monitor


def get_monitor_workarea(monitor: Gdk.Monitor) -> Gdk.Rectangle:
    if hasattr(monitor, "get_workarea"):
        return monitor.get_workarea()
    return monitor.get_geometry()


def load_status() -> dict:
    if STATUS_JSON.is_file():
        try:
            return json.loads(STATUS_JSON.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {
        "public_ip": "…",
        "lan_ip": "…",
        "service_up": False,
        "service_label": "unknown",
    }


LAYER_NONE = "none"
LAYER_BOTTOM_TR = "bottom_tr"
LAYER_OVERLAY_TR = "overlay_tr"
LAYER_X11_PIN = "x11_pin"
WINDOW_TITLE = "DesktopStatus"


def _anchor_top_right(window: Gtk.Window) -> None:
    LayerShell.set_anchor(window, LayerShell.Edge.TOP, True)
    LayerShell.set_anchor(window, LayerShell.Edge.RIGHT, True)
    LayerShell.set_anchor(window, LayerShell.Edge.LEFT, False)
    LayerShell.set_anchor(window, LayerShell.Edge.BOTTOM, False)
    LayerShell.set_margin(window, LayerShell.Edge.TOP, MARGIN_TOP)
    LayerShell.set_margin(window, LayerShell.Edge.RIGHT, MARGIN_RIGHT)
    LayerShell.set_margin(window, LayerShell.Edge.LEFT, 0)
    LayerShell.set_margin(window, LayerShell.Edge.BOTTOM, 0)


def _configure_layer_window(window: Gtk.Window) -> None:
    LayerShell.set_namespace(window, "desktop-status")
    LayerShell.set_exclusive_zone(window, -1)
    try:
        LayerShell.set_keyboard_mode(window, LayerShell.KeyboardMode.NONE)
    except (AttributeError, TypeError):
        pass
    _anchor_top_right(window)


def _display_is_wayland() -> bool:
    display = Gdk.Display.get_default()
    if display is None:
        return False
    return "wayland" in (display.get_name() or "").lower()


def init_layer_shell(window: Gtk.Window) -> str:
    """Pin window top-right via layer-shell (BOTTOM below apps)."""
    if not HAS_LAYER_SHELL:
        return LAYER_NONE
    if not _display_is_wayland():
        return LAYER_NONE

    if not LayerShell.is_supported():
        sys.stderr.write(
            "desktop-status: compositor did not advertise layer-shell; trying init anyway…\n",
        )

    LayerShell.init_for_window(window)
    if not LayerShell.is_layer_window(window):
        sys.stderr.write(
            "desktop-status: layer-shell init failed — "
            "glass will appear centered (use Conky for top-right).\n",
        )
        return LAYER_NONE

    _configure_layer_window(window)
    LayerShell.set_layer(window, LayerShell.Layer.BOTTOM)
    return LAYER_BOTTOM_TR


def try_overlay_top_right(window: Gtk.Window) -> str:
    """Fallback: top-right on OVERLAY layer (above apps, but correct corner)."""
    if not LayerShell.is_layer_window(window):
        return LAYER_NONE
    _configure_layer_window(window)
    LayerShell.set_layer(window, LayerShell.Layer.OVERLAY)
    return LAYER_OVERLAY_TR


def init_layer_shell_fullscreen(window: Gtk.Window) -> bool:
    if not LayerShell.is_layer_window(window):
        return False
    LayerShell.set_layer(window, LayerShell.Layer.BACKGROUND)
    for edge in (
        LayerShell.Edge.TOP,
        LayerShell.Edge.BOTTOM,
        LayerShell.Edge.LEFT,
        LayerShell.Edge.RIGHT,
    ):
        LayerShell.set_anchor(window, edge, True)
        LayerShell.set_margin(window, edge, 0)
    return True


def check_layer_available() -> int:
    """Preflight: bindings and library (runtime init may still work)."""
    if not HAS_LAYER_SHELL:
        return 1
    if not _LAYER_LIB.is_file():
        return 1
    return 0


def _display_is_x11() -> bool:
    display = Gdk.Display.get_default()
    if display is None:
        return False
    name = (display.get_name() or "").lower()
    return "x11" in name or "xcb" in name


def _use_wmctrl_pin() -> bool:
    """True when launch script requests top-right via wmctrl (XWayland)."""
    if os.environ.get("DESKTOP_STATUS_USE_WMCTRL", "").strip() in ("1", "true", "yes"):
        return True
    if os.environ.get("GDK_BACKEND", "").strip().lower() == "x11":
        return True
    return _display_is_x11()


def _wmctrl_move(x: int, y: int, window: Gtk.Window) -> bool:
    """Move window using wmctrl (-i X11 id preferred, else title)."""
    if subprocess.run(["which", "wmctrl"], capture_output=True).returncode != 0:
        return False

    geom = f"0,{x},{y},-1,-1"
    window.set_title(WINDOW_TITLE)

    try:
        surface = window.get_surface()
        if surface is not None:
            from gi.repository import GdkX11  # noqa: WPS433

            if isinstance(surface, GdkX11.X11Surface):
                xid = GdkX11.X11Surface.get_xid(surface)
                r = subprocess.run(
                    ["wmctrl", "-i", "-r", str(xid), "-e", geom],
                    capture_output=True,
                    text=True,
                )
                if r.returncode == 0:
                    return True
    except (ImportError, AttributeError, TypeError):
        pass

    for target in (WINDOW_TITLE, "desktop-status", "Desktop Status"):
        r = subprocess.run(
            ["wmctrl", "-r", target, "-e", geom],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0:
            return True

    listed = subprocess.run(["wmctrl", "-l"], capture_output=True, text=True)
    if listed.returncode != 0:
        return False
    for line in listed.stdout.splitlines():
        low = line.lower()
        if WINDOW_TITLE.lower() not in low and "desktop-status" not in low:
            continue
        wid = line.split(maxsplit=2)[0]
        r = subprocess.run(
            ["wmctrl", "-i", "-r", wid, "-e", geom],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0:
            return True
    return False


def _pin_with_wmctrl(window: Gtk.Window, card: Gtk.Box) -> bool:
    """Move glass card to top-right (XWayland window via wmctrl)."""
    if not _use_wmctrl_pin():
        return False

    monitor = get_primary_monitor()
    if monitor is None:
        return False

    work = get_monitor_workarea(monitor)
    width = card.get_width()
    height = card.get_height()
    if width < 2 or height < 2:
        return False

    x = work.x + work.width - width - MARGIN_RIGHT
    y = work.y + MARGIN_TOP
    return _wmctrl_move(max(work.x, x), max(work.y, y), window)


class DesktopStatusApp(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id="local.dheeraj.DesktopStatus")
        self.win: Gtk.ApplicationWindow | None = None
        self.card: Gtk.Box | None = None
        self.fixed: Gtk.Fixed | None = None

    def do_activate(self) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        win = Gtk.ApplicationWindow(application=self)
        win.set_title(WINDOW_TITLE)
        self._layer_mode = init_layer_shell(win)

        win.add_css_class("transparent-root")
        win.set_decorated(False)
        win.set_resizable(False)
        win.set_focusable(False)

        self.card = self._build_card()
        self.fixed = Gtk.Fixed()

        win.set_child(self.card)
        self.win = win

        if self._layer_mode == LAYER_BOTTOM_TR:
            sys.stderr.write("desktop-status: glass widget — top-right (layer-shell).\n")
        elif _use_wmctrl_pin():
            self._layer_mode = LAYER_X11_PIN
            sys.stderr.write(
                "desktop-status: glass widget — pinning top-right (wmctrl).\n",
            )
        else:
            sys.stderr.write(
                "desktop-status: glass centered on Wayland "
                "(run desktop-status-launch-widget.sh for top-right).\n",
            )

        win.connect("map", self._schedule_position)
        self.card.connect("notify::width", self._on_card_resize)
        self.card.connect("notify::height", self._on_card_resize)

        win.present()
        self._schedule_position()
        if _use_wmctrl_pin():
            GLib.timeout_add(400, self._retry_pin)
            GLib.timeout_add(1200, self._retry_pin)
            GLib.timeout_add(2500, self._retry_pin)
        self.refresh()
        GLib.timeout_add_seconds(REFRESH_SEC, self._on_timer)

    def _build_card(self) -> Gtk.Box:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        card.add_css_class("glass-card")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        header.add_css_class("header-row")

        icon = Gtk.Image.new_from_icon_name("network-transmit-receive-symbolic")
        icon.set_pixel_size(28)
        icon.add_css_class("header-icon")

        title = Gtk.Label(label="Network & Service")
        title.add_css_class("title")
        title.set_halign(Gtk.Align.START)
        title.set_hexpand(True)

        header.append(icon)
        header.append(title)
        card.append(header)

        divider = Gtk.Box()
        divider.add_css_class("divider")
        card.append(divider)

        self.public_value = self._add_row(card, "Public")
        self.lan_value = self._add_row(card, "LAN")

        svc_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        svc_row.add_css_class("row")

        self.svc_icon = Gtk.Image.new_from_icon_name(pick_book_icon_name())
        self.svc_icon.set_pixel_size(20)
        self.svc_icon.add_css_class("svc-icon")

        svc_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        svc_label = Gtk.Label(label="Library")
        svc_label.add_css_class("row-label")
        svc_label.set_halign(Gtk.Align.START)
        self.status_pill = Gtk.Label(label="…")
        self.status_pill.add_css_class("status-pill")
        self.status_pill.set_halign(Gtk.Align.START)
        svc_col.append(svc_label)
        svc_col.append(self.status_pill)
        svc_row.append(self.svc_icon)
        svc_row.append(svc_col)
        card.append(svc_row)

        return card

    def _schedule_position(self, *_args) -> None:
        GLib.idle_add(self._position_card)

    def _on_card_resize(self, *_args) -> None:
        self._schedule_position()

    def _retry_pin(self) -> bool:
        if self._layer_mode not in (LAYER_NONE, LAYER_X11_PIN) or not self.win or not self.card:
            return False
        if _pin_with_wmctrl(self.win, self.card):
            self._layer_mode = LAYER_X11_PIN
            return False
        return False

    def _apply_input_region(self, x: int, y: int, width: int, height: int) -> None:
        """Click-through except on the glass card."""
        surface = self.win.get_surface() if self.win else None
        if surface is None or width < 2 or height < 2:
            return
        try:
            import cairo

            region = cairo.Region(
                cairo.RectangleInt(int(x), int(y), int(width), int(height))
            )
            surface.set_input_region(region)
        except Exception:
            pass

    def _position_card(self) -> bool:
        """GLib idle callback: return True to retry when size not ready yet."""
        if not self.win or not self.card:
            return False
        if getattr(self, "_layer_mode", LAYER_NONE) in (
            LAYER_BOTTOM_TR,
            LAYER_OVERLAY_TR,
        ):
            return False

        if _use_wmctrl_pin() or self._layer_mode == LAYER_X11_PIN:
            if _pin_with_wmctrl(self.win, self.card):
                self._layer_mode = LAYER_X11_PIN
                return False
            return True

        return False

    def _add_row(self, parent: Gtk.Box, label: str) -> Gtk.Label:
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        row.add_css_class("row")
        lbl = Gtk.Label(label=label)
        lbl.add_css_class("row-label")
        lbl.set_halign(Gtk.Align.START)
        val = Gtk.Label(label="…")
        val.add_css_class("row-value")
        val.set_halign(Gtk.Align.START)
        val.set_selectable(True)
        row.append(lbl)
        row.append(val)
        parent.append(row)
        return val

    def _on_timer(self) -> bool:
        self.refresh()
        return True

    def refresh(self) -> None:
        run_update_script()
        data = load_status()
        self.public_value.set_text(data.get("public_ip", "N/A"))
        self.lan_value.set_text(data.get("lan_ip", "N/A"))

        up = bool(data.get("service_up"))
        label = data.get("service_label", "")
        self.svc_icon.set_from_icon_name(pick_book_icon_name())
        self.svc_icon.remove_css_class("svc-icon-up")
        self.svc_icon.remove_css_class("svc-icon-down")
        self.svc_icon.add_css_class("svc-icon-up" if up else "svc-icon-down")

        self.status_pill.remove_css_class("status-up")
        self.status_pill.remove_css_class("status-down")
        if up:
            self.status_pill.set_text(f"Online · {label}")
            self.status_pill.add_css_class("status-up")
        else:
            self.status_pill.set_text("Offline")
            self.status_pill.add_css_class("status-down")

        self._schedule_position()


def main() -> int:
    if "--check-layer" in sys.argv:
        return check_layer_available()

    app = DesktopStatusApp()
    try:
        return app.run(sys.argv)
    except SystemExit as exc:
        return int(exc.code) if exc.code is not None else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/python3
"""ImageMagic's single-instance Linux desktop window."""
import json
import subprocess
import sys
import threading
from urllib.parse import urlsplit

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gdk, Gio, GLib, Gtk, WebKit2

from setup_runtime import APP, DATA, PYTHON, ready

HOME_PAGE = "/studio/desktop/sessions.html"
GALLERY_PAGE = "/studio/desktop/studio.html"


class Studio(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.sukritganesh.ImageMagic",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.window = None
        self.view = None
        self.full = False
        self.busy = False

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="ImageMagic")
        self.window.set_default_size(1120, 820)
        self.window.set_size_request(660, 480)
        self.window.set_icon_name("imagemagic")
        self.window.connect("key-press-event", self.key_press)
        self.window.connect("delete-event", lambda *_: self.busy)
        style = Gtk.CssProvider()
        style.load_from_data(b"""
            window, #header, #splash { background: #161914; color: #f4f2e9; }
            #header { padding: 10px 30px; }
            #wordmark { font-size: 19px; font-weight: bold; }
            #heading { font-size: 32px; }
            button { background: #30352c; color: #f4f2e9; border: 1px solid #454a3f; }
            #primary { background: #d4fc76; color: #161914; }
        """)
        Gtk.StyleContext.add_provider_for_screen(self.window.get_screen(), style,
                                                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.window.add(layout)
        header = Gtk.Box(spacing=10, name="header")
        logo = Gtk.Image.new_from_file(str(APP / "custom_nodes/imagemagic_studio/desktop_ui/favicon.svg"))
        logo.set_pixel_size(26)
        header.pack_start(logo, False, False, 0)
        header.pack_start(Gtk.Label(label="ImageMagic", name="wordmark"), False, False, 0)
        self.full_button = Gtk.Button(label="Full screen")
        self.full_button.connect("clicked", lambda *_: self.fullscreen(not self.full))
        header.pack_end(self.full_button, False, False, 0)
        layout.pack_start(header, False, False, 0)
        self.stack = Gtk.Stack()
        layout.pack_start(self.stack, True, True, 0)
        splash = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16, name="splash")
        splash.set_border_width(32)
        self.heading = Gtk.Label(xalign=0, name="heading")
        self.message = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.action = Gtk.Button(name="primary", halign=Gtk.Align.START)
        self.action.connect("clicked", lambda *_: self.start(not ready()))
        for widget in (self.heading, self.message, self.action):
            splash.pack_start(widget, False, False, 0)
        self.stack.add_named(splash, "startup")
        self.window.show_all()
        if ready():
            self.start(False)
        else:
            self.heading.set_text("Set up ImageMagic")
            self.message.set_text(f"Download the local inference engine and Klein 4B. Allow 35 GB at {DATA}.")
            self.action.set_label("Download and start")

    def fullscreen(self, enabled):
        self.full = enabled
        if enabled:
            self.window.fullscreen()
        else:
            self.window.unfullscreen()
        self.full_button.set_label("Exit full screen" if enabled else "Full screen")

    def key_press(self, widget, event):
        if event.keyval == Gdk.KEY_F11:
            self.fullscreen(not self.full)
            return True
        if event.keyval == Gdk.KEY_Escape and self.full:
            if not self.view:
                self.fullscreen(False)
            else:
                # Consume this key once. Otherwise WebKit can close the dialog
                # before our asynchronous query runs and also exit fullscreen.
                script = """(() => {
                    const dialog = Array.from(document.querySelectorAll('dialog[open]')).pop();
                    if (dialog) dialog.close();
                    return !!dialog;
                })()"""
                self.view.evaluate_javascript(script, -1, None, None, None, self.escape_checked)
            return True
        return False

    def escape_checked(self, view, result):
        try:
            if not view.evaluate_javascript_finish(result).to_boolean():
                self.fullscreen(False)
        except GLib.Error:
            pass

    def start(self, install):
        self.action.hide()
        self.busy = True
        self.heading.set_text("Setting up ImageMagic" if install else "Opening your studio")
        self.message.set_text("Preparing the local inference service…")
        threading.Thread(target=self.prepare, args=(install,), daemon=True).start()

    def prepare(self, install):
        try:
            if install:
                self.install_models()
            result = subprocess.run([PYTHON, APP / "launch_studio.py", "--server-only"],
                                    capture_output=True, text=True, check=True)
            port = int(result.stdout.splitlines()[-1])
            GLib.idle_add(self.open_studio, port)
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
            message = getattr(exc, "stderr", None) or str(exc)
            GLib.idle_add(self.show_error, message)

    def install_models(self, *options):
        DATA.mkdir(parents=True, exist_ok=True)
        with (DATA / "setup.log").open("a") as log, subprocess.Popen(
            [sys.executable, "-u", APP / "linux/setup_runtime.py", *options],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        ) as proc:
            for line in proc.stdout:
                log.write(line)
                log.flush()
                GLib.idle_add(self.message.set_text, line.strip()[:300])
            if proc.wait():
                raise RuntimeError(f"Setup stopped. See {DATA / 'setup.log'}.")

    def install_video(self, option):
        error = ""
        try:
            self.install_models(option)
        except (OSError, RuntimeError) as exc:
            error = str(exc)
        GLib.idle_add(self.video_setup_finished, error)

    def video_setup_finished(self, error):
        self.busy = False
        self.stack.set_visible_child(self.view)
        self.view.evaluate_javascript(f"refreshVideoModel({json.dumps(error)})", -1, None, None, None, None)

    def show_error(self, message):
        self.busy = False
        self.message.set_text(message)
        self.action.set_label("Retry")
        self.action.show()

    def open_studio(self, port):
        self.busy = False
        self.origin = f"127.0.0.1:{port}"
        self.view = WebKit2.WebView.new_with_context(WebKit2.WebContext.new_ephemeral())
        self.view.connect("decide-policy", self.navigation)
        self.view.connect("notify::title", lambda view, _: self.window.set_title(view.get_title() or "ImageMagic"))
        self.stack.add_named(self.view, "studio")
        self.view.show()
        self.stack.set_visible_child(self.view)
        self.view.load_uri(f"http://{self.origin}{HOME_PAGE}")

    def navigation(self, view, decision, kind):
        if kind == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
            decision.ignore()
            return True
        if kind == WebKit2.PolicyDecisionType.NAVIGATION_ACTION:
            action = decision.get_navigation_action()
            uri = urlsplit(action.get_request().get_uri())
            if (uri.scheme == "http" and uri.netloc == self.origin and uri.path in ("/studio/install-wan", "/studio/install-ltx")
                    and action.is_user_gesture() and not self.busy):
                decision.ignore()
                self.busy = True
                ltx = uri.path == "/studio/install-ltx"
                self.heading.set_text("Installing LTX-2.5 Distilled" if ltx else "Installing Wan 2.2 · 5B")
                self.message.set_text("Downloading and verifying video model files…")
                self.stack.set_visible_child_name("startup")
                threading.Thread(target=self.install_video, args=("--ltx-video" if ltx else "--wan-video",), daemon=True).start()
                return True
            if uri.scheme != "http" or uri.netloc != self.origin or uri.path not in (HOME_PAGE, GALLERY_PAGE):
                decision.ignore()
                return True
        return False


if __name__ == "__main__":
    sys.exit(Studio().run(sys.argv))

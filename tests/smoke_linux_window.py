"""Open the installed Linux launcher on an empty data directory."""
import sys
from pathlib import Path

# Use exactly the modules delivered by the per-user installer.
sys.path.insert(0, str(Path(sys.argv[1]).resolve().parent))
from desktop import Gio, Studio

app = Studio()
app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
app.register(None)
app.activate()
try:
    assert app.window.get_visible()
    assert app.heading.get_text() == "Set up ImageMagic"
    assert app.action.get_label() == "Download and start"
    app.full_button.clicked()
    assert app.full
    app.full_button.clicked()
    assert not app.full
finally:
    app.window.destroy()
    app.quit()

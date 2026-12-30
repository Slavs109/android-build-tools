"""Loaded by open-blender.ps1: turns Studio Live on for this Blender window only."""
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio_live

studio_live.register()
tries = 0


def show_tab():
    """Bring the Studio tab forward. Blender only accepts this once the sidebar has been drawn."""
    global tries
    tries += 1
    v = studio_live.view()
    if v:
        v[1].spaces.active.show_region_ui = True
        side = next(r for r in v[1].regions if r.type == "UI")
        try:
            side.active_panel_category = "Studio"
            v[1].tag_redraw()
            if side.active_panel_category == "Studio":
                return None
        except (AttributeError, TypeError):
            pass
    return 0.5 if tries < 20 else None


bpy.app.timers.register(show_tab, first_interval=1.0)

"""Export the visible models of the open project as one GLB, without freezing Blender."""
PROJECT = None      # stay in the current project


def run(live, tk):
    objects = tk.game_objects()
    if not objects:
        raise live.Refused("Nothing to export.")
    yield "Exporting game-ready GLB"
    return (yield from tk.export_apart(objects, live.folder("exports") / f"{live.S.project}.glb"))

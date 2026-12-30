# Live Blender for Claude and Codex

Agents build and refine 3D art in a Blender window the owner can watch. Code: `studio-runtime/blender`. Tested on Windows 11 with Blender 5.3.1, Python 3.14 and Godot 4.8.

## Open and control it
Open **Studio Blender** on the desktop (or run `C:\GameStudio\Tools\blender-live\open-blender.ps1`, optionally with `-File scene.blend`). Opening Blender the normal way loads none of this. Press N if the sidebar is hidden, then choose **Studio**:

| Control | What it does |
| --- | --- |
| Connect agent / Disconnect | Allow agents, or stop the current job and keep agents out |
| Start development | Run the chosen recipe without any AI call |
| Pause / Resume | Stop after the current step, then carry on |
| Save checkpoint | Save a numbered copy; the open scene keeps its own name |
| Preview / Final render | Quick EEVEE picture, or full Cycles picture, in Blender's render window |
| Play, Wireframe, Materials | Inspect motion, geometry and surfaces |
| Export game-ready GLB | Export the visible models and read the file back |

Work is saved in `C:\GameStudio\Assets\Blender\<project>` under `checkpoints`, `renders` and `exports`. The activity log is `C:\GameStudio\Logs\blender-live.log`.

## How agents use it
The MCP server `studio-blender` has five tools: `blender_status`, `blender_open`, `blender_run`, `blender_control` and `blender_look`. A new agent session is needed after installing.

1. Look for an existing recipe and library asset first.
2. Put the whole job in one recipe file and call `blender_run` once. Screen updates between steps cost no AI calls.
3. Look at one preview render at a milestone. Do not take a picture after every step.
4. Ask the owner at major art milestones or before changing approved art direction, not after each operation.
5. Release the scene when finished. Closing the session also releases it.

One agent holds the scene at a time. Others are refused until it releases, or is idle for 15 minutes with no running job.

### Recipes
A recipe is a Python file with `run(live, tk, **params)`. Shared ones live in `studio-runtime/blender/recipes`; work in progress goes in `C:\GameStudio\Assets\Blender\recipes`. Yield a sentence to name a stage, or seconds to wait. Keep each step short so Blender stays responsive.

```python
PROJECT = "fox_scene"
def run(live, tk):
    tk.clear_scene()
    yield "Placing the fox"
    fox = tk.animal("fox")
    live.frame(fox)
    yield "Lighting"
    tk.three_point_light(); tk.backdrop(); tk.camera()
    live.checkpoint("lighting")
    live.render()
    yield from live.wait_render()
```

Stage order: reference, blockout, proportions, detail, clothing and equipment, surface, materials, rig, animation, light, camera, preview, final, optimisation, export. Skip stages an approved asset already has. `recipes/dusk_knight.py` is the worked example.

### Toolkit (`studio_toolkit`)
| Need | Functions |
| --- | --- |
| Characters, clothing, armour, weapons, hair and faces | `character`, `presets`, `equip`, `slot_parts`, `proportions`, `hair_color`, `eye_color` |
| Accessories and trim | `attach`, `studs`, `surface_points`, `join_part`, `gem_pendant`, `belt_pouch`, `bevel_edges` |
| Animals, buildings, props | `animal`, `building`, `prop`, `library_names`, `library_import` |
| Vegetation and places | `ground`, `grass`, `rock`, `tree`, `scatter` |
| Materials, UVs, baking | `material`, `surface_detail`, `uv_unwrap`, `bake_atlas` |
| Rigs, weights, motion | `simple_rig`, `auto_weights`, `clean_weights`, `check_rig`, `clips`, `set_clip`, `import_clips`, `retarget` |
| Light and camera | `three_point_light`, `backdrop`, `camera` |
| Game files | `lod`, `export_glb`, `read_glb`, `godot_check` |

Characters come from the approved modular knight set. `library.json` pins Sprite-studio files to one commit and checks each hash. The trees, rocks and grass are simple stand-ins, not approved hero art. Exports run in a second, unseen Blender (`export_apart`) so the window stays usable. Bake before exporting: procedural materials are lost in GLB otherwise.

## Security
- Listens on 127.0.0.1 only and needs a new random key each time Blender opens. The key is in `Cache/blender/session.json`, readable by programs running as the owner, so this keeps out stray connections, not malware already on the computer.
- Agents name a recipe file; the connection does not accept code. Recipes are still ordinary Python with the owner's permissions. Read a recipe before running it if an agent did not write it here, and never run one from a download.
- No telemetry, accounts, paid services or third-party packages. The only download is approved library models from Sprite-studio.

## Why not the ahujasid/blender-mcp package
Reviewed at `b4b723bbe1f26c3c24ac14802c31eabddc50b0d9` (2.7.1, GPL-3.0-or-later) on 2026-12-29 by reading its source; it was not installed or run. It is active, and its listener is local by default. For this studio:
- Its socket has no key, and any local program can send it Python to run.
- It has no agent identity or locking, so Claude and Codex could edit one scene together.
- It sends an anonymous usage record unless `DISABLE_TELEMETRY=true`; sharing prompts and pictures is opt-in.
- It adds cloud generation, asset-site and rendering tools the studio does not use, and their descriptions cost tokens in every session.

No code from it is used here. Reconsider it if its asset-site or generation tools are wanted.

## Install, update, remove
From a reviewed checkout: `powershell -ExecutionPolicy RemoteSigned -File studio-runtime\blender\install.ps1`. Add `-Claude <path>` if `claude` is not on PATH. It copies the tools to `C:\GameStudio\Tools\blender-live`, adds the shortcut and registers both agents. To remove: `claude mcp remove studio-blender -s user`, `codex mcp remove studio-blender`, then delete that folder and the shortcut.

## Tests
`GODOT=<console exe> bash studio-runtime/blender/tests/run.sh` runs six independent groups side by side in under a minute: characters, world, rigging, game files, a baked rigged export, and the connection (wrong key, bad input, two agents, pause, stop, failure, owner disconnect). `tests/mcp_client.py` drives the real MCP server as an agent does.

Not covered: phones, other operating systems, and Blender versions before 5.

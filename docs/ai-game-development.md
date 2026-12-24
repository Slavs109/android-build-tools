# AI-assisted game production

Apply alongside the Android release gates, free-game-tools guide, GAME_DESIGN template and GAME_ASSETS manifest.

## Production workflow
1. Define a small playable scope, acceptance criteria, target device, controls, progression and offline requirements. Maintain a game design document and art bible (palette, silhouettes, scale, lighting, animation and UI references).
2. Build a playable vertical slice with representative production-quality art and feedback before scaling content. Placeholder geometry is not final art.
3. Prefer Godot 4 for native Android, Phaser for browser-first 2D, Three.js for browser-first 3D; evaluate Unity, Unreal or GDevelop only when justified.
4. Use Claude Code, Codex, Cursor or OpenCode as available. Use independent agent review for difficult bugs; never claim a second agent ran unless it did. Ollama is an optional local backend.
5. Evaluate Godot MCP and Blender MCP for editor inspection and asset creation; pin reviewed implementations, restrict permissions, verify connectivity, and use CLI/headless alternatives when unavailable. Never expose credentials or require a paid provider.
6. Use real licensed asset packs or custom art. Prefer Blender, Pixelorama and ComfyUI locally; PixelLab and Meshy are optional credit-based services. Track source, author, license, attribution, modifications and redistribution rights for every asset. Maintain reusable approved assets, not unreviewed downloads.
7. Implement animation states, transitions, particles, audio feedback, readable UI and responsive touch controls. Review actual screenshots at target resolution and animation playback/audio, not just source files.
8. Use GUT (https://github.com/bitwes/Gut) or equivalent for Godot logic tests; exercise gameplay loops, win/loss, pause/resume, progression, saves, invalid inputs, touch controls and offline startup. Run headless import and tests, then rendered gameplay and Android emulator checks. Capture evidence and profile frame time, memory, loading and APK size. Real-device limitations must be disclosed.
9. Fix failed gates and retest. Follow existing signed APK, checksum, security, regression and GitHub release requirements. Do not publish an unverified build.

## Resource candidates
- Engines: https://godotengine.org/ ; https://phaser.io/ ; https://threejs.org/ ; https://gdevelop.io/
- Coding: https://claude.com/product/claude-code ; https://openai.com/codex/ ; https://cursor.com/ ; https://opencode.ai/ ; https://ollama.com/
- Art: https://www.blender.org/ ; https://github.com/Orama-Interactive/Pixelorama ; https://github.com/Comfy-Org/ComfyUI ; https://www.pixellab.ai/ ; https://www.meshy.ai/
- Assets: https://kenney.nl/assets ; https://quaternius.com/ ; https://poly.pizza/ ; https://opengameart.org/ ; https://www.mixamo.com/ ; https://itch.io/game-assets/free ; https://freesound.org/
- Discovery: https://godotengine.org/asset-library/asset ; https://github.com/SubmitGame/awesome-ai-game-dev-tools

These are candidates, not installed or approved dependencies. Verify current availability, terms, compatibility and individual asset licenses before use. Prefer free tools and no mandatory subscriptions. Keep MCP and AI tooling development-only unless explicitly required by the game.


## Free-first policy (required)
Use zero-additional-cost tooling by default. Prefer open-source local tools; free account-based services are fallback options only when their terms, quotas and commercial-use rights fit. Do not activate trials, paid APIs, subscriptions or purchases without explicit approval. Existing authorized coding agents may be used within existing access. Do not install every candidate: select only relevant, compatible dependencies.

## Expanded free resource candidates
- Art and animation: Krita https://krita.org/ ; Krita AI Diffusion https://github.com/Acly/krita-ai-diffusion ; Blockbench https://www.blockbench.net/ ; LibreSprite https://libresprite.github.io/ ; Piskel https://www.piskelapp.com/ ; Inkscape https://inkscape.org/ ; SAM 2 https://github.com/facebookresearch/sam2
- Maps and materials: LDtk https://ldtk.io/ ; Tiled https://www.mapeditor.org/ ; Material Maker https://www.materialmaker.org/ ; Terrain3D https://github.com/TokisanGames/Terrain3D
- Visual effects and references: https://godotshaders.com/ ; https://polyhaven.com/ ; https://ambientcg.com/ ; https://lospec.com/ ; https://game-icons.net/ ; https://www.gameuidatabase.com/ ; https://interfaceingame.com/
- Gameplay: LimboAI https://github.com/limbonaut/limboai ; Dialogue Manager https://github.com/nathanhoad/godot_dialogue_manager ; Yarn Spinner https://yarnspinner.dev/ ; GLoot https://github.com/peter-kish/gloot ; Stockfish https://stockfishchess.org/ ; Nakama https://heroiclabs.com/nakama/ (self-hosted only when needed); use built-in Godot Jolt where supported.
- Audio: ChipTone https://sfbgames.itch.io/chiptone ; LMMS https://lmms.io/ ; Audacity https://www.audacityteam.org/ ; Bfxr https://www.bfxr.net/ ; BeepBox https://www.beepbox.co/ ; AudioCraft https://github.com/facebookresearch/audiocraft (verify model license; exclude noncommercial weights for commercial releases).
- Discovery: https://github.com/Calinou/awesome-gamedev ; https://github.com/godotengine/awesome-godot ; https://kaylousberg.com/game-assets ; https://github.com/GameDev-Toolkit/awesome-GameDev-tool
- Optional free account service: Mixamo for humanoid rigging and animation; verify terms and avoid redistributing raw assets.

## Reusable production pipeline
Maintain versioned reusable components for input, save/load, menus, combat, inventory, enemy AI, audio, particles and progression when actually implemented and tested. Use reference-based art generation, consistent palettes and animation states. Automate asset import, atlas packing, texture compression and license manifest validation. Capture rendered screenshots and review against the art bible; iterate on visible defects. Use seeded procedural generation and simulated gameplay tests for reproducibility. Profile on target Android hardware or emulator and disclose gaps. Prefer CC0 assets, otherwise record attribution and comply with applicable license obligations. Never treat a resource listing as proof of licensing or installation.

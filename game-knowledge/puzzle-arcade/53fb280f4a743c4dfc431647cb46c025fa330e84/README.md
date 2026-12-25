# Puzzle Arcade premium preview

The immutable application revision in source.json is canonical. Use the linked project files together. The UI depends on the application DOM, profile schema and Android bridge. References keep the code, verification fixtures, game-specific assets and Sound usage terms together without forking ownership or maintaining divergent copies.

## Integration
Load arcade/puzzles/moments.js after the board container exists. Use PuzzleMoments.pop(tile, index, wrong) on changed tiles. The bounded replay view accepts visible snapshots only. See tests/browser/moments.cjs for all 18 routes. arcade/feedback.js loads relative Vorbis files, observes reduced motion and writes the calm class for slow rendering. See tests/browser/feedback.cjs and pacing.cjs. The Java session adapter shares the LAN handshake with bonded RFCOMM devices. Never enable scanning or persist addresses for this flow.

## Verification
Run node --test tests/*.test.cjs from the application root. Serve app/src/main/assets over loopback and set TEST_ORIGIN to its URL with trailing slash, ARCADE_URL without trailing slash, TOWN_URL to arcade/town/index.html and CHROMIUM_PATH to a compatible local browser. Run the scripts under tests/browser individually. The paired UI test simulates the native bridge. Physical pairing, upgrade certificate and device frame pacing remain separate gates.

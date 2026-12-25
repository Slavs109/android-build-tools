# Bringing a generated sprite sheet into a game
From the medieval paper-craft pack: tools in [Sprite-studio](https://github.com/Slavs109/sprite-studio/tree/c438e5e1acbfa10c235eb5560750357da13ca15f/tools/medieval_paper_craft), used in [Tiny Kingdom](https://github.com/Slavs109/tiny-kingdom/tree/0913d4fee2caee42c148baf75a6a6025ae0d0019) commit `0913d4fee2caee42c148baf75a6a6025ae0d0019`.

- Generated "transparent" sheets often have the checkerboard painted in. Flood from the border, look at every enclosed gap magnified (a threshold cannot tell a gap from a white highlight), and un-mix edge pixels from white.
- Grid crops cut off neighbors. Take connected shapes instead.
- Test the result against the original sheet with code that shares nothing with the cutter: solid pixels must be identical, and every dark pixel must belong to exactly one drawing. Put a faulty file in once to see the tests fail.
- One drawing can give idle, walk and strike clips by bending and turning pieces, if what was behind a turned weapon is filled in. It does not replace painted frames.
- Whole sheets cost 7.5 MB of graphics memory each. Trim and pack the frames, and load a sheet only when its figure appears.
- Add a new art style behind a switch first, and compare every picture of the old loader with the new one while the switch is off.

## Many different townspeople from one pack
From [Tiny Kingdom](https://github.com/Slavs109/tiny-kingdom/tree/6b9c63e5c9e88c5939b60387af3c497ed48fa395) commit `6b9c63e5c9e88c5939b60387af3c497ed48fa395`: `tools/godot-art/citizens.py` (canonical there, project-owned) and `godot/tests/citizens.gd`. Checked on Linux with Godot 4.5.1.
- Twelve figures give several hundred different people: cut into head, body, arms and boots, swap heads of the same style, and recolor skin, hair, scarves and clothes by the ratio of a pixel to the median of its area, which keeps the painter's shading.
- Do not mix hands. Figures from an older painted cast looked wrong beside the pack although both have black outlines.
- Arms half hidden in a painting cannot be raised. Draw that arm whole, with the outline as thick as in the original.
- Never tell kinds of parts apart by the length of an array. It drew six small sleeves in place of one, and no test looked at which part of a sheet is read. Compare the drawn texture rectangle with the table.

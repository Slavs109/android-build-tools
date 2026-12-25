# Bringing a generated sprite sheet into a game
From the medieval paper-craft pack: tools in [Sprite-studio](https://github.com/Slavs109/sprite-studio/tree/d47f3ba64cb0154f13019143be96f30b9fd72ec9/tools/medieval_paper_craft), used in [Tiny Kingdom](https://github.com/Slavs109/tiny-kingdom/tree/73570b2d7e84482decf5e5c7ba927c605cd382b4) commit `73570b2d7e84482decf5e5c7ba927c605cd382b4`.

- Generated "transparent" sheets often have the checkerboard painted in. Flood from the border, look at every enclosed gap magnified (a threshold cannot tell a gap from a white highlight), and un-mix edge pixels from white.
- Grid crops cut off neighbors. Take connected shapes instead.
- Test the result against the original sheet with code that shares nothing with the cutter: solid pixels must be identical, and every dark pixel must belong to exactly one drawing. Put a faulty file in once to see the tests fail.
- One drawing can give idle, walk and strike clips by bending and turning pieces, if what was behind a turned weapon is filled in. It does not replace painted frames.
- Whole sheets cost 7.5 MB of graphics memory each. Trim and pack the frames, and load a sheet only when its figure appears.
- Add a new art style behind a switch first, and compare every picture of the old loader with the new one while the switch is off.

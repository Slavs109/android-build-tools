#!/usr/bin/env python3
"""Give Godot's prebuilt Android template a dark launch background.

The prebuilt template points Android 12+'s launch background at an image, but
Android accepts only a colour there and falls back to white. This rewrites that
one value (and the older-Android default) to the boot splash colour, in place.
Nothing else in the template changes. Safe to run more than once.

    patch_android_splash.py '#0F1E20' android_debug.apk [android_release.apk ...]
"""
import os
import struct
import sys
import tempfile
import zipfile

PLATFORM_BACKGROUND = 0x0101062C  # android:windowSplashScreenBackground
TYPE_COLOR = 0x1C
TYPE_REFERENCE = 0x01
TYPE_ATTRIBUTE = 0x02


def strings(data, at):
    _, header, _, count, _, flags, start, _ = struct.unpack_from("<HHIIIIII", data, at)
    result = []
    for i in range(count):
        p = at + start + struct.unpack_from("<I", data, at + header + 4 * i)[0]
        if flags & 0x100:  # UTF-8
            p += 2 if data[p] & 0x80 else 1
            size = data[p]
            p += 1
            if size & 0x80:
                size = (size & 0x7F) << 8 | data[p]
                p += 1
            result.append(data[p:p + size].decode("utf-8", "replace"))
        else:
            size = struct.unpack_from("<H", data, p)[0]
            result.append(data[p + 2:p + 2 + size * 2].decode("utf-16-le", "replace"))
    return result


def patch_table(table, color):
    """Return (patched bytes, number of background values now set)."""
    data = bytearray(table)
    at = struct.unpack_from("<H", data, 2)[0]
    at += struct.unpack_from("<I", data, at + 4)[0]  # global string pool
    if struct.unpack_from("<H", data, at)[0] != 0x0200:
        raise ValueError("no resource package")
    package_header, package_size = struct.unpack_from("<HI", data, at + 2)
    package_id = struct.unpack_from("<I", data, at + 8)[0]
    type_pool = at + struct.unpack_from("<I", data, at + 268)[0]
    key_pool = at + struct.unpack_from("<I", data, at + 276)[0]
    types, keys = strings(data, type_pool), strings(data, key_pool)
    chunks = []
    p = at + package_header
    while p < at + package_size:
        kind, _, size = struct.unpack_from("<HHI", data, p)
        if kind == 0x0201:
            chunks.append(p)
        p += size

    def entries(chunk):
        header = struct.unpack_from("<H", data, chunk + 2)[0]
        flags = data[chunk + 9]
        count, start = struct.unpack_from("<II", data, chunk + 12)
        if flags:
            raise ValueError("sparse resource table is not supported")
        for i in range(count):
            offset = struct.unpack_from("<I", data, chunk + header + 4 * i)[0]
            if offset != 0xFFFFFFFF:
                yield i, chunk + start + offset

    compat = None
    for chunk in chunks:
        if types[data[chunk + 8] - 1] == "attr":
            for i, entry in entries(chunk):
                if keys[struct.unpack_from("<I", data, entry + 4)[0]] == "windowSplashScreenBackground":
                    compat = package_id << 24 | data[chunk + 8] << 16 | i
    if compat is None:
        raise ValueError("splash background attribute not found")
    changed = 0
    for chunk in chunks:
        if types[data[chunk + 8] - 1] != "style":
            continue
        for _, entry in entries(chunk):
            size, flags = struct.unpack_from("<HH", data, entry)
            if not flags & 1:
                continue
            for n in range(struct.unpack_from("<I", data, entry + 12)[0]):
                item = entry + size + n * 12
                name = struct.unpack_from("<I", data, item)[0]
                if name not in (PLATFORM_BACKGROUND, compat):
                    continue
                old_type, old = data[item + 7], struct.unpack_from("<I", data, item + 8)[0]
                if old_type == TYPE_ATTRIBUTE and old == compat:
                    continue  # platform value that already follows the patched one
                if old_type not in (TYPE_REFERENCE, TYPE_ATTRIBUTE, TYPE_COLOR):
                    raise ValueError("unexpected splash background type %#x" % old_type)
                data[item + 7] = TYPE_COLOR
                struct.pack_into("<I", data, item + 8, color)
                changed += 1
    if not changed:
        raise ValueError("no splash background value found")
    return bytes(data), changed


def patch_apk(path, color):
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)))
    os.close(handle)
    try:
        with zipfile.ZipFile(path) as source, zipfile.ZipFile(temporary, "w") as target:
            changed = 0
            for info in source.infolist():
                content = source.read(info)
                if info.filename == "resources.arsc":
                    content, changed = patch_table(content, color)
                target.writestr(info, content, compress_type=info.compress_type)
        if not changed:
            raise ValueError("resources.arsc missing")
        os.chmod(temporary, os.stat(path).st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    print("%s: %d launch background values set to #%08X" % (path, changed, color))


if __name__ == "__main__":
    if len(sys.argv) < 3 or len(sys.argv[1]) != 7 or sys.argv[1][0] != "#":
        sys.exit(__doc__)
    launch_color = 0xFF000000 | int(sys.argv[1][1:], 16)
    for template in sys.argv[2:]:
        patch_apk(template, launch_color)

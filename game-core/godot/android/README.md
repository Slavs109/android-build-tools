# Godot Android launch background

Godot's prebuilt Android template starts with a white screen: it points the Android 12+ launch background at an image, and
Android accepts only a colour there. `patch_android_splash.py` sets that value, and the older-Android default, to one colour.
Use the colour of `application/boot_splash/bg_color`. No Gradle build is needed.

    python3 patch_android_splash.py '#0F1E20' <templates>/android_debug.apk <templates>/android_release.apk

Run it on the installed export templates before exporting. It changes nothing else and can be run again.
Checked with Godot 4.8 stable templates. Seen running on an Android 11 emulator in Hollowmere RC5; Android 12 and later was checked only in the package.

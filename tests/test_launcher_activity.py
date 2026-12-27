"""The emulator check must find the launcher of an APK whether it is an activity or an activity-alias."""
import pathlib
import re
import subprocess
import unittest

WORKFLOW = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows/android-apk.yml"
ALIAS = '''  E: application (line=22)
    E: activity (line=37)
      A: android:name(0x01010003)="com.example.Main" (Raw: "com.example.Main")
    E: activity-alias (line=49)
      A: android:name(0x01010003)="com.example.Launcher" (Raw: "com.example.Launcher")
      A: android:targetActivity(0x01010202)="com.example.Main" (Raw: "com.example.Main")
        E: intent-filter (line=53)
          E: category (line=57)
            A: android:name(0x01010003)="android.intent.category.LAUNCHER" (Raw: "android.intent.category.LAUNCHER")
'''


class LauncherTest(unittest.TestCase):
    def find(self, tree):
        script = re.search(r"AndroidManifest\.xml \| (awk .*)\)\"$", WORKFLOW.read_text(), re.M).group(1)
        return subprocess.run(["bash", "-c", script], input=tree, capture_output=True, text=True, check=True).stdout.strip()

    def test_alias(self):
        self.assertEqual(self.find(ALIAS), "com.example.Launcher")

    def test_activity(self):
        self.assertEqual(self.find(ALIAS.replace("activity-alias", "activity")), "com.example.Launcher")

    def test_none(self):
        self.assertEqual(self.find(ALIAS.replace("category.LAUNCHER", "category.DEFAULT")), "")


if __name__ == "__main__":
    unittest.main()

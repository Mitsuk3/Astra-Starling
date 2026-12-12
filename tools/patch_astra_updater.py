"""Apply the Astra release updater to the pinned Starling Android sources."""
import sys, shutil, re
from pathlib import Path
root = Path(sys.argv[1])
version = int(sys.argv[2])
assert 16 < version < 1000000000
here = Path(__file__).resolve().parent
java = root / "packaging/android/java/io/github/juanluci/starling"
def replace(path, old, new):
    s=path.read_text()
    if s.count(old)!=1: raise ValueError(f"Unexpected upstream: {path}: {old}")
    path.write_text(s.replace(old,new,1))
for name in ("AstraUpdateJob.java","AstraUpdateActivity.java"):
    shutil.copyfile(here / "astra_android" / name, java / name)
replace(java/"StarlingActivity.java", "        displayPreferences = new DisplayPreferences(this);", "        displayPreferences = new DisplayPreferences(this);\n        getWindow().getDecorView().postDelayed(() -> AstraUpdateJob.schedule(this), 1500);\n        new Thread(() -> AstraUpdateJob.check(getApplicationContext()), \"astra-startup-update\").start();")
manifest=root/"packaging/android/AndroidManifest.xml"
replace(manifest,"        <service\n            android:name=\"io.github.juanluci.starling.WorkService\"", """        <service android:name="io.github.juanluci.starling.AstraUpdateJob"
            android:exported="true" android:permission="android.permission.BIND_JOB_SERVICE" />
        <activity android:name="io.github.juanluci.starling.AstraUpdateActivity"
            android:exported="false" android:theme="@style/Starling.Game" />
        <service
            android:name="io.github.juanluci.starling.WorkService\"""")
replace(root/"packaging/android/build_apk.py","VERSION_CODE = 16",f"VERSION_CODE = {version}")

[app]

title = Panther TG
package.name = panthertg
package.domain = org.panther

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json
source.exclude_dirs = tests,bin,.github,__pycache__

version = 1.0

requirements = python3,kivy==2.3.0,kivymd==1.2.0,pillow,telethon,pyaes,rsa,pyasn1,sqlite3,certifi

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE

android.api = 34
android.minapi = 24
android.ndk_api = 24
# Pin kiya hua: warna buildozer newest build-tools (rc version) lene ki
# koshish karta hai aur sdkmanager fail ho jata hai.
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = False

# Release ke liye: buildozer android release
android.release_artifact = aab
android.debug_artifact = apk

p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 0

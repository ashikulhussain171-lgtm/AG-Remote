[app]

title = Panther TG
package.name = panthertg
package.domain = org.panther

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json
source.exclude_dirs = tests,bin,.github,__pycache__

version = 1.0

requirements = python3,kivy==2.3.0,kivymd==1.2.0,pillow,telethon,pyaes,rsa,pyasn1,sqlite3,certifi,plyer,android

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,READ_EXTERNAL_STORAGE,READ_MEDIA_IMAGES

android.api = 33
android.minapi = 24
android.ndk_api = 24
android.accept_sdk_license = True
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = False

# Release ke liye: buildozer android release
android.release_artifact = aab
android.debug_artifact = apk

# Stable p4a release: yeh Python 3.11 build karta hai. master Python 3.14
# build karta hai jisme Kivy 2.3.0 ka generated C compile nahi hota.
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 0

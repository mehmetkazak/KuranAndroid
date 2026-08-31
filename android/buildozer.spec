[app]

# App info
title = AcikKuran
package.name = acikkuran
package.domain = com.acikkuran

# Source: parent directory contains app/, tools/, data/, run_web.py
source.dir = ..
source.include_exts = py,png,jpg,kv,atlas,html,css,js,sql,json
source.include_patterns = app/*,data/*.db,data/*.sql,tools/*,run_web.py

version = 1.0.0
requirements = python3,flask,requests,sqlite3

# Android permissions
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE
android.api = 31
android.minapi = 24
android.ndk = 25b
android.sdk = 33
android.accept_sdk_license = True
android.arch = arm64-v8a
android.release_artifact = apk

# Build settings
fullscreen = 1
orientation = portrait

# P4A bootstrap
p4a.branch = develop
p4a.bootstrap = sdl2

# Log level
log_level = 2

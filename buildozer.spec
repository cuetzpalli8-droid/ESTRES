[app]
title = Estres
package.name = estres
package.domain = org.hmn
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,html
version = 0.1
requirements = python3==3.10.12,hostpython3==3.10.12,pygame,pyjnius
orientation = portrait
fullscreen = 1

android.permissions = VIBRATE
android.api = 33
android.build_tools_version = 33.0.2
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 1

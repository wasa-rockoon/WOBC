# PlatformIO pre-script for env:GSDongle.
# WOBC's library/common.h includes <FreeRTOS.h> (flat). The ESP32-S3 Arduino SDK flags expose that directory,
# but the ESP32-C3 SDK flags do not. Add it here instead of modifying the shared library.
import os

Import("env")  # noqa: F821  (provided by PlatformIO/SCons)

fw = env.PioPlatform().get_package_dir("framework-arduinoespressif32")  # noqa: F821
inc = os.path.join(fw, "tools", "sdk", "esp32c3", "include", "freertos", "include", "freertos")
if os.path.isdir(inc):
    env.Append(CPPPATH=[inc])  # noqa: F821
else:
    print("GSDongle: FreeRTOS include dir not found:", inc)

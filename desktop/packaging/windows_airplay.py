"""Collect a standalone UxPlay process and its GStreamer runtime on Windows."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pefile

prefix = Path(sys.argv[1])
output = Path("dist/TouchBridge/AirPlay").resolve()
plugins = output / "plugins"
plugins.mkdir(parents=True, exist_ok=True)
libraries = {p.name.lower(): p for p in (prefix / "bin").glob("*.dll")}
pending = [output / "uxplay.exe"]
for tool in ["gst-inspect-1.0.exe", "gst-launch-1.0.exe"]:
    pending.append(Path(shutil.copy2(prefix / "bin" / tool, output)))
for plugin in (prefix / "lib/gstreamer-1.0").glob("*.dll"):
    if plugin.stem.removeprefix("lib").removeprefix("gst") in {
        "app",
        "libav",
        "autodetect",
        "playback",
        "videoparsersbad",
        "videoconvertscale",
        "wasapi",
        "wasapi2",
        "directsound",
        "d3d11",
        "videofilter",
        "volume",
        "level",
        "coreelements",
        "typefindfunctions",
        "audioconvert",
        "audioresample",
        "audioparsers",
        "jpeg",
        "videorate",
        "audiotestsrc",
        "videotestsrc",
        "audiofx",
        "audiomixer",
    }:
        pending.append(Path(shutil.copy2(plugin, plugins)))
if not any(plugins.glob("*gstd3d11.dll")) or not any(plugins.glob("*gstwasapi*.dll")):
    raise RuntimeError("Windows video or audio sink missing")
while pending:
    path = pending.pop()
    with pefile.PE(str(path), fast_load=True) as pe:
        pe.parse_data_directories(directories=[1, 13])
        for table in ["DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"]:
            for entry in getattr(pe, table, []):
                dll = libraries.pop(entry.dll.decode("ascii").lower(), None)
                if dll:
                    pending.append(Path(shutil.copy2(dll, output)))

# No MSYS2, user plugins or system-wide GStreamer in the test environment.
env = dict(
    os.environ,
    PATH=str(output) + ";" + os.environ["SystemRoot"] + r"\System32",
    GST_PLUGIN_SYSTEM_PATH_1_0=str(plugins),
    GST_PLUGIN_PATH_1_0="",
    GST_REGISTRY_FORK="no",
    GST_REGISTRY=str(output / "test-cache.bin"),
)


def run(tool, *args):
    subprocess.run(
        [str(output / tool), *args],
        env=env,
        cwd=output,
        stdout=subprocess.DEVNULL,
        check=True,
        timeout=45,
    )


run("uxplay.exe", "-h")
for feature in (
    "h264parse",
    "avdec_h264",
    "avdec_aac",
    "autoaudiosink",
    "decodebin",
    "appsrc",
    "volume",
    "level",
    "audioconvert",
    "audioresample",
    "videoconvert",
):
    run("gst-inspect-1.0.exe", feature)
run("gst-launch-1.0.exe", "videotestsrc", "num-buffers=3", "!", "videoconvert", "!", "fakesink")
run("gst-launch-1.0.exe", "audiotestsrc", "num-buffers=3", "!", "level", "!", "fakesink")
(output / "test-cache.bin").unlink(missing_ok=True)
shutil.copytree(prefix / "share/licenses", output / "licenses", dirs_exist_ok=True)

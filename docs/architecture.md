# How TouchBridge works

Android discovers nearby computers and lists paired computers. The native Android activity handles permissions, pairing, and a Bluetooth Classic serial socket. Flutter talks to it over a platform channel. A reader and writer run away from the main UI thread. Android uses Bluetooth by default. Wi-Fi mouse is shared between Android and iPhone.

Flutter receives raw touch coordinates. The gesture engine measures how far the center of the fingers moves and how much their separation changes. This distinguishes scrolling from pinching. The bridge combines small relative movements and sends them before button transitions.

The desktop window and Bluetooth tasks share one Qt event loop via qasync. On Linux, BlueZ passes an open socket through D-Bus. On Windows and macOS, Qt Bluetooth supplies it. The desktop checks pairing and asks for approval. Only then does it open the local input controller.

The shared decoder checks the frame size, exact fields, sequence, recent challenge and rate. Linux writes relative events to virtual devices via uinput. Windows and macOS use pynput. A broken stream releases held buttons, and a new connection starts with a fresh controller.

See [connection details](networking.md), [gestures](gestures.md) and [hardware checks](device-checklist.md).

## Screen sharing

The phone looks for desktop receivers on the private network. Android asks for capture consent on every session. A foreground service sends the chosen app or screen from MediaProjection to a MediaCodec input surface. H.264 output is capped at a target of 60 frames per second for capable hardware encoders or 30 otherwise with a 1280 by 720 bounding box, rotated for portrait. Optional Android playback capture provides mono 48 kHz PCM audio.

The desktop uses PyAV to decode on a worker thread. Qt draws only the latest completed image. A bounded audio queue feeds PortAudio. Each decoded video packet returns a receipt. The phone allows three outstanding video frames. If it gets behind, it waits for a new keyframe before sending more video. Orientation changes reuse the virtual display with a resized encoder surface. See [connection details](networking.md).

Checks for GitHub releases run separately from local input and sharing. The user must choose to download. The apps compare the download against GitHub's SHA-256 digest before opening a system installer or archive utility.

# How TouchBridge works

Android discovers nearby computers and lists paired computers. The native Android activity handles permissions, pairing, and a Bluetooth Classic serial socket. Flutter talks to it over a platform channel. A reader and writer run away from the main UI thread. There is no IP listener or external service.

Flutter receives raw touch coordinates. The gesture engine measures how far the center of the fingers moves and how much their separation changes. This distinguishes scrolling from pinching. The bridge combines small relative movements and sends them before button transitions.

The desktop window and Bluetooth tasks share one Qt event loop via qasync. On Linux, BlueZ passes an open socket through D-Bus. On Windows and macOS, Qt Bluetooth supplies it. The desktop checks pairing and asks for approval. Only then does it open the local input controller.

The shared decoder checks the frame size, exact fields, sequence, recent challenge and rate. Linux writes relative events to virtual devices via uinput. Windows and macOS use pynput. A broken stream releases held buttons, and a new connection starts with a fresh controller.

See [connection details](networking.md), [gestures](gestures.md) and [hardware checks](device-checklist.md).

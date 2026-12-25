# Bluetooth connection

The receiver advertises a Bluetooth Classic RFCOMM service. Android looks up its channel by UUID. Discovery uses nearby device names and paired devices. A computer may be visible even when the app is closed. The OS stores the pairing. The app still requests desktop approval for each connection.

Ubuntu requests two minutes of visibility and restores the flags it changed on timeout, connection or normal shutdown. On other platforms, open Bluetooth settings for first pairing. A previously paired phone can connect while the computer is hidden if TouchBridge is open.

The phone remembers the last successful computer. It can retry after a dropped active link. Leaving the trackpad closes the active socket. Closing the desktop window stops the receiver. See the [wire format](../shared/protocol/v1.md).

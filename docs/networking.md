# Bluetooth connection

The receiver advertises a Bluetooth Classic RFCOMM service. Android looks up its channel by UUID. Discovery uses nearby device names and paired devices. A computer may be visible even when the app is closed. The OS stores the pairing. The app still requests desktop approval for each connection.

Ubuntu requests two minutes of visibility and restores the flags it changed on timeout, connection or normal shutdown. On other platforms, open Bluetooth settings for first pairing. A previously paired phone can connect while the computer is hidden if TouchBridge is open.

The phone remembers the last successful computer. It can retry after a dropped active link. Leaving the trackpad closes the active socket. Closing the desktop window stops the receiver. See the [wire format](../shared/protocol/v1.md).

## Local screen connection

The desktop listens on IPv4 port 39634 for UDP discovery and TCP with TLS. Android broadcasts a short TB03 probe with a fresh eight-digit hex identifier. A receiver replies with that identifier, the computer name and its temporary TLS certificate fingerprint. The receiver accepts private IPv4 and link-local peers. Guest networks, client isolation or a firewall may prevent discovery.

Android checks the TLS certificate against the discovery fingerprint. Compare the six displayed digits before approving. Both apps derive them from the certificate fingerprint and fresh random values from both ends. The desktop only replies Y after explicit approval. This session never opens the mouse controller.

Each media packet has one type byte and a four-byte big-endian length. K and V mark H.264 keyframes and dependent frames up to one MiB. A carries up to 1920 bytes of signed little-endian mono audio. P has no payload. V acknowledges video decode and P answers a keepalive. Closing either end stops sharing. No media server is required.

## Wi-Fi mouse in 0.4.0

The receiver accepts the TBM4 greeting only during an explicit two-minute invitation. The phone retrieves the temporary certificate fingerprint, pins it on the data connection and exchanges fresh random values for the six-digit code. Check both displays. One connection consumes the invitation. After approval the existing ordered mouse messages run over TLS. The screen greeting TB03 cannot request mouse input.

Manual Android screen connections use the same certificate check when broadcast discovery fails. A direct address cannot overcome a network that isolates devices. iPhone mirroring uses AirPlay separately.

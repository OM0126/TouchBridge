# Connecting a phone

Across networks, [connect both devices to Tailscale](installation.md#connect-across-different-networks).
Select the Tailscale adapter in Settings. The receiver binds the address on
`tailscale0` in 100.64.0.0/10 and restricts the listener to that interface.
It skips multicast discovery. Use the QR code or manual pairing. The
certificate, one-time token and approval checks still apply. The phone can
reuse the saved address when the underlying Wi-Fi changes as long as the
Tailscale address and route remain available.

Choose your Wi-Fi IPv4 interface before starting the receiver. It binds one
private address on TCP 8765 by default. It advertises _touchbridge._tcp using
multicast DNS on UDP 5353. Discovery carries no credential. Guest networks,
VPNs and wireless client isolation can block this. Choose the actual LAN
adapter rather than a virtual bridge. If multicast alone is blocked, scan the
QR or use manual pairing. Keep firewalls enabled. Do not forward a router port.

A WebSocket is a persistent, ordered stream over TCP. TLS 1.3 protects that
stream. After approval, the server sends a fresh challenge every half-second.
It measures elapsed monotonic time until the phone echoes that challenge.
No clock synchronization is needed. Server input is limited to 240 frames per
second, with a receive queue watermark of eight frames and a 2048-byte message
limit. The phone combines adjacent movement for about 8.3 ms and flushes it
before a click or drag edge. Old movement never crosses a new session.

Run `PYTHONPATH=desktop .venv/bin/python scripts/test_interop.py` from the
project with the Flutter bin directory in PATH. It checks a bad pin first,
then pairing, fractional movement, drag, scroll, heartbeat and reconnect.
The first local run measured 1.54 and 0.86 ms for two heartbeat round trips
on the same computer. These samples exclude Wi-Fi, screen input and rendering.
The 60–120 Hz and sub-20 ms end-to-end goals still need hardware measurements.

The desktop stops when its selected address disappears. It remembers the
saved adapter and looks up its current address at startup. Check the address
and restart. If the IP changed, scan again and remove obsolete trust entries.
The phone retries transient loss with delays of 1, 2, 4, 8, 16 and 32 seconds.
On an explicit denial, check the desktop before retrying.

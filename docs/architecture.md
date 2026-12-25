# How a finger moves the cursor

1. Android tracks pointer IDs. Moving from (100,100) to (105,103) means (+5,+3).
   A second finger changes the gesture, so reset the reference point.
2. The phone can combine adjacent moves within one frame. A button transition
   must flush movement first. Send ordered JSON over one pinned TLS WebSocket.
3. The receiver owns one authenticated session. Check the message shape, sequence,
   time and rate before passing an allowlisted action to the input controller.
4. The Linux controller carries fractional counts forward, writes whole counts
   to a virtual relative mouse and marks each report complete. The desktop decides
   how many screen pixels to move. A mock can capture reports without a device.
5. Release held buttons and clear fractional state when a session ends.

The desktop is the server. Discovery only helps find it. Local Wi-Fi carries
all pairing and input traffic. No website, account or internet service belongs
in that path. Platform-specific code stays behind the controller interface.
See PROGRESS.md for what has actually been tested.

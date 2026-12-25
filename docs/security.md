# Security model

Treat a paired phone like a physical mouse. Anyone able to use it can click
through the current desktop. Run only on a trusted LAN or a private Tailscale
network with access limited to the intended devices. Pause or stop before
leaving the computer unattended. The receiver does not monitor the lock screen.

- The desktop creates an EC certificate locally. The leaf fingerprint is the
  SHA-256 digest of the DER certificate. The Android client uses a dedicated
  TLS context and requires that exact digest and the certificate validity dates
  before it sends any secret. Check your device clocks.
- A QR code contains the private network address, port, version, fingerprint
  and a random 128-bit token. The token expires in two minutes and is consumed
  before approval. For manual entry copy the full fingerprint and token from
  the desktop itself. Never obtain them from the discovered service.
- Approval identifies the phone by its reported model. This is a label that
  can be spoofed. Approve only a pairing you just initiated. A new random
  256-bit credential is sent inside TLS. The phone uses Flutter secure storage.
  The desktop stores a digest, device label and TLS identity under
  ~/.config/touchbridge with directory mode 0700 and secret files mode 0600.
  The certificate key relies on local filesystem protection.
- Revocation immediately disconnects the matching session. Forgetting on the
  phone alone does not revoke the desktop entry. If a phone is lost, remove
  it on the desktop. To rotate the identity, stop the receiver, remove its
  identity.pem and trusted.json together, forget it on the phones and pair again.
- Sequence, server nonce, heartbeat and session checks limit stale input.
  A clean or detected disconnect releases held buttons. A silent network
  failure expires after about 1.5 seconds. Sessions expire after eight hours.
  There is no generic key, command, path or script message.
- The local permission grant is powerful. See installation.md. The receiver
  needs an open descriptor throughout the session and closes it on stop.
- No analytics, remote backend or touch-event persistence is part of the app.
  Do not send screenshots of live codes, device data or private keys in reports.

See the [OWASP WebSocket security guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html).
An independent security audit and Android device verification remain outstanding.

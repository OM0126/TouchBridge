# Physical acceptance checklist

Record Android version, phone model, refresh rate, display size, Ubuntu version,
session type, router band and test date. No box below is a simulated pass.

- [ ] Check the APK hash against the local build. Confirm the expected app name.
- [ ] Test both Wayland and X11. Run the no-click movement check and verify the ACL.
- [ ] Open the receiver. Confirm the correct IP, QR expiry and refusal on Reject.
- [ ] Deny camera access. Pair manually with the full pin and a fresh token.
- [ ] Forget and revoke. Scan a new QR, approve once and test reconnect.
- [ ] Test a second phone during control. It must be denied.
- [ ] Move slowly in both directions, then quickly across the display. Test edges.
- [ ] In a disposable document, test tap, double tap, right tap, drag, drop,
      two-axis scroll and optional three-finger drag. No click after scrolling.
- [ ] Cancel a drag by pausing, disabling Wi-Fi, backgrounding, stopping the
      receiver and revoking. Verify release and no stale movement each time.
- [ ] Verify settings, haptic strength where supported, power behavior and themes.
- [ ] Check a small phone and a large phone, portrait and landscape, system gesture
      edges, 60/90/120 Hz displays and both navigation modes.
- [ ] Try 2.4 GHz, 5 GHz, congested and internet-disconnected Wi-Fi. Record
      median and 95th percentile RTT separately from end-to-end response.
      For the latter use high-speed video of finger and display together.
- [ ] Exercise at least 30 minutes of input. Check CPU, memory, battery and heat.
- [ ] Check tray, start on login, stop, clean package removal and credential reset.
- [ ] Put the phone on cellular and the PC on Wi-Fi. Connect both to Tailscale,
      select Tailscale on the receiver, scan its QR, approve and verify movement.
      Change Wi-Fi with the tunnel up and test reconnect. Disconnect Tailscale on
      the PC and verify the receiver stops when its tunnel address disappears.

# Pointer reports

Linux [uinput](https://docs.kernel.org/input/uinput.html) lets a normal process with
device permission describe a mouse to the kernel. The compositor on Wayland or
the X server on X11 consumes the resulting input through the normal desktop stack.
The application does not choose a target window.

| Intent | Linux report |
| --- | --- |
| Relative motion | REL_X and REL_Y followed by SYN_REPORT |
| Left or right tap | BTN_LEFT or BTN_RIGHT value 1 then 0, separate reports |
| Double tap | Two tap reports with the user's own timing |
| Drag | One left down, moves, then one left up |
| Two-axis wheel | REL_HWHEEL and REL_WHEEL plus fine events when enabled |

Linux [wheel units](https://docs.kernel.org/input/event-codes.html) use 120 for a
detent. Small amounts accumulate independently on each axis. Some apps only
consume legacy detents. High resolution on the wire does not guarantee smooth
rendering. Pinch, overview and workspace actions need additional desktop support.
The mouse backend does not register keyboard keys or emulate shortcuts.

## Recognizer thresholds

A single finger needs two logical pixels of travel before motion starts.
The default tap window is 220 ms. Two taps within 300 ms and 38 logical
pixels qualify for a possible drag. On the second contact, hold for at least
110 ms before sliding to start dragging. The first tap has already clicked.
Each lift in a double tap creates one click, so there is no extra double-click
command.

Two-finger scrolling uses the midpoint and a five-pixel threshold. When the
distance between fingers changes more than the midpoint moves, wait for the
second pointer update before classifying a pinch. A pinch is suppressed on
this backend. Changing finger count after movement blocks new actions until
all fingers lift. A cancelled gesture releases drag state. When three-finger
drag is enabled it starts after eight pixels of midpoint movement. Additional
fingers cancel the gesture.

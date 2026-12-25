import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../core/network/bridge.dart';
import '../gestures/gesture_engine.dart';

class TrackpadScreen extends StatefulWidget {
  final Bridge bridge;
  final Map<String, Object> prefs;
  final VoidCallback settings;
  const TrackpadScreen(this.bridge, this.prefs, this.settings, {super.key});
  @override
  State<TrackpadScreen> createState() => _Pad();
}

class _Pad extends State<TrackpadScreen> {
  late GestureEngine engine;
  @override
  void initState() {
    super.initState();
    _configure();
  }

  @override
  void didUpdateWidget(TrackpadScreen old) {
    super.didUpdateWidget(old);
    if (old.prefs != widget.prefs || old.bridge != widget.bridge) {
      engine.cancel();
      _configure();
    }
  }

  void _configure() {
    final p = widget.prefs;
    final link = widget.bridge;
    engine = GestureEngine(
      (event) {
        link.send(event);
        if (p['haptics'] == true &&
            ['click', 'button_down'].contains(event['type'])) {
          if (p['strong'] == true) {
            HapticFeedback.mediumImpact();
          } else {
            HapticFeedback.lightImpact();
          }
        }
      },
      speed: p['speed'] as double,
      wheel: p['wheel'] as double,
      tapMs: (p['tapMs'] as double).round(),
      natural: p['natural'] == true,
      acceleration: p['acceleration'] == true,
      tap: p['tap'] == true,
      threeDrag: p['threeDrag'] == true,
    );
  }

  @override
  void dispose() {
    engine.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    return Scaffold(
      body: DecoratedBox(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: dark
                ? const [Color(0xff222426), Color(0xff101113)]
                : const [Color(0xfff8faf9), Color(0xffe3e7e7)],
          ),
        ),
        child: SafeArea(
          child: Padding(
            padding: MediaQuery.systemGestureInsetsOf(context),
            child: Stack(
              fit: StackFit.expand,
              children: [
                Listener(
                  behavior: HitTestBehavior.opaque,
                  onPointerDown: (e) => engine.down(
                    e.pointer,
                    e.localPosition,
                    e.timeStamp.inMilliseconds,
                  ),
                  onPointerMove: (e) => engine.move(
                    e.pointer,
                    e.localPosition,
                    e.timeStamp.inMilliseconds,
                  ),
                  onPointerUp: (e) =>
                      engine.up(e.pointer, e.timeStamp.inMilliseconds),
                  onPointerCancel: (_) => engine.cancel(),
                ),
                const Positioned(
                  top: 20,
                  left: 20,
                  child: IgnorePointer(
                    child: Icon(
                      Icons.circle,
                      size: 9,
                      color: Color(0xff55c7a0),
                      semanticLabel: 'Connected',
                    ),
                  ),
                ),
                Positioned(
                  top: 0,
                  right: 0,
                  child: IconButton(
                    tooltip: 'Settings',
                    icon: const Icon(Icons.tune, size: 20),
                    onPressed: () {
                      engine.cancel();
                      widget.settings();
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

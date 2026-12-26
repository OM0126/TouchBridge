import 'dart:io';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../core/network/bridge.dart';
import '../gestures/gesture_engine.dart';
import '../core/theme/palette.dart';

class TrackpadScreen extends StatefulWidget {
  final Bridge bridge;
  final Map<String, Object> prefs;
  final VoidCallback settings;
  final bool wifi;
  const TrackpadScreen(
    this.bridge,
    this.prefs,
    this.settings, {
    this.wifi = false,
    super.key,
  });
  @override
  State<TrackpadScreen> createState() => _Pad();
}

class _Pad extends State<TrackpadScreen> {
  late GestureEngine engine;
  @override
  void initState() {
    super.initState();
    _refresh(true);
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

  void _refresh(bool enabled) {
    if (Platform.isAndroid) {
      const MethodChannel('touchbridge/bluetooth')
          .invokeMethod<void>('refresh', enabled)
          .catchError((Object _) {});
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
      threeDrag: p['swipes'] == true && p['threeDrag'] == true,
      swipes: p['swipes'] == true,
      pinch: p['pinch'] == true,
      momentum: p['momentum'] == true,
      smartZoom: p['smartZoom'] == true,
      four: p['four'] == true,
    );
  }

  @override
  void dispose() {
    engine.cancel();
    _refresh(false);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final surface = padColors[widget.prefs['pad']] ?? padColors.values.first;
    final ink = padInk(surface);
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: ink == Colors.white
          ? SystemUiOverlayStyle.light
          : SystemUiOverlayStyle.dark,
      child: Scaffold(
        backgroundColor: surface,
        body: SafeArea(
          child: Padding(
            padding:
                MediaQuery.systemGestureInsetsOf(context) +
                const EdgeInsets.all(5),
            child: DecoratedBox(
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: [
                    Color.alphaBlend(
                      Colors.white.withValues(alpha: .045),
                      surface,
                    ),
                    surface,
                    Color.alphaBlend(
                      Colors.black.withValues(alpha: .035),
                      surface,
                    ),
                  ],
                ),
                border: Border.all(color: ink.withValues(alpha: .13)),
                borderRadius: BorderRadius.circular(26),
              ),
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
                  Positioned(
                    top: 21,
                    left: 22,
                    child: IgnorePointer(
                      child: Icon(
                        widget.wifi
                            ? Icons.wifi_rounded
                            : Icons.bluetooth_connected,
                        semanticLabel: 'Connected',
                        size: 17,
                        color: ink.withValues(alpha: .53),
                      ),
                    ),
                  ),
                  Positioned(
                    top: 2,
                    right: 4,
                    child: IconButton(
                      tooltip: 'Settings',
                      icon: Icon(
                        Icons.tune_rounded,
                        size: 21,
                        color: ink.withValues(alpha: .68),
                      ),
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
      ),
    );
  }
}

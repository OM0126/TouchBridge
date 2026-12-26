import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:touchbridge/gestures/gesture_engine.dart';
import 'package:touchbridge/core/network/bridge.dart';

void main() {
  final events = <Packet>[];
  late GestureEngine g;
  setUp(() {
    events.clear();
    g = GestureEngine(events.add);
  });
  void down(int id, int ms) => g.down(id, Offset(id * 20, 0), ms);
  test('one click per tap, double tap is two clicks', () {
    down(1, 0);
    g.up(1, 100);
    expect(events.single['button'], 'left');
    down(1, 140);
    g.up(1, 180);
    expect(events.length, 2);
  });
  test('two fingers right click only after both lift', () {
    down(1, 0);
    down(2, 20);
    g.up(2, 40);
    expect(events, isEmpty);
    g.up(1, 60);
    expect(events.single['button'], 'right');
  });
  test('movement, sensitivity and fractional counts', () {
    g = GestureEngine(events.add, speed: 1.5);
    down(1, 0);
    g.move(1, const Offset(23, -2), 10);
    g.up(1, 20);
    expect(events.single, {'type': 'move', 'dx': 4.5, 'dy': -3.0});
  });
  test('scroll suppresses taps, moves and cursor jumps after lift', () {
    down(1, 0);
    down(2, 20);
    g.move(1, const Offset(20, 18), 30);
    g.move(2, const Offset(40, 18), 31);
    g.up(1, 40);
    g.move(2, const Offset(200, 180), 45);
    g.up(2, 50);
    expect(events.map((e) => e['type']), ['scroll', 'scroll']);
    expect(events.first['dy'], 27);
  });
  test('pinch suppresses wheel and click', () {
    down(1, 0);
    down(2, 20);
    g.move(1, const Offset(0, 0), 31);
    g.move(2, const Offset(60, 0), 32);
    g.up(1, 60);
    g.up(2, 61);
    expect(events, isEmpty);
  });
  test('drag released on cancel only once', () {
    down(1, 0);
    g.up(1, 40);
    down(1, 60);
    g.move(1, const Offset(30, 0), 200);
    g.cancel();
    g.up(1, 240);
    expect(events.map((e) => e['type']), [
      'click',
      'button_down',
      'move',
      'button_up',
    ]);
  });
  test('drag release on lift', () {
    g = GestureEngine(events.add, threeDrag: true);
    down(1, 0);
    down(2, 10);
    down(3, 20);
    g.move(3, const Offset(100, 0), 50);
    g.up(2, 60);
    g.up(3, 70);
    g.up(1, 80);
    expect(events.map((e) => e['type']), ['button_down', 'move', 'button_up']);
  });
  test('finger added after movement cannot trigger right click', () {
    down(1, 0);
    g.move(1, const Offset(30, 0), 20);
    down(2, 30);
    g.up(1, 50);
    g.up(2, 60);
    expect(events.single['type'], 'move');
  });
  test('shared v1 fixtures', () {
    final fixtures = jsonDecode(
      File('../shared/fixtures/v1.json').readAsStringSync(),
    );
    final messages = fixtures['valid'] as List;
    final byType = {for (final m in messages) m['type']: m};
    expect(hex(byType['ready']['nonce'], 32), true);
    expect(hex(byType['heartbeat']['nonce'], 32), true);
    expect(byType['move']['sequence'], 1);
  });

  test('parallel horizontal motion is not mistaken for pinch', () {
    down(1, 0);
    down(2, 20);
    g.move(1, const Offset(32, 0), 31);
    g.move(2, const Offset(52, 0), 32);
    g.up(1, 60);
    g.up(2, 61);
    expect(events.single, {'type': 'scroll', 'dx': -36.0, 'dy': 0.0});
  });
  test('stationary second finger during a pinch does not right click', () {
    down(1, 0);
    down(2, 20);
    g.move(1, const Offset(0, 0), 31);
    g.up(1, 60);
    g.up(2, 61);
    expect(events, isEmpty);
  });
  test('tap duration, disabled tap and acceleration', () {
    g = GestureEngine(events.add, tapMs: 120);
    down(1, 0);
    g.up(1, 121);
    g = GestureEngine(events.add, tap: false, acceleration: true);
    down(1, 150);
    g.up(1, 160);
    down(2, 170);
    g.move(2, const Offset(60, 0), 175);
    expect(events.single['dx'], greaterThan(20));
  });

  test('pinch sends one step and no stray click', () {
    g = GestureEngine(events.add, pinch: true);
    down(1, 0);
    down(2, 10);
    g.move(1, const Offset(0, 0), 20);
    g.move(2, const Offset(60, 0), 21);
    g.up(2, 30);
    g.up(1, 40);
    expect(events.single, {'type': 'zoom', 'amount': 1});
  });
  test('three finger swipe requires coordinated travel and fires once', () {
    down(1, 0);
    down(2, 5);
    down(3, 9);
    for (final dy in [-60.0, -130.0]) {
      for (int i = 1; i <= 3; i++) {
        g.move(i, Offset(i * 20, dy), 50 + i);
      }
    }
    g.up(1, 80);
    g.up(2, 90);
    g.up(3, 100);
    expect(events.single, {'type': 'workspace', 'direction': 'up'});
  });

  testWidgets("inertial wheel stops on new touch and cancel", (t) async {
    g = GestureEngine(events.add, momentum: true);
    down(1, 0);
    down(2, 0);
    g.move(1, const Offset(20, 24), 16);
    g.move(2, const Offset(40, 24), 17);
    g.up(1, 21);
    g.up(2, 24);
    final n = events.length;
    await t.pump(const Duration(milliseconds: 30));
    expect(events.length, greaterThan(n));
    down(3, 55);
    final stopped = events.length;
    await t.pump(const Duration(milliseconds: 60));
    expect(events, hasLength(stopped));
    g.cancel();
  });
  testWidgets("optional two-finger double tap zoom avoids right-click", (
    t,
  ) async {
    g = GestureEngine(events.add, smartZoom: true);
    for (final ms in [0, 100]) {
      down(1, ms);
      down(2, ms + 3);
      g.up(1, ms + 40);
      g.up(2, ms + 43);
      await t.pump(const Duration(milliseconds: 95));
    }
    expect(events.single['type'], 'zoom');
    g.cancel();
  });
  test(
    'four finger swipe switches workspace with three finger drag enabled',
    () {
      g = GestureEngine(events.add, four: true, threeDrag: true);
      for (var id = 1; id <= 4; id++) {
        down(id, id);
      }
      for (int step = 1; step <= 8; step++) {
        for (int id = 1; id <= 4; id++) {
          g.move(id, Offset(id * 20.0, step * -9.0), step * 10 + id);
        }
      }
      expect(events.single, {'type': 'workspace', 'direction': 'up'});
    },
  );
}

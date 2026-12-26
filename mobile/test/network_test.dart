import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:touchbridge/core/network/bridge.dart';

void main() {
  final ready = jsonEncode({'version': 1, 'type': 'ready', 'nonce': 'a' * 32});
  test('first move goes immediately and click flushes accumulated motion', () {
    final sent = <Packet>[];
    final link = Bridge(write: (s) => sent.add(jsonDecode(s)), micros: () => 0);
    link.receive(ready);
    for (final x in [0.5, 1.25, 0.25]) {
      link.send({'type': 'move', 'dx': x, 'dy': 0});
    }
    link.send({'type': 'click', 'button': 'left'});
    link.receive(
      jsonEncode({'version': 1, 'type': 'heartbeat', 'nonce': 'b' * 32}),
    );
    expect(sent.map((m) => m['type']), ['move', 'move', 'click', 'heartbeat']);
    expect(sent.first['dx'], 0.5);
    expect(sent[1]['dx'], 1.5);
    expect(sent.last['nonce'], 'b' * 32);
    expect(sent[1]['sequence'], 2);
  });
  test('rejects invalid frames and clears movement on disconnect', () async {
    final sent = <String>[];
    final link = Bridge(write: sent.add, micros: () => 0);
    expect(() => link.receive('{}'), throwsFormatException);
    link.receive(ready);
    expect(() => link.receive(ready), throwsFormatException);
    link.send({'type': 'move', 'dx': 4, 'dy': 2});
    link.send({'type': 'move', 'dx': 6, 'dy': 1});
    link.close();
    await Future<void>.delayed(const Duration(milliseconds: 20));
    expect(sent, hasLength(1));
  });

  test('slow writes merge relative motion and preserve edges', () async {
    final gate = Completer<void>();
    final events = <Packet>[];
    int now = 0;
    final bridge = Bridge(
      micros: () => now,
      transport: (raw) {
        events.add(jsonDecode(raw));
        return gate.future;
      },
    );
    bridge.receive(ready);
    for (var i = 0; i < 80; i++) {
      now += 8000;
      bridge.send({'type': 'move', 'dx': 1, 'dy': -1});
    }
    expect(events, hasLength(1));
    gate.complete();
    await Future<void>.delayed(Duration.zero);
    expect(events.last['dx'], 79);
    expect(events.last['dy'], -79);
    bridge.close();
  });
  test('120 Hz samples are sent in the same call without a timer', () {
    var now = 0;
    var count = 0;
    final bridge = Bridge(micros: () => now, write: (_) => count++);
    bridge.receive(ready);
    for (var i = 0; i < 120; i++) {
      now += 8333;
      bridge.send({'type': 'move', 'dx': .1, 'dy': .2});
      expect(count, i + 1);
    }
    bridge.close();
  });
}

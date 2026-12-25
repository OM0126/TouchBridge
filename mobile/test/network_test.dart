import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:touchbridge/core/network/bridge.dart';

void main() {
  final ready = jsonEncode({'version': 1, 'type': 'ready', 'nonce': 'a' * 32});
  test(
    'coalesces small moves before a click and echoes the latest heartbeat',
    () {
      final sent = <Packet>[];
      final link = Bridge(write: (s) => sent.add(jsonDecode(s)));
      link.receive(ready);
      for (final x in [0.5, 1.25]) {
        link.send({'type': 'move', 'dx': x, 'dy': 0});
      }
      link.send({'type': 'click', 'button': 'left'});
      link.receive(
        jsonEncode({'version': 1, 'type': 'heartbeat', 'nonce': 'b' * 32}),
      );
      expect(sent.map((m) => m['type']), ['move', 'click', 'heartbeat']);
      expect(sent.first['dx'], 1.75);
      expect(sent.last['nonce'], 'b' * 32);
      expect(sent[1]['sequence'], 2);
    },
  );
  test('rejects invalid frames and clears movement on disconnect', () async {
    final sent = <String>[];
    final link = Bridge(write: sent.add);
    expect(() => link.receive('{}'), throwsFormatException);
    link.receive(ready);
    expect(() => link.receive(ready), throwsFormatException);
    link.send({'type': 'move', 'dx': 4, 'dy': 2});
    link.close();
    await Future<void>.delayed(const Duration(milliseconds: 20));
    expect(sent, isEmpty);
  });
}

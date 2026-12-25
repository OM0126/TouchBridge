import 'dart:convert';
import 'dart:io';

import 'package:touchbridge/core/network/bridge.dart';

Future<void> main() async {
  final raw = await stdin.transform(utf8.decoder).join();
  final target = Target.parse(raw);
  try {
    await Bridge().run(
      Target(target.host, target.port, '0' * 64, target.secret),
      'Test',
      (_) => throw StateError('pin accepted'),
    );
    throw StateError('Expected TLS rejection');
  } on HandshakeException {
    // The invalid fingerprint must fail before the one-time token is used.
  }
  late Target paired;
  final link = Bridge();
  await link.run(target, 'Dart client', (t) {
    paired = t;
    link.send({'type': 'move', 'dx': 0.5, 'dy': 1});
    link.send({'type': 'move', 'dx': 1.5, 'dy': 2});
    link.send({'type': 'click', 'button': 'left'});
    link.send({'type': 'button_down', 'button': 'left'});
    link.send({'type': 'move', 'dx': 3, 'dy': -1});
    link.send({'type': 'button_up', 'button': 'left'});
    link.send({'type': 'scroll', 'dx': 0, 'dy': 60});
    Future<void>.delayed(const Duration(milliseconds: 1250), link.close);
  });
  final reconnect = Bridge();
  await reconnect.run(Target.parse(paired.save(), saved: true), 'Dart client', (
    _,
  ) {
    reconnect.send({'type': 'click', 'button': 'right'});
    Future<void>.delayed(const Duration(milliseconds: 200), reconnect.close);
  });
}

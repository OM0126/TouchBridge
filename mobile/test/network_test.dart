import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:touchbridge/core/network/bridge.dart';

void main() {
  String code(String host) => jsonEncode({
    'version': 1,
    'host': host,
    'port': 8765,
    'fingerprint': 'a' * 64,
    'token': 'b' * 32,
  });

  test('Tailscale QR and saved target retain the address and pin', () {
    for (final host in ['100.64.0.1', '100.97.8.12', '100.127.255.254']) {
      final target = Target.parse(code(host));
      expect(localAddress(host), isFalse);
      expect(tailscaleAddress(host), isTrue);
      expect(target.unreachable, contains('Tailscale'));
      final saved = Target(
        host,
        target.port,
        target.fingerprint,
        'c' * 64,
        paired: true,
      );
      final restored = Target.parse(saved.save(), saved: true);
      expect(restored.host, host);
      expect(restored.fingerprint, target.fingerprint);
      expect(restored.secret, saved.secret);
    }
  });

  test('reject addresses outside supported ranges and malformed pins', () {
    for (final host in [
      '100.63.255.255',
      '100.128.0.0',
      '100.64.1',
      '100.64.0.1/10',
      '0.0.0.0',
      '8.8.8.8',
      'example.com',
    ]) {
      expect(() => Target.parse(code(host)), throwsFormatException);
    }
    expect(
      () => Target('100.67.8.1', 8765, 'a', 'b' * 32),
      throwsFormatException,
    );
    expect(Target.parse(code('10.12.0.4')).unreachable, contains('same Wi-Fi'));
  });
}

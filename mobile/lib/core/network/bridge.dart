import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:crypto/crypto.dart';

typedef Packet = Map<String, dynamic>;

bool hex(Object? value, int length) =>
    value is String &&
    value.length == length &&
    !RegExp('[^0-9a-f]').hasMatch(value);

InternetAddress? _ipv4(String host) {
  final ip = InternetAddress.tryParse(host);
  if (ip == null || ip.type != InternetAddressType.IPv4 || ip.address != host) {
    return null;
  }
  return ip;
}

// Tailscale normally assigns addresses in 100.64.0.0/10. An address in
// this range is only a route hint. The TLS pin still identifies the PC.
bool tailscaleAddress(String host) {
  final b = _ipv4(host)?.rawAddress;
  return b != null && b[0] == 100 && b[1] >= 64 && b[1] <= 127;
}

bool localAddress(String host) {
  final b = _ipv4(host)?.rawAddress;
  if (b == null) return false;
  return b[0] == 10 ||
      b[0] == 192 && b[1] == 168 ||
      b[0] == 172 && b[1] >= 16 && b[1] <= 31 ||
      b[0] == 127;
}

class Target {
  final String host, fingerprint, secret;
  final int port;
  final bool paired;
  Target(
    this.host,
    this.port,
    this.fingerprint,
    this.secret, {
    this.paired = false,
  }) {
    if (!(localAddress(host) || tailscaleAddress(host)) ||
        port < 1 ||
        port > 65535 ||
        !hex(fingerprint, 64) ||
        !hex(secret, paired ? 64 : 32)) {
      throw const FormatException();
    }
  }
  String get unreachable => tailscaleAddress(host)
      ? 'Cannot reach $host:$port. Connect both devices to the same Tailscale network and start the PC server on Tailscale.'
      : 'Cannot reach $host:$port. Start the PC server on the same Wi-Fi or scan a new Tailscale code for different networks.';

  factory Target.parse(String text, {bool saved = false}) {
    if (text.length > 1024) throw const FormatException();
    final p = jsonDecode(text);
    if (p is! Packet ||
        p.length != 5 ||
        p['version'] != 1 ||
        p['version'] is! int ||
        p['host'] is! String ||
        p['port'] is! int ||
        p['fingerprint'] is! String ||
        p[saved ? 'credential' : 'token'] is! String) {
      throw const FormatException();
    }
    return Target(
      p['host'],
      p['port'],
      p['fingerprint'],
      p[saved ? 'credential' : 'token'],
      paired: saved,
    );
  }
  String save() {
    if (!paired) throw StateError('Cannot save a pairing token');
    return jsonEncode({
      'version': 1,
      'host': host,
      'port': port,
      'fingerprint': fingerprint,
      'credential': secret,
    });
  }
}

class BridgeError implements Exception {
  final String message;
  const BridgeError(this.message);
}

Duration backoff(int failures) => Duration(seconds: 1 << failures.clamp(0, 5));

/// One WebSocket per session. Pending movement never survives reconnect.
class Bridge {
  WebSocket? _socket;
  HttpClient? _client;
  int _sequence = 0;
  String? _nonce;
  Timer? _flush;
  Packet? _pending;
  bool _closed = false;
  final _clock = Stopwatch();
  bool get connected => !_closed && _nonce != null;

  Future<void> run(
    Target device,
    String name,
    void Function(Target) ready, {
    void Function()? awaitingApproval,
  }) async {
    // There are no CA roots in this context. Only this desktop's leaf is trusted.
    final client = _client = HttpClient(
      context: SecurityContext(withTrustedRoots: false),
    );
    client.findProxy = (_) => 'DIRECT';
    client.connectionTimeout = const Duration(seconds: 5);
    bool pinned = false;
    client.badCertificateCallback = (cert, host, port) {
      final now = DateTime.now();
      pinned =
          host == device.host &&
          port == device.port &&
          now.isAfter(cert.startValidity) &&
          now.isBefore(cert.endValidity) &&
          sha256.convert(cert.der).toString() == device.fingerprint;
      return pinned;
    };
    try {
      final socket = _socket = await WebSocket.connect(
        'wss://${device.host}:${device.port}',
        customClient: client,
        compression: CompressionOptions.compressionOff,
      ).timeout(const Duration(seconds: 8));
      if (_closed) return;
      if (!pinned) {
        throw const BridgeError(
          'Certificate mismatch. Check the desktop fingerprint.',
        );
      }
      var sent = false;
      final messages = StreamIterator<dynamic>(socket);
      while (!_closed) {
        final got = await messages.moveNext().timeout(
          Duration(
            seconds: connected
                ? 3
                : sent
                ? 34
                : 5,
          ),
        );
        if (!got) {
          if (!_closed && socket.closeCode == 1000) {
            throw const BridgeError('Disconnected by the computer.');
          }
          break;
        }
        final raw = messages.current;
        if (raw is! String || raw.length > 2048) throw const FormatException();
        final p = jsonDecode(raw);
        if (p is! Packet || p['version'] is! int || p['version'] != 1) {
          throw const FormatException();
        }
        if (p['type'] == 'error') {
          throw BridgeError(switch (p['code']) {
            'busy' => 'Computer busy or paused.',
            'denied' => 'Access denied. Request a fresh code from the desktop.',
            _ => 'Desktop ended the session. Reconnect.',
          });
        }
        if (!sent && p['type'] == 'hello' && p.length == 2) {
          socket.add(
            jsonEncode(
              device.paired
                  ? {'version': 1, 'type': 'auth', 'credential': device.secret}
                  : {
                      'version': 1,
                      'type': 'pair',
                      'name': name,
                      'token': device.secret,
                    },
            ),
          );
          sent = true;
          if (!device.paired) awaitingApproval?.call();
        } else if (sent &&
            !connected &&
            p['type'] == 'ready' &&
            hex(p['nonce'], 32) &&
            (device.paired
                ? p.length == 3
                : p.length == 4 && hex(p['credential'], 64))) {
          _nonce = p['nonce'];
          _clock.start();
          ready(
            device.paired
                ? device
                : Target(
                    device.host,
                    device.port,
                    device.fingerprint,
                    p['credential'],
                    paired: true,
                  ),
          );
        } else if (connected &&
            p['type'] == 'heartbeat' &&
            p.length == 3 &&
            hex(p['nonce'], 32)) {
          _nonce = p['nonce'];
          _clock.reset();
          socket.add(raw);
        } else {
          throw const FormatException();
        }
      }
    } finally {
      close();
    }
  }

  void send(Packet event) {
    if (!connected) return;
    final type = event['type'];
    if (type == 'move' || type == 'scroll') {
      if (_pending?['type'] != type) _drain();
      _pending ??= {'type': type, 'dx': 0.0, 'dy': 0.0};
      for (final axis in ['dx', 'dy']) {
        _pending![axis] = ((_pending![axis] as num) + (event[axis] as num))
            .clamp(-2048, 2048);
      }
      _flush ??= Timer(const Duration(microseconds: 8334), _drain);
    } else {
      _drain();
      _write(event);
    }
  }

  void _drain() {
    _flush?.cancel();
    _flush = null;
    final event = _pending;
    _pending = null;
    if (event != null) _write(event);
  }

  void _write(Packet event) {
    if (!connected || _clock.elapsedMilliseconds > 1200) {
      close();
      return;
    }
    _socket!.add(
      jsonEncode({
        ...event,
        'version': 1,
        'sequence': ++_sequence,
        'nonce': _nonce,
      }),
    );
  }

  void close() {
    _closed = true;
    _flush?.cancel();
    _pending = null;
    _socket?.close(1000);
    _client?.close(force: true);
  }
}

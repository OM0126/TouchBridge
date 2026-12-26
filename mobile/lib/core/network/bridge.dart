import 'dart:async';
import 'dart:convert';

typedef Packet = Map<String, dynamic>;

final _invalidHex = RegExp('[^0-9a-f]');
bool hex(Object? value, int length) =>
    value is String && value.length == length && !_invalidHex.hasMatch(value);

/// Dispatch immediately when idle, merging only samples between sends.
/// A slow radio can hold one motion write and one accumulated delta.
/// Button transitions always flush preceding movement in order.
class Bridge {
  Bridge({this.write, this.lost, this.transport, int Function()? micros}) {
    _now = micros ?? () => _clock.elapsedMicroseconds;
  }
  final void Function(String)? write;
  final Future<void> Function(String)? transport;
  final void Function()? lost;
  static const interval = 6250;
  final _clock = Stopwatch()..start();
  late final int Function() _now;
  int _lastProbe = 0, _lastMotion = -interval, _sequence = 0, _writing = 0;
  String? _nonce;
  Timer? _flush;
  Packet? _pending;
  bool _closed = false;
  bool get connected => !_closed && _nonce != null;

  void receive(String raw) {
    if (_closed) return;
    final p = jsonDecode(raw);
    if (p is! Packet ||
        p.length != 3 ||
        p['version'] != 1 ||
        !hex(p['nonce'], 32) ||
        p['type'] != (connected ? 'heartbeat' : 'ready')) {
      throw const FormatException();
    }
    _nonce = p['nonce'];
    _lastProbe = _now();
    if (p['type'] == 'heartbeat') _send(raw);
  }

  void send(Packet event) {
    if (!connected) return;
    final type = event['type'];
    if (type == 'move' || type == 'scroll') {
      if (_pending != null && _pending!['type'] != type) _drain();
      _pending ??= {'type': type, 'dx': 0.0, 'dy': 0.0};
      for (final axis in const ['dx', 'dy']) {
        _pending![axis] = ((_pending![axis] as num) + (event[axis] as num))
            .clamp(-2048, 2048);
      }
      _schedule();
    } else {
      _drain();
      _write(event);
    }
  }

  void _schedule() {
    if (!connected || _pending == null || _writing > 0) return;
    final wait = interval - (_now() - _lastMotion);
    if (wait <= 0) {
      _drain();
    } else {
      _flush ??= Timer(Duration(milliseconds: (wait + 999) ~/ 1000), _drain);
    }
  }

  void _drain() {
    _flush?.cancel();
    _flush = null;
    final event = _pending;
    _pending = null;
    if (event != null && connected) {
      _lastMotion = _now();
      _write(event);
    }
  }

  void _lost() {
    if (_closed) return;
    close();
    lost?.call();
  }

  void _send(String raw) {
    if (_closed) return;
    if (transport == null) {
      write?.call(raw);
      return;
    }
    if (_writing >= 8) {
      _lost();
      return;
    }
    _writing++;
    unawaited(
      transport!(raw).then((_) {
        _writing--;
        _schedule();
      }, onError: (Object _) => _lost()),
    );
  }

  void _write(Packet event) {
    if (!connected || _now() - _lastProbe > 1200000) {
      _lost();
      return;
    }
    _send(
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
    _nonce = null;
  }
}

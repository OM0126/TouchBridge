import 'dart:async';
import 'dart:convert';

typedef Packet = Map<String, dynamic>;

bool hex(Object? value, int length) =>
    value is String &&
    value.length == length &&
    !RegExp('[^0-9a-f]').hasMatch(value);

/// The platform owns one secure RFCOMM stream. Motion is coalesced only
/// within the current session and flushed before every button edge.
class Bridge {
  Bridge({this.write, this.lost});
  final void Function(String)? write;
  final void Function()? lost;
  int _sequence = 0;
  String? _nonce;
  Timer? _flush;
  Packet? _pending;
  bool _closed = false;
  final _clock = Stopwatch();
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
    _clock
      ..reset()
      ..start();
    if (p['type'] == 'heartbeat') write?.call(raw);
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
      lost?.call();
      return;
    }
    write?.call(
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

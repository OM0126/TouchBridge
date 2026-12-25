import 'dart:math';
import 'dart:ui';

typedef Emit = void Function(Map<String, dynamic>);

enum Mode { pending, moving, scrolling, pinching, swiping, dragging, blocked }

class Finger {
  final Offset start;
  Offset point;
  Finger(this.start) : point = start;
}

class GestureEngine {
  GestureEngine(
    this.emit, {
    this.speed = 1,
    this.wheel = 3,
    this.acceleration = false,
    this.natural = true,
    this.tap = true,
    this.tapMs = 220,
    this.threeDrag = false,
    this.swipes = true,
    this.pinch = false,
  });
  final Emit emit;
  final double speed, wheel;
  final bool acceleration, natural, tap, threeDrag, swipes, pinch;
  final int tapMs;
  final fingers = <int, Finger>{};
  Mode mode = Mode.pending;
  int _first = 0, _lastMove = 0, _peak = 0;
  int? _lastTap;
  Offset _tapAt = Offset.zero, _base = Offset.zero, _previous = Offset.zero;
  double _span = 0;
  int _zoom = 0;
  bool _second = false, _lifting = false, _tapAllowed = true;

  Offset get _center =>
      fingers.values.fold(Offset.zero, (a, b) => a + b.point) /
      fingers.length.toDouble();
  double get _distance =>
      (fingers.values.first.point - fingers.values.last.point).distance;

  void down(int id, Offset p, int ms) {
    if (fingers.isEmpty) {
      _first = ms;
      _peak = 0;
      _lifting = false;
      _tapAllowed = true;
      mode = Mode.pending;
      _second =
          _lastTap != null &&
          ms - _lastTap! <= 300 &&
          (p - _tapAt).distance <= 38;
      _lastTap = null;
    }
    fingers[id] = Finger(p);
    _peak = max(_peak, fingers.length);
    _base = _previous = _center;
    _lastMove = ms;
    if (fingers.length == 2) {
      _span = _distance;
      _zoom = 0;
      _second = false;
    }
    if (_lifting || mode != Mode.pending || fingers.length > 3) {
      _release();
      mode = Mode.blocked;
    }
  }

  void move(int id, Offset p, int ms) {
    final f = fingers[id];
    if (f == null || _lifting || mode == Mode.blocked) return;
    f.point = p;
    if ((p - f.start).distance >= 5) _tapAllowed = false;
    final center = _center;
    final travel = center - _base;
    final count = fingers.length;
    if (mode == Mode.pending) {
      if (count == 2) {
        // Android reports one pointer at a time. Let the second pointer
        // catch up before classifying the span change as a pinch.
        final bothMoved = fingers.values.every(
          (finger) => (finger.point - finger.start).distance >= 1,
        );
        final pinch = (_distance - _span).abs();
        if (!bothMoved && pinch > travel.distance * 1.35) return;
        if (pinch >= 8 && pinch > travel.distance * 1.35) {
          mode = Mode.pinching;
        } else if (travel.distance >= 5 && pinch < travel.distance * 1.35) {
          mode = Mode.scrolling;
        } else {
          return;
        }
      } else if (travel.distance >= (count == 3 ? 8 : 2)) {
        if (count == 3 && !threeDrag) {
          mode = swipes ? Mode.swiping : Mode.blocked;
        } else if (count == 3 || _second && ms - _first >= 110) {
          mode = Mode.dragging;
          emit({'type': 'button_down', 'button': 'left'});
        } else {
          mode = Mode.moving;
        }
      } else {
        return;
      }
    }
    if (mode == Mode.pinching) {
      // One zoom step per 32 logical pixels. Keep a little hysteresis
      // so alternating pointer events cannot undo a step immediately.
      final remaining = _distance - _span - 32 * _zoom;
      if (pinch && remaining.abs() >= 36) {
        final step = remaining.sign.toInt();
        _zoom += step;
        emit({'type': 'zoom', 'amount': step});
      }
      return;
    }
    if (mode == Mode.swiping) {
      final x = travel.dx.abs(), y = travel.dy.abs();
      if (max(x, y) >= 52 &&
          max(x, y) > min(x, y) * 1.35 &&
          fingers.values.every((finger) {
            final d = finger.point - finger.start;
            return x > y
                ? d.dx * travel.dx.sign > 20
                : d.dy * travel.dy.sign > 20;
          })) {
        final direction = x > y
            ? (travel.dx < 0 ? 'left' : 'right')
            : (travel.dy < 0 ? 'up' : 'down');
        mode = Mode.blocked;
        emit({'type': 'workspace', 'direction': direction});
      }
      return;
    }
    final delta = center - _previous;
    final dt = max(1, ms - _lastMove);
    _previous = center;
    _lastMove = ms;
    if (mode == Mode.scrolling) {
      final scale = wheel * (natural ? 1 : -1);
      emit({'type': 'scroll', 'dx': -delta.dx * scale, 'dy': delta.dy * scale});
    } else if (mode == Mode.moving || mode == Mode.dragging) {
      final scale =
          speed * (acceleration ? 1 + min(2.0, delta.distance / dt * 0.65) : 1);
      emit({'type': 'move', 'dx': delta.dx * scale, 'dy': delta.dy * scale});
    }
  }

  void up(int id, int ms) {
    if (fingers.remove(id) == null) return;
    _lifting = true;
    _release();
    if (fingers.isEmpty &&
        mode == Mode.pending &&
        tap &&
        _tapAllowed &&
        ms - _first <= tapMs &&
        _peak <= 2) {
      emit({'type': 'click', 'button': _peak == 2 ? 'right' : 'left'});
      if (_peak == 1 && !_second) {
        _lastTap = ms;
        _tapAt = _base;
      }
    }
  }

  void _release() {
    if (mode == Mode.dragging) {
      mode = Mode.blocked;
      emit({'type': 'button_up', 'button': 'left'});
    }
  }

  void cancel() {
    _release();
    _lastTap = null;
    fingers.clear();
    mode = Mode.blocked;
  }
}

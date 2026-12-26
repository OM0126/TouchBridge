import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

const defaults = <String, Object>{
  'speed': 1.0,
  'wheel': 3.0,
  'tapMs': 220.0,
  'tap': true,
  'natural': true,
  'acceleration': true,
  'momentum': true,
  'smartZoom': false,
  'four': true,
  'haptics': true,
  'strong': false,
  'awake': true,
  'auto': true,
  'threeDrag': false,
  'pad': 'Graphite',
  'pinch': true,
  'swipes': true,
};
final storage = Provider<SharedPreferences>(
  (ref) => throw StateError('Storage not initialized'),
);
final preferences = NotifierProvider<Preferences, Map<String, Object>>(
  Preferences.new,
);

class Preferences extends Notifier<Map<String, Object>> {
  @override
  Map<String, Object> build() {
    final prefs = ref.read(storage);
    return {
      for (final entry in defaults.entries)
        entry.key: prefs.get(entry.key) ?? entry.value,
    };
  }

  Future<void> update(String key, Object value) async {
    state = {...state, key: value};
    final prefs = ref.read(storage);
    switch (value) {
      case bool v:
        await prefs.setBool(key, v);
      case double v:
        await prefs.setDouble(key, v);
      case String v:
        await prefs.setString(key, v);
    }
  }

  Future<void> reset() async {
    for (final entry in defaults.entries) {
      await update(entry.key, entry.value);
    }
  }
}

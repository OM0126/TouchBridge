import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:touchbridge/core/network/bridge.dart';
import 'package:touchbridge/providers/preferences.dart';
import 'package:touchbridge/screens/trackpad_screen.dart';

class RecordingBridge extends Bridge {
  final events = <Packet>[];
  @override
  void send(Packet event) => events.add(event);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('pairing material is never persisted as a trusted device', () {
    final t = Target('10.0.0.1', 8765, 'a' * 64, 'b' * 32);
    expect(t.save, throwsStateError);
  });

  test('preferences survive a new provider container and reset', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    ProviderContainer create() =>
        ProviderContainer(overrides: [storage.overrideWithValue(prefs)]);
    final first = create();
    await first.read(preferences.notifier).update('speed', 2.5);
    first.dispose();
    final next = create();
    expect(next.read(preferences)['speed'], 2.5);
    await next.read(preferences.notifier).reset();
    expect(next.read(preferences), defaults);
    next.dispose();
  });

  testWidgets(
    'raw multi-touch reaches the correct actions without settings clicks',
    (tester) async {
      final link = RecordingBridge();
      var opened = false;
      await tester.pumpWidget(
        MaterialApp(
          home: TrackpadScreen(link, {
            ...defaults,
            'haptics': false,
          }, () => opened = true),
        ),
      );
      await tester.tapAt(const Offset(70, 70));
      final a = await tester.startGesture(const Offset(120, 90), pointer: 2);
      final b = await tester.startGesture(const Offset(240, 90), pointer: 3);
      await a.up();
      await b.up();
      await tester.tap(find.byTooltip('Settings'));
      expect(opened, isTrue);
      expect(link.events.map((m) => m['button']), ['left', 'right']);
    },
  );
}

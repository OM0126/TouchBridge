import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:touchbridge/core/network/bridge.dart';
import 'package:touchbridge/providers/preferences.dart';
import 'package:touchbridge/screens/trackpad_screen.dart';
import 'package:touchbridge/screens/settings_screen.dart';
import 'package:touchbridge/screens/connection_screen.dart';

class RecordingBridge extends Bridge {
  final events = <Packet>[];
  @override
  void send(Packet event) => events.add(event);
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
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

  testWidgets('one tap selects the named computer', (tester) async {
    String? selected;
    await tester.pumpWidget(
      MaterialApp(
        home: ConnectionScreen(
          state: 'scanning',
          computers: const {'a': 'Studio PC'},
          target: null,
          connect: (id) => selected = id,
          cancel: () {},
          scan: () {},
          settings: () {},
        ),
      ),
    );
    await tester.tap(find.text('Studio PC'));
    expect(selected, 'a');
    expect(find.textContaining('QR'), findsNothing);
  });
  testWidgets('color selection persists on a narrow phone', (tester) async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    await tester.binding.setSurfaceSize(const Size(320, 540));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(
      ProviderScope(
        overrides: [storage.overrideWithValue(prefs)],
        child: MaterialApp(
          home: Scaffold(body: SettingsScreen('Office', () {})),
        ),
      ),
    );
    await tester.tap(find.byTooltip('Sage'));
    await tester.pumpAndSettle();
    expect(prefs.getString('pad'), 'Sage');
  });
}

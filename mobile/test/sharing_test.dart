import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:touchbridge/core/network/releases.dart';
import 'package:touchbridge/screens/share_screen.dart';
import 'package:touchbridge/screens/start_screen.dart';

void main() {
  test('discovery rejects old and malformed replies', () {
    final bytes = utf8.encode(
      jsonEncode({'name': 'Desktop', 'pin': 'a' * 64, 'reply': 'abcd1234'}),
    );
    expect(Computer.parse(bytes, 'abcd1234')?.name, 'Desktop');
    expect(Computer.parse(bytes, 'abcd1234')?.hd, isFalse);
    final hd = utf8.encode(
      jsonEncode({
        'name': 'PC',
        'reply': 'abcd1234',
        'pin': 'a' * 64,
        'hd': true,
      }),
    );
    expect(Computer.parse(hd, 'abcd1234')?.hd, isTrue);
    expect(Computer.parse(bytes, 'old'), isNull);
    expect(Computer.parse([255, 13], 'abcd1234'), isNull);
    expect(Computer.parse(List.filled(513, 32), 'abcd1234'), isNull);
  });
  test('updates require a newer published build and a digest', () {
    Map release(String tag, {bool draft = false, String? digest}) => {
      'tag_name': tag,
      'draft': draft,
      'assets': [
        {
          'name': apkName,
          'state': 'uploaded',
          'digest': digest ?? 'sha256:${"f" * 64}',
        },
      ],
    };
    expect(
      findUpdate([
        release('preview-0.3.0'),
        release('v1.2.0', draft: true),
        release('v9.2.1', digest: 'invalid'),
      ]),
      isNull,
    );
    final newer = findUpdate([
      release('v0.4.0'),
      release('preview-0.10.0'),
      release('v1.0.0/x'),
    ]);
    expect(newer?.version, '0.10.0');
  });
  testWidgets('home offers two choices without opening Bluetooth', (
    tester,
  ) async {
    final messenger =
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    const bt = MethodChannel('touchbridge/bluetooth');
    final calls = <String>[];
    messenger.setMockMethodCallHandler(bt, (call) async {
      calls.add(call.method);
      return null;
    });
    await tester.binding.setSurfaceSize(const Size(320, 540));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(const MaterialApp(home: StartScreen()));
    await tester.pump();
    expect(find.text('Mouse'), findsOneWidget);
    expect(find.text('Share screen'), findsOneWidget);
    expect(calls, isEmpty);
  });
  testWidgets('approved sharing offers optional audio and a stop control', (
    tester,
  ) async {
    const share = MethodChannel('touchbridge/share');
    final messenger =
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    final calls = <String>[];
    messenger.setMockMethodCallHandler(share, (call) async {
      calls.add(call.method);
      if (call.method == 'audioAvailable') return true;
      return null;
    });
    Future<void> emit(String name, String value) async {
      await messenger.handlePlatformMessage(
        share.name,
        share.codec.encodeMethodCall(MethodCall(name, value)),
        (_) {},
      );
      await tester.pump();
    }

    await tester.pumpWidget(const MaterialApp(home: ShareScreen()));
    await tester.pump();
    await emit('code', '002134');
    expect(find.text('Start sharing'), findsNothing);
    await emit('approved', '');
    expect(find.text('002134'), findsOneWidget);
    expect(find.text('Share media audio'), findsOneWidget);
    await tester.tap(find.text('Start sharing'));
    await tester.pump();
    expect(calls, contains('start'));
    await emit('active', '');
    await tester.tap(find.text('Stop sharing'));
    await tester.pump();
    expect(calls, contains('stop'));
    await tester.pumpWidget(const SizedBox());
  });
}

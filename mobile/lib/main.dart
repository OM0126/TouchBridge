import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wakelock_plus/wakelock_plus.dart';

import 'core/network/bridge.dart';
import 'providers/preferences.dart';
import 'screens/connection_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/trackpad_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  runApp(
    ProviderScope(
      overrides: [storage.overrideWithValue(prefs)],
      child: const TouchBridge(),
    ),
  );
}

class TouchBridge extends StatelessWidget {
  const TouchBridge({super.key});

  @override
  Widget build(BuildContext context) {
    ThemeData theme(Brightness brightness) {
      final dark = brightness == Brightness.dark;
      final ink = dark ? const Color(0xfff4f4f2) : const Color(0xff202020);
      final paper = dark ? const Color(0xff191919) : const Color(0xfff7f7f5);
      return ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: ink,
          brightness: brightness,
          dynamicSchemeVariant: DynamicSchemeVariant.monochrome,
          surface: paper,
          primary: ink,
          onPrimary: paper,
        ),
        scaffoldBackgroundColor: paper,
        appBarTheme: AppBarTheme(
          backgroundColor: paper,
          surfaceTintColor: Colors.transparent,
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            minimumSize: const Size.fromHeight(54),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(16),
            ),
          ),
        ),
      );
    }

    return MaterialApp(
      title: 'TouchBridge',
      debugShowCheckedModeBanner: false,
      theme: theme(Brightness.light),
      darkTheme: theme(Brightness.dark),
      home: const Home(),
    );
  }
}

class Home extends ConsumerStatefulWidget {
  const Home({super.key});
  @override
  ConsumerState<Home> createState() => _Home();
}

class _Home extends ConsumerState<Home> with WidgetsBindingObserver {
  static const bluetooth = MethodChannel('touchbridge/bluetooth');
  final computers = <String, String>{};
  String state = 'scanning';
  String? target;
  Bridge? link;
  Timer? watchdog;
  bool foreground = true, auto = true;
  Timer? retry;
  int attempts = 0;
  bool sheetOpen = false;
  int scanId = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    bluetooth.setMethodCallHandler(_event);
    _scan();
  }

  Future<void> _scan() async {
    retry?.cancel();
    final id = ++scanId;
    setState(() {
      computers.clear();
      state = 'scanning';
    });
    try {
      final result = await bluetooth.invokeMethod<String>('scan');
      if (mounted && id == scanId && target == null) {
        setState(() => state = result ?? 'idle');
      }
    } on PlatformException {
      if (mounted && id == scanId) setState(() => state = 'off');
    }
  }

  Future<void> _event(MethodCall call) async {
    if (!mounted) return;
    switch (call.method) {
      case 'device':
        final item = call.arguments as Map;
        final id = item['id'] as String;
        if (target != null || !foreground) return;
        setState(() => computers[id] = item['name'] as String);
        if (auto &&
            ref.read(preferences)['auto'] == true &&
            foreground &&
            target == null &&
            item['paired'] == true &&
            ref.read(storage).getString('lastComputer') == id) {
          _connect(id);
        }
      case 'connected':
        if (target != null) setState(() => state = 'allow');
      case 'frame':
        final bridge = link;
        if (bridge == null) return;
        final first = !bridge.connected;
        try {
          bridge.receive(call.arguments as String);
        } on FormatException {
          _stop('failed');
          return;
        }
        _timeout(3);
        if (first) {
          attempts = 0;
          if (!foreground) {
            _stop();
            return;
          }
          unawaited(ref.read(storage).setString('lastComputer', target!));
          unawaited(
            WakelockPlus.toggle(enable: ref.read(preferences)['awake'] == true),
          );
          setState(() => state = 'active');
        }
      case 'closed':
        if (target == null) return;
        final reconnect = state == 'active' || attempts > 0;
        _stop('failed');
        if (reconnect &&
            foreground &&
            attempts < 3 &&
            ref.read(preferences)['auto'] == true) {
          retry = Timer(Duration(seconds: 1 << attempts++), () {
            if (!mounted || !foreground || target != null) return;
            auto = true;
            _scan();
          });
        }
      case 'off':
        _stop('off');
      case 'finished':
        if (state == 'scanning') setState(() => state = 'idle');
    }
  }

  void _timeout(int seconds) {
    watchdog?.cancel();
    watchdog = Timer(Duration(seconds: seconds), () => _stop('failed'));
  }

  Future<void> _connect(String id) async {
    retry?.cancel();
    auto = false;
    scanId++;
    setState(() {
      state = 'connecting';
      target = id;
    });
    final bridge = link = Bridge(
      write: (raw) => bluetooth.invokeMethod<void>('write', raw),
      lost: () => _stop('failed'),
    );
    _timeout(90);
    try {
      await bluetooth.invokeMethod<void>('connect', id);
    } on PlatformException {
      if (link == bridge) _stop('failed');
    }
  }

  void _stop([String next = 'idle']) {
    retry?.cancel();
    if (sheetOpen && Navigator.canPop(context)) {
      sheetOpen = false;
      Navigator.pop(context);
    }
    scanId++;
    watchdog?.cancel();
    link?.close();
    link = null;
    auto = false;
    unawaited(bluetooth.invokeMethod<void>('close'));
    unawaited(WakelockPlus.disable());
    setState(() {
      target = null;
      state = next;
    });
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState next) {
    if (next == AppLifecycleState.paused) {
      foreground = false;
      if (state == 'active') {
        _stop();
        auto = true;
      }
    } else if (next == AppLifecycleState.resumed && !foreground) {
      foreground = true;
      if (target == null) _scan();
    }
  }

  @override
  void dispose() {
    retry?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    bluetooth.setMethodCallHandler(null);
    watchdog?.cancel();
    link?.close();
    unawaited(bluetooth.invokeMethod<void>('close'));
    unawaited(WakelockPlus.disable());
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (state == 'active') {
      return TrackpadScreen(link!, ref.watch(preferences), () {
        final name = computers[target] ?? 'Computer';
        sheetOpen = true;
        showModalBottomSheet<void>(
          context: context,
          showDragHandle: true,
          isScrollControlled: true,
          useSafeArea: true,
          builder: (_) => SettingsScreen(name, _stop),
        ).whenComplete(() => sheetOpen = false);
      });
    }
    return ConnectionScreen(
      state: state,
      computers: computers,
      target: target,
      connect: _connect,
      cancel: _stop,
      scan: _scan,
      settings: () => bluetooth.invokeMethod<void>(
        state == 'denied' ? 'permissions' : 'settings',
      ),
    );
  }
}

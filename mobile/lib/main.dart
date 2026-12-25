import 'dart:async';
import 'dart:io';

import 'package:device_info_plus/device_info_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:wakelock_plus/wakelock_plus.dart';

import 'core/network/bridge.dart';
import 'providers/preferences.dart';
import 'screens/connection_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/splash_screen.dart';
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

class TouchBridge extends ConsumerWidget {
  const TouchBridge({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ThemeData theme(Brightness b) => ThemeData(
      brightness: b,
      colorSchemeSeed: const Color(0xff69dabb),
      scaffoldBackgroundColor: b == Brightness.dark
          ? const Color(0xff141517)
          : null,
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(minimumSize: const Size(48, 56)),
      ),
    );
    return MaterialApp(
      title: 'TouchBridge',
      debugShowCheckedModeBanner: false,
      theme: theme(Brightness.light),
      darkTheme: theme(Brightness.dark),
      themeMode: ThemeMode.values.byName(
        ref.watch(preferences)['theme'] as String,
      ),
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
  final vault = const FlutterSecureStorage();
  List<Target> saved = [];
  Bridge? link;
  Timer? retry;
  bool splash = true, busy = false, active = false, background = false;
  String status = 'Start the server on your PC, then scan its pairing code.';
  String phone = 'Android phone';
  int failures = 0;
  bool resumeSession = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _load();
  }

  Future<void> _load() async {
    await Future<void>.delayed(const Duration(milliseconds: 650));
    try {
      final model = (await DeviceInfoPlugin().androidInfo).model
          .replaceAll(RegExp("[^A-Za-z0-9 ._()'-]"), '')
          .trim();
      if (RegExp('^[a-zA-Z0-9]').hasMatch(model)) {
        phone = model.substring(0, model.length.clamp(1, 48));
      }
    } catch (_) {}
    try {
      saved =
          (await vault.read(key: 'devices'))
              ?.split('\n')
              .where((s) => s.isNotEmpty)
              .map((s) => Target.parse(s, saved: true))
              .toList() ??
          [];
    } catch (_) {
      status = 'Secure storage unavailable. Check Android security settings.';
    }
    if (!mounted) return;
    setState(() => splash = false);
    _resume();
  }

  void _resume() {
    if (!background &&
        saved.isNotEmpty &&
        ref.read(preferences)['auto'] == true &&
        link == null) {
      _connect(saved.first);
    }
  }

  Future<void> _save() async {
    try {
      await vault.write(
        key: 'devices',
        value: saved.map((s) => s.save()).join('\n'),
      );
    } catch (_) {
      if (mounted) {
        _stop('Secure storage failed. Revoke this phone on the desktop.');
      }
    }
  }

  void _forget(Target t) {
    saved.removeWhere((v) => t.fingerprint == v.fingerprint);
    _stop('Computer forgotten on this phone.');
    _save();
  }

  void _stop([String text = 'Disconnected.']) {
    retry?.cancel();
    retry = null;
    link?.close();
    link = null;
    WakelockPlus.disable();
    setState(() {
      busy = active = false;
      status = text;
    });
  }

  Future<void> _connect(Target target) async {
    if (background || !mounted) return;
    final bridge = Bridge();
    retry?.cancel();
    retry = null;
    link?.close();
    link = bridge;
    setState(() {
      busy = true;
      active = false;
      status = 'Connecting to ${target.host}…';
    });
    String reason = 'Connection lost. Check Wi-Fi and the desktop server.';
    var again = true;
    try {
      await bridge.run(
        target,
        phone,
        (paired) {
          if (!mounted || bridge != link) return;
          target = paired;
          failures = 0;
          saved = [
            paired,
            ...saved.where((e) => e.fingerprint != paired.fingerprint),
          ];
          _save();
          WakelockPlus.toggle(enable: ref.read(preferences)['awake'] == true);
          setState(() {
            active = true;
            busy = false;
          });
        },
        awaitingApproval: () {
          if (mounted && bridge == link) {
            setState(() => status = 'Approve this phone on the desktop.');
          }
        },
      );
    } on HandshakeException {
      reason = 'Cannot verify the computer. Check the fingerprint and device clocks.';
      again = false;
    } on BridgeError catch (e) {
      reason = e.message;
      again = false;
    } on FormatException {
      reason = 'Incompatible desktop response.';
      again = false;
    } on TimeoutException {
      reason = target.unreachable;
    } on IOException {
      reason = target.unreachable;
    } catch (_) {
      reason = 'Connection failed. Check the PC and scan a new pairing code.';
    }
    if (!mounted || link != bridge) return;
    _stop(reason);
    if (again &&
        target.paired &&
        !background &&
        ref.read(preferences)['auto'] == true) {
      final delay = backoff(failures++);
      setState(() {
        status = '$reason Retrying in ${delay.inSeconds}s.';
        busy = true;
      });
      retry = Timer(delay, () => _connect(target));
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused) {
      background = true;
      resumeSession = active || retry != null;
      if (link != null || retry != null) _stop();
    } else if (state == AppLifecycleState.resumed && background) {
      background = false;
      if (resumeSession) _resume();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    retry?.cancel();
    link?.close();
    WakelockPlus.disable();
    super.dispose();
  }

  void _settings() {
    final current = active ? saved.first : null;
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => SettingsScreen(
          disconnect: current == null ? null : () => _stop(),
          forget: current == null ? null : () => _forget(current),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    ref.listen(preferences, (previous, next) {
      if (active) WakelockPlus.toggle(enable: next['awake'] == true);
      if (next['auto'] == false && retry != null) _stop();
    });
    if (splash) return const SplashScreen();
    if (active) return TrackpadScreen(link!, ref.watch(preferences), _settings);
    return ConnectionScreen(
      status: status,
      busy: busy,
      saved: saved,
      connect: _connect,
      settings: _settings,
      cancel: _stop,
      forget: _forget,
    );
  }
}

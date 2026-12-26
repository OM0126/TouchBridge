import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:wakelock_plus/wakelock_plus.dart';

import '../core/network/bridge.dart';
import '../core/network/local_link.dart';
import '../providers/preferences.dart';
import 'settings_screen.dart';
import 'trackpad_screen.dart';

class LocalMouse extends ConsumerStatefulWidget {
  const LocalMouse({super.key});
  @override
  ConsumerState<LocalMouse> createState() => _LocalMouseState();
}

class _LocalMouseState extends ConsumerState<LocalMouse>
    with WidgetsBindingObserver {
  late final TextEditingController address;
  LocalLink? client;
  Bridge? bridge;
  Timer? timer;
  String? code, error;
  bool sheet = false;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    address = TextEditingController(
      text: ref.read(storage).getString('lastWifi') ?? '',
    );
  }

  void _reset() {
    client?.close();
    bridge?.close();
    client = null;
    bridge = null;
    timer?.cancel();
    code = null;
    unawaited(WakelockPlus.disable());
  }

  void stop([String? reason]) {
    if (sheet && Navigator.canPop(context)) Navigator.pop(context);
    sheet = false;
    _reset();
    if (mounted) setState(() => error = reason);
  }

  void connect() {
    if (client != null) return;
    final ip = address.text.trim();
    if (!privateAddress(ip)) {
      setState(
        () => error = 'Enter the local IPv4 address shown by TouchBridge.',
      );
      return;
    }
    FocusScope.of(context).unfocus();
    void failed() => stop(
      'Unable to connect. Check the network and select Wi-Fi mouse on your computer.',
    );
    final link = LocalLink((value) => setState(() => code = value), (line) {
      final first = !bridge!.connected;
      bridge!.receive(line);
      timer?.cancel();
      timer = Timer(const Duration(seconds: 3), failed);
      if (first) {
        unawaited(ref.read(storage).setString('lastWifi', ip));
        unawaited(
          WakelockPlus.toggle(enable: ref.read(preferences)['awake'] == true),
        );
        setState(() {});
      }
    }, failed);
    bridge = Bridge(transport: link.write, lost: failed);
    timer = Timer(const Duration(seconds: 90), failed);
    setState(() {
      client = link;
      error = null;
    });
    unawaited(link.connect(ip));
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused && client != null) stop();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _reset();
    address.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (bridge?.connected == true) {
      return TrackpadScreen(bridge!, ref.watch(preferences), () {
        sheet = true;
        showModalBottomSheet<void>(
          context: context,
          showDragHandle: true,
          isScrollControlled: true,
          useSafeArea: true,
          builder: (_) => SettingsScreen('Wi-Fi mouse', stop),
        ).whenComplete(() => sheet = false);
      }, wifi: true);
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Wi-Fi mouse')),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(28),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(Icons.mouse_outlined, size: 48),
                  const SizedBox(height: 24),
                  if (client == null) ...[
                    const Text(
                      'On the same Wi-Fi, select Wi-Fi mouse on your computer and enter the address it shows.',
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 24),
                    TextField(
                      controller: address,
                      keyboardType: TextInputType.url,
                      autocorrect: false,
                      decoration: const InputDecoration(
                        labelText: 'Computer address',
                        border: OutlineInputBorder(),
                      ),
                      onSubmitted: (_) => connect(),
                    ),
                    if (error != null)
                      Padding(
                        padding: const EdgeInsets.only(top: 16),
                        child: Text(error!),
                      ),
                    const SizedBox(height: 18),
                    FilledButton(
                      onPressed: connect,
                      child: const Text('Connect'),
                    ),
                  ] else ...[
                    if (code == null)
                      const Center(child: CircularProgressIndicator())
                    else ...[
                      Text(
                        code!,
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          fontSize: 36,
                          letterSpacing: 5,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 12),
                      const Text(
                        'Only allow mouse control on the computer if this code matches.',
                        textAlign: TextAlign.center,
                      ),
                    ],
                    const SizedBox(height: 24),
                    TextButton(onPressed: stop, child: const Text('Cancel')),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

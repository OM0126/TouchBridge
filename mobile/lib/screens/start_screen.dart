import 'dart:async';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../core/network/releases.dart';
import 'local_mouse.dart';
import 'mouse_screen.dart';
import 'share_screen.dart';

class StartScreen extends StatefulWidget {
  const StartScreen({super.key});
  @override
  State<StartScreen> createState() => _StartScreenState();
}

class _StartScreenState extends State<StartScreen> {
  Upgrade? update;
  bool downloading = false;
  @override
  void initState() {
    super.initState();
    if (Platform.isIOS) return;
    unawaited(
      checkUpdates().then((value) {
        if (mounted && value != null) setState(() => update = value);
      }),
    );
  }

  Future<void> install() async {
    if (downloading || update == null) return;
    setState(() => downloading = true);
    try {
      await const MethodChannel('touchbridge/updates').invokeMethod<void>(
        'install',
        {'tag': update!.tag, 'digest': update!.digest},
      );
    } on PlatformException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              e.code == 'permission'
                  ? 'Allow installs from TouchBridge, then tap Update again.'
                  : 'Could not verify or open the update. Try again later.',
            ),
          ),
        );
      }
    } finally {
      if (mounted) setState(() => downloading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    Widget option(
      IconData icon,
      String title,
      String subtitle,
      Widget page,
      bool primary,
    ) {
      final ink = primary ? colors.onPrimary : colors.onSurface;
      return Material(
        color: primary ? colors.primary : colors.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(24),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () => Navigator.push(
            context,
            MaterialPageRoute<void>(builder: (_) => page),
          ),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 26),
            child: Row(
              children: [
                Icon(icon, size: 32, color: ink),
                const SizedBox(width: 20),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: TextStyle(
                          fontSize: 21,
                          fontWeight: FontWeight.w600,
                          color: ink,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        subtitle,
                        style: TextStyle(
                          color: ink.withValues(alpha: .77),
                          fontSize: 14,
                        ),
                      ),
                    ],
                  ),
                ),
                Icon(Icons.chevron_right_rounded, color: ink),
              ],
            ),
          ),
        ),
      );
    }

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(Icons.crop_landscape_rounded, size: 44),
                  const SizedBox(height: 10),
                  const Text(
                    'TouchBridge',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 34,
                      fontWeight: FontWeight.w600,
                      letterSpacing: -1.2,
                    ),
                  ),
                  const SizedBox(height: 44),
                  option(
                    Icons.mouse_outlined,
                    'Mouse',
                    Platform.isIOS ? 'Wi-Fi trackpad' : 'Bluetooth trackpad',
                    Platform.isIOS ? const LocalMouse() : const MouseScreen(),
                    true,
                  ),
                  const SizedBox(height: 14),
                  option(
                    Icons.cast_rounded,
                    'Share screen',
                    Platform.isIOS
                        ? 'AirPlay mirroring'
                        : 'Same Wi-Fi as your PC',
                    Platform.isIOS ? const AirPlayGuide() : const ShareScreen(),
                    false,
                  ),
                  if (update != null) ...[
                    const SizedBox(height: 20),
                    TextButton(
                      onPressed: downloading ? null : install,
                      child: Text(
                        downloading
                            ? 'Downloading update…'
                            : 'Update available · Update to ${update!.version}',
                      ),
                    ),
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

class AirPlayGuide extends StatelessWidget {
  const AirPlayGuide({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Share screen')),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(28),
        children: [
          const Icon(Icons.airplay, size: 56),
          const SizedBox(height: 28),
          Text(
            'Mirror with AirPlay',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 22),
          const Text(
            '1. Join the same Wi-Fi. On Ubuntu, select iPhone mirroring in TouchBridge. On Mac, enable AirPlay Receiver. Windows needs a separate AirPlay receiver.',
          ),
          const SizedBox(height: 18),
          const Text(
            '2. Swipe down from the top-right corner to open Control Center. Tap Screen Mirroring and select your computer.',
          ),
          const SizedBox(height: 18),
          const Text(
            '3. Enter the code shown on the computer. Use Stop Mirroring in Control Center to finish.',
          ),
        ],
      ),
    ),
  );
}

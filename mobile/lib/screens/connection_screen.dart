import 'local_mouse.dart';

import 'package:material_ui/material_ui.dart';

class ConnectionScreen extends StatelessWidget {
  const ConnectionScreen({
    super.key,
    required this.state,
    required this.computers,
    required this.target,
    required this.connect,
    required this.cancel,
    required this.scan,
    required this.settings,
  });
  final Map<String, String> computers;
  final String state;
  final String? target;
  final ValueChanged<String> connect;
  final VoidCallback cancel, scan, settings;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final secondary = theme.colorScheme.onSurfaceVariant;
    final scanning = state == 'scanning';
    final busy = target != null;
    final help = switch (state) {
      'off' => 'Turn Bluetooth on, then come back here.',
      'missing' => 'This phone needs Bluetooth to use TouchBridge.',
      'denied' => 'Allow nearby device access to find your computer.',
      'connecting' => 'Confirm the Bluetooth pairing if asked.',
      'allow' => 'Allow this phone on your computer.',
      'failed' => 'Open TouchBridge on your computer and try again.',
      _ =>
        computers.isEmpty
            ? 'Open TouchBridge on your computer and keep Bluetooth on.'
            : 'Tap your computer to connect.',
    };
    return Scaffold(
      appBar: Navigator.canPop(context)
          ? AppBar(
              title: const Text('Mouse'),
              actions: [
                if (!busy)
                  TextButton(
                    onPressed: () => Navigator.pushReplacement(
                      context,
                      MaterialPageRoute<void>(
                        builder: (_) => const LocalMouse(),
                      ),
                    ),
                    child: const Text('Wi-Fi mouse'),
                  ),
              ],
            )
          : null,
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 480),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(28, 28, 28, 22),
                    children: [
                      if (!Navigator.canPop(context))
                        Row(
                          children: [
                            const Icon(Icons.crop_landscape_rounded, size: 23),
                            const SizedBox(width: 9),
                            const Text(
                              'TouchBridge',
                              style: TextStyle(
                                fontWeight: FontWeight.w600,
                                fontSize: 17,
                                letterSpacing: -0.5,
                              ),
                            ),
                            const Spacer(),
                            Icon(Icons.bluetooth, color: secondary, size: 21),
                          ],
                        ),
                      SizedBox(
                        height: MediaQuery.sizeOf(context).height < 500
                            ? 22
                            : 58,
                      ),
                      Text(
                        busy
                            ? computers[target] ?? 'Connecting'
                            : 'Choose a computer',
                        style: const TextStyle(
                          fontSize: 33,
                          fontWeight: FontWeight.w600,
                          height: 1.12,
                          letterSpacing: -1.2,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        help,
                        style: TextStyle(
                          color: secondary,
                          fontSize: 16,
                          height: 1.45,
                        ),
                      ),
                      const SizedBox(height: 28),
                      if (!busy && state != 'off' && state != 'denied')
                        for (final item in computers.entries) ...[
                          ListTile(
                            contentPadding: EdgeInsets.zero,
                            minVerticalPadding: 18,
                            leading: const Icon(Icons.laptop_mac_outlined),
                            title: Text(
                              item.value,
                              style: const TextStyle(
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                            trailing: const Icon(Icons.chevron_right_rounded),
                            onTap: () => connect(item.key),
                          ),
                          const Divider(height: 1, thickness: 0.5),
                        ],
                      if (busy || scanning)
                        Padding(
                          padding: const EdgeInsets.only(top: 18),
                          child: Row(
                            children: [
                              const SizedBox.square(
                                dimension: 16,
                                child: CircularProgressIndicator(
                                  strokeWidth: 1.6,
                                ),
                              ),
                              const SizedBox(width: 12),
                              Text(
                                busy ? 'Connecting…' : 'Looking nearby…',
                                style: TextStyle(color: secondary),
                              ),
                            ],
                          ),
                        ),
                    ],
                  ),
                ),
                if (!scanning && state != 'missing')
                  Padding(
                    padding: const EdgeInsets.fromLTRB(28, 8, 28, 24),
                    child: busy
                        ? OutlinedButton(
                            onPressed: cancel,
                            child: const Text('Cancel'),
                          )
                        : FilledButton(
                            onPressed: state == 'off' || state == 'denied'
                                ? settings
                                : scan,
                            child: Text(switch (state) {
                              'off' => 'Bluetooth settings',
                              'denied' => 'Allow access',
                              _ => 'Search again',
                            }),
                          ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

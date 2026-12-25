import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:nsd/nsd.dart';

import '../core/network/bridge.dart';
import 'splash_screen.dart';

class ConnectionScreen extends StatefulWidget {
  final String status;
  final bool busy;
  final List<Target> saved;
  final ValueChanged<Target> connect;
  final VoidCallback settings, cancel;
  final ValueChanged<Target> forget;
  const ConnectionScreen({
    super.key,
    required this.status,
    required this.busy,
    required this.saved,
    required this.connect,
    required this.settings,
    required this.cancel,
    required this.forget,
  });
  @override
  State<ConnectionScreen> createState() => _Connection();
}

class _Connection extends State<ConnectionScreen> {
  Discovery? discovery;
  String? problem;
  @override
  void initState() {
    super.initState();
    _discover();
  }

  Future<void> _discover() async {
    try {
      final d = await startDiscovery(
        '_touchbridge._tcp',
        ipLookupType: IpLookupType.v4,
      );
      if (!mounted) {
        await stopDiscovery(d);
        return;
      }
      discovery = d;
      d.addListener(_refresh);
      _refresh();
    } catch (_) {
      if (mounted) {
        setState(
          () => problem = 'Discovery unavailable. Use the desktop code or IP.',
        );
      }
    }
  }

  void _refresh() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    final d = discovery;
    if (d != null) {
      d.removeListener(_refresh);
      unawaited(stopDiscovery(d).catchError((_) {}));
    }
    super.dispose();
  }

  Future<void> _scan() async {
    final code = await Navigator.push<String>(
      context,
      MaterialPageRoute(builder: (_) => const _Scan()),
    );
    if (!mounted || code == null) return;
    try {
      widget.connect(Target.parse(code));
    } catch (_) {
      setState(
        () => problem = 'Invalid code. Scan the code shown by TouchBridge.',
      );
    }
  }

  Future<void> _manual([String host = '', int port = 8765]) async {
    final result = await Navigator.push<Target>(
      context,
      MaterialPageRoute(builder: (_) => _Manual(host, port)),
    );
    if (mounted && result != null) widget.connect(result);
  }

  @override
  Widget build(BuildContext context) {
    final services = discovery?.services ?? <Service>[];
    return Scaffold(
      appBar: AppBar(
        title: const Text('TouchBridge'),
        actions: [
          IconButton(
            onPressed: widget.settings,
            tooltip: 'Settings',
            icon: const Icon(Icons.tune),
          ),
        ],
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 520),
            child: ListView(
              padding: const EdgeInsets.all(24),
              children: [
                const Align(alignment: Alignment.centerLeft, child: Mark()),
                const SizedBox(height: 28),
                const Text(
                  'Connect your computer',
                  style: TextStyle(
                    fontSize: 34,
                    fontWeight: FontWeight.w600,
                    letterSpacing: -1.3,
                    height: 1.08,
                  ),
                ),
                const SizedBox(height: 16),
                Text(widget.status),
                if (!widget.busy) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'On different networks? Connect both devices to Tailscale. '
                    'Choose Tailscale in PC Settings, start the server and scan its QR code. '
                    'Nearby computers only shows devices on local Wi-Fi.',
                  ),
                ],
                if (problem != null)
                  Text(
                    problem!,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                const SizedBox(height: 28),
                if (widget.busy) ...[
                  const LinearProgressIndicator(),
                  TextButton(
                    onPressed: widget.cancel,
                    child: const Text('Cancel'),
                  ),
                ] else ...[
                  FilledButton.icon(
                    onPressed: _scan,
                    icon: const Icon(Icons.qr_code_scanner),
                    label: const Text('Scan QR code'),
                  ),
                  TextButton(
                    onPressed: _manual,
                    child: const Text('Enter IP address'),
                  ),
                  if (widget.saved.isNotEmpty) ...[
                    const SizedBox(height: 20),
                    const Text('Paired computers'),
                    for (final t in widget.saved)
                      ListTile(
                        contentPadding: EdgeInsets.zero,
                        leading: const Icon(Icons.desktop_windows_outlined),
                        title: Text(t.host),
                        onTap: () => widget.connect(t),
                        trailing: IconButton(
                          tooltip: 'Forget computer',
                          onPressed: () => widget.forget(t),
                          icon: const Icon(Icons.delete_outline),
                        ),
                      ),
                  ],
                  const SizedBox(height: 20),
                  const Text('Nearby computers'),
                  if (services.isEmpty)
                    const Padding(
                      padding: EdgeInsets.only(top: 12),
                      child: Text('Looking on this Wi-Fi network…'),
                    ),
                  for (final s in services)
                    for (final ip in s.addresses ?? [])
                      if (localAddress(ip.address))
                        ListTile(
                          title: Text(s.name ?? ip.address),
                          subtitle: Text(ip.address),
                          onTap: () => _manual(ip.address, s.port ?? 8765),
                        ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Scan extends StatefulWidget {
  const _Scan();
  @override
  State<_Scan> createState() => _ScanState();
}

class _ScanState extends State<_Scan> {
  bool done = false;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Scan desktop code')),
    body: MobileScanner(
      errorBuilder: (context, error) => const Center(
        child: Text('Camera unavailable. Go back and enter the IP address.'),
      ),
      onDetect: (capture) {
        final code = capture.barcodes.firstOrNull?.rawValue;
        if (!done && mounted && code != null) {
          done = true;
          Navigator.pop(context, code);
        }
      },
    ),
  );
}

class _Manual extends StatefulWidget {
  final String host;
  final int port;
  const _Manual(this.host, this.port);
  @override
  State<_Manual> createState() => _Form();
}

class _Form extends State<_Manual> {
  late String host = widget.host;
  late String port = widget.port.toString();
  String pin = '', token = '';
  String? issue;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Manual pairing')),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const Text(
            'Copy the fingerprint and temporary token directly from your computer.',
          ),
          for (final entry in [
            'IP address',
            'Port',
            'SHA-256 fingerprint',
            'Pairing token',
          ].indexed)
            TextFormField(
              decoration: InputDecoration(labelText: entry.$2),
              autocorrect: false,
              enableSuggestions: false,
              initialValue: [host, port, pin, token][entry.$1],
              obscureText: entry.$1 == 3,
              onChanged: (v) {
                switch (entry.$1) {
                  case 0:
                    host = v;
                  case 1:
                    port = v;
                  case 2:
                    pin = v;
                  case 3:
                    token = v;
                }
              },
            ),
          if (issue != null) Text(issue!),
          const SizedBox(height: 24),
          FilledButton(
            onPressed: () {
              try {
                Navigator.pop(
                  context,
                  Target(
                    host.trim(),
                    int.parse(port),
                    pin.replaceAll(RegExp(r'\s+'), '').toLowerCase(),
                    token.trim().toLowerCase(),
                  ),
                );
              } catch (_) {
                setState(
                  () => issue = 'Check the LAN or Tailscale IPv4 address, port, 64-digit fingerprint and 32-digit token.',
                );
              }
            },
            child: const Text('Connect'),
          ),
        ],
      ),
    ),
  );
}

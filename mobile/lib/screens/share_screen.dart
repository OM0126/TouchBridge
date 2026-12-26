import '../core/network/local_link.dart';

import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

const port = 39634;

class Computer {
  final String name, pin;
  final bool hd;
  const Computer(this.name, this.pin, {this.hd = false});
  static Computer? parse(List<int> data, String challenge) {
    if (data.length > 512) return null;
    try {
      final json = jsonDecode(utf8.decode(data));
      if (json is! Map || json['reply'] != challenge) return null;
      final name = json['name'], pin = json['pin'];
      if (name is! String ||
          name.isEmpty ||
          name.length > 64 ||
          pin is! String ||
          !RegExp(r'^[0-9a-f]{64}$').hasMatch(pin)) {
        return null;
      }
      return Computer(name, pin, hd: json['hd'] == true);
    } catch (_) {
      return null;
    }
  }
}

class ShareScreen extends StatefulWidget {
  const ShareScreen({super.key});
  @override
  State<ShareScreen> createState() => _ShareScreenState();
}

class _ShareScreenState extends State<ShareScreen> {
  static const channel = MethodChannel('touchbridge/share');
  final computers = <String, Computer>{};
  RawDatagramSocket? discovery;
  Timer? timer;
  String phase = 'scan', message = '', code = '', name = '';
  bool audio = false, supportsAudio = false;
  int generation = 0;

  @override
  void initState() {
    super.initState();
    channel.setMethodCallHandler(_event);
    channel.invokeMethod<bool>('audioAvailable').then((v) {
      if (mounted) setState(() => supportsAudio = v == true);
    });
    _scan();
  }

  void _closeScan() {
    generation++;
    timer?.cancel();
    discovery?.close();
    discovery = null;
  }

  Future<void> _scan() async {
    _closeScan();
    final id = generation;
    setState(() {
      phase = 'scan';
      message = '';
      computers.clear();
    });
    final challenge = Random.secure()
        .nextInt(1 << 32)
        .toRadixString(16)
        .padLeft(8, '0');
    try {
      final socket = await RawDatagramSocket.bind(InternetAddress.anyIPv4, 0);
      if (!mounted || id != generation) {
        socket.close();
        return;
      }
      discovery = socket;
      socket.broadcastEnabled = true;
      socket.listen((event) {
        if (event != RawSocketEvent.read || !mounted || id != generation) {
          return;
        }
        final packet = socket.receive();
        if (packet == null || packet.port != port) return;
        final pc = Computer.parse(packet.data, challenge);
        final previous = computers[packet.address.address];
        if (pc != null &&
            (previous?.name != pc.name || previous?.pin != pc.pin)) {
          setState(() => computers[packet.address.address] = pc);
        }
      }, onError: (_) {});
      var targets = <String>[];
      Future<void> probe(int tick) async {
        if (tick % 3 == 0) {
          try {
            targets =
                await channel.invokeListMethod<String>('usbBroadcasts') ?? [];
          } on PlatformException {
            targets = [];
          } on MissingPluginException {
            targets = [];
          }
        }
        if (!mounted || id != generation) return;
        for (final target in {...targets, '255.255.255.255'}) {
          try {
            socket.send(
              ascii.encode('TB03 $challenge'),
              InternetAddress(target),
              port,
            );
          } on SocketException {
            // A cable can disappear while the other interface remains available.
          }
        }
      }

      unawaited(probe(0));
      timer = Timer.periodic(const Duration(seconds: 1), (t) {
        if (t.tick < 90) {
          unawaited(probe(t.tick));
          return;
        }
        _closeScan();
        if (mounted) setState(() => phase = 'idle');
      });
    } on SocketException {
      _closeScan();
      if (mounted) setState(() => phase = 'idle');
    }
  }

  Future<void> _event(MethodCall call) async {
    if (!mounted) return;
    setState(() {
      switch (call.method) {
        case 'code':
          code = call.arguments as String;
          phase = 'allow';
        case 'approved':
          phase = 'ready';
        case 'active':
          phase = 'active';
          message = call.arguments as String;
        case 'closed':
          phase = 'idle';
          message = call.arguments as String;
          code = '';
      }
    });
  }

  Future<void> direct() async {
    String value = '';
    final address = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Computer address'),
        content: TextField(
          autofocus: true,
          keyboardType: const TextInputType.numberWithOptions(decimal: true),
          decoration: const InputDecoration(hintText: 'Local IPv4 address'),
          onChanged: (s) => value = s.trim(),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, value),
            child: const Text('Connect'),
          ),
        ],
      ),
    );
    if (!mounted || address == null) return;
    if (!privateAddress(address)) {
      setState(
        () => message = 'Enter the local address shown on the computer.',
      );
      return;
    }
    _closeScan();
    final id = generation;
    setState(() {
      phase = 'connecting';
      name = address;
      message = '';
    });
    try {
      final pin = await certificatePin(address);
      if (!mounted || id != generation) return;
      computers[address] = Computer(address, pin, hd: true);
      await connect(address);
    } on Exception {
      if (mounted && id == generation) {
        setState(() {
          phase = 'idle';
          message = 'Check USB tethering or your local network and try again.';
        });
      }
    }
  }

  Future<void> connect(String ip) async {
    _closeScan();
    final pc = computers[ip]!;
    setState(() {
      name = pc.name;
      code = '';
      phase = 'connecting';
      message = '';
    });
    await channel.invokeMethod<void>('connect', {
      'ip': ip,
      'pin': pc.pin,
      'hd': pc.hd,
    });
  }

  Future<void> stop() async {
    _closeScan();
    await channel.invokeMethod<void>('stop');
    if (mounted) {
      setState(() {
        phase = 'idle';
        code = '';
        message = '';
      });
    }
  }

  @override
  void dispose() {
    _closeScan();
    channel.setMethodCallHandler(null);
    unawaited(channel.invokeMethod<void>('stop'));
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final choosing = phase == 'scan' || phase == 'idle';
    final active = phase == 'active';
    final hint = switch (phase) {
      'connecting' => 'Connecting…',
      'allow' =>
        'Check the code on your computer and choose Allow if it matches.',
      'ready' => 'Only share if this code matches your computer. Android will ask what to share.',
      'starting' => 'Choose what to share in the Android prompt.',
      'active' =>
        'Open the app you want to show. Protected video may appear black.',
      _ => 'Choose Share screen on your computer. Connect a USB data cable and enable USB tethering, or use the same Wi-Fi.',
    };
    return Scaffold(
      appBar: AppBar(title: const Text('Share screen')),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 480),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(26, 34, 26, 26),
              children: [
                Icon(
                  active ? Icons.cast_connected_rounded : Icons.cast_rounded,
                  size: 42,
                ),
                const SizedBox(height: 24),
                Text(
                  choosing
                      ? 'Choose a computer'
                      : active
                      ? 'Sharing with $name'
                      : name,
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.headlineMedium
                      ?.copyWith(fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 12),
                Text(
                  hint,
                  textAlign: TextAlign.center,
                  style: const TextStyle(height: 1.5),
                ),
                if (message.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(top: 16),
                    child: Text(message, textAlign: TextAlign.center),
                  ),
                const SizedBox(height: 26),
                if (choosing) ...[
                  for (final pc in computers.entries)
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      leading: const Icon(Icons.laptop_mac_outlined),
                      title: Text(pc.value.name),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () => connect(pc.key),
                    ),
                  if (phase == 'scan' && computers.isEmpty)
                    const Center(child: CircularProgressIndicator.adaptive())
                  else if (phase != 'scan')
                    OutlinedButton(
                      onPressed: _scan,
                      child: const Text('Search again'),
                    ),
                  TextButton(
                    onPressed: direct,
                    child: const Text('Enter computer address'),
                  ),
                ] else ...[
                  if (code.isNotEmpty && !active)
                    Text(
                      code,
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        fontSize: 36,
                        letterSpacing: 6,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  if (phase == 'ready') ...[
                    const SizedBox(height: 20),
                    if (supportsAudio)
                      SwitchListTile.adaptive(
                        contentPadding: EdgeInsets.zero,
                        title: const Text('Share media audio'),
                        subtitle: const Text(
                          'For apps that allow playback capture',
                        ),
                        value: audio,
                        onChanged: (v) => setState(() => audio = v),
                      ),
                    const SizedBox(height: 12),
                    FilledButton(
                      onPressed: () {
                        setState(() => phase = 'starting');
                        channel.invokeMethod<void>('start', audio);
                      },
                      child: const Text('Start sharing'),
                    ),
                  ],
                  const SizedBox(height: 20),
                  if (active)
                    FilledButton(
                      onPressed: stop,
                      child: const Text('Stop sharing'),
                    )
                  else
                    TextButton(onPressed: stop, child: const Text('Cancel')),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

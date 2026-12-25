import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../providers/preferences.dart';

class SettingsScreen extends ConsumerWidget {
  final VoidCallback? disconnect, forget;
  const SettingsScreen({super.key, this.disconnect, this.forget});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final p = ref.watch(preferences);
    final edit = ref.read(preferences.notifier);
    Widget toggle(String key, String label) => SwitchListTile.adaptive(
      title: Text(label),
      value: p[key] as bool,
      onChanged: (v) => edit.update(key, v),
    );
    Widget slider(String key, String label, double min, double max) => Column(
      children: [
        ListTile(
          title: Text(label),
          trailing: Text((p[key] as double).toStringAsFixed(1)),
        ),
        Slider(
          min: min,
          max: max,
          value: p[key] as double,
          onChanged: (v) => edit.update(key, v),
        ),
      ],
    );
    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: SafeArea(
        child: ListView(
          children: [
            slider('speed', 'Cursor sensitivity', 0.2, 4),
            toggle('acceleration', 'Cursor acceleration'),
            slider('wheel', 'Scroll sensitivity', 0.5, 12),
            toggle('natural', 'Natural scrolling'),
            toggle('tap', 'Tap to click'),
            if (p['tap'] == true)
              slider('tapMs', 'Tap duration (ms)', 120, 400),
            toggle('threeDrag', 'Three-finger drag'),
            toggle('haptics', 'Click feedback'),
            if (p['haptics'] == true) toggle('strong', 'Stronger vibration'),
            toggle('awake', 'Keep screen awake'),
            toggle('auto', 'Reconnect automatically'),
            ListTile(
              title: const Text('Appearance'),
              trailing: DropdownButton<String>(
                value: p['theme'] as String,
                items: const [
                  DropdownMenuItem(value: 'dark', child: Text('Dark')),
                  DropdownMenuItem(value: 'light', child: Text('Light')),
                  DropdownMenuItem(value: 'system', child: Text('System')),
                ],
                onChanged: (v) {
                  if (v != null) edit.update('theme', v);
                },
              ),
            ),
            ListTile(title: const Text('Reset settings'), onTap: edit.reset),
            if (disconnect != null)
              ListTile(
                title: const Text('Disconnect'),
                onTap: () {
                  Navigator.pop(context);
                  disconnect!();
                },
              ),
            if (forget != null)
              ListTile(
                title: const Text('Forget computer'),
                onTap: () {
                  Navigator.pop(context);
                  forget!();
                },
              ),
          ],
        ),
      ),
    );
  }
}

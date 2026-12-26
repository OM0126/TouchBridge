import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../providers/preferences.dart';
import '../core/theme/palette.dart';

class SettingsScreen extends ConsumerWidget {
  const SettingsScreen(this.name, this.disconnect, {super.key});
  final String name;
  final VoidCallback disconnect;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final p = ref.watch(preferences);
    final edit = ref.read(preferences.notifier);
    Widget toggle(String key, String title) => SwitchListTile.adaptive(
      contentPadding: EdgeInsets.zero,
      title: Text(title),
      value: p[key] as bool,
      onChanged: (value) => edit.update(key, value),
    );
    final text = Theme.of(context).textTheme;
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(24, 0, 24, 22),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    name,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: text.titleLarge,
                  ),
                ),
                IconButton(
                  tooltip: 'Done',
                  onPressed: () => Navigator.pop(context),
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
            const SizedBox(height: 16),
            Text('Trackpad color', style: text.titleSmall),
            const SizedBox(height: 10),
            Wrap(
              spacing: 4,
              runSpacing: 4,
              children: [
                for (final item in padColors.entries)
                  Semantics(
                    selected: item.key == p['pad'],
                    child: IconButton(
                      tooltip: item.key,
                      onPressed: () => edit.update('pad', item.key),
                      padding: const EdgeInsets.all(4),
                      icon: AnimatedContainer(
                        duration: const Duration(milliseconds: 150),
                        width: 39,
                        height: 39,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: item.value,
                          border: Border.all(
                            color: Theme.of(context).dividerColor,
                          ),
                        ),
                        child: item.key == p['pad']
                            ? Icon(
                                Icons.check_rounded,
                                color: padInk(item.value),
                                size: 21,
                              )
                            : null,
                      ),
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 22),
            Text('Pointer speed', style: text.titleSmall),
            Slider(
              value: p['speed'] as double,
              min: .2,
              max: 4,
              onChanged: (v) => edit.update('speed', v),
            ),
            toggle('haptics', 'Click feedback'),
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              title: const Text('Gestures'),
              children: [
                toggle('tap', 'Tap to click'),
                toggle('natural', 'Natural scrolling'),
                toggle('momentum', 'Momentum scrolling'),
                const Text('Scroll speed'),
                Slider(
                  value: p['wheel'] as double,
                  min: .5,
                  max: 7,
                  onChanged: (v) => edit.update('wheel', v),
                ),
                Text('Tap duration · ${(p["tapMs"] as double).round()} ms'),
                Slider(
                  value: p['tapMs'] as double,
                  min: 100,
                  max: 400,
                  divisions: 30,
                  onChanged: (v) => edit.update('tapMs', v),
                ),
                toggle('smartZoom', 'Two-finger double-tap zoom'),
                toggle('four', 'Four-finger gestures'),
                toggle('acceleration', 'Pointer acceleration'),
                toggle('pinch', 'Pinch to zoom'),
                toggle('swipes', 'Three-finger gestures'),
                if (p['swipes'] == true)
                  toggle('threeDrag', 'Drag instead of swipe'),
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 12),
                  child: Text(
                    'Tap two fingers to right-click. Slide them to scroll. Tap, hold the second touch and move to drag. Swipe four fingers to switch workspaces, pinch for overview or spread for the desktop. Shortcuts vary by computer.',
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            OutlinedButton(
              onPressed: disconnect,
              child: const Text('Disconnect'),
            ),
          ],
        ),
      ),
    );
  }
}

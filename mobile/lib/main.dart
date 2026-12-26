import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'providers/preferences.dart';

import 'screens/start_screen.dart';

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
      home: const StartScreen(),
    );
  }
}

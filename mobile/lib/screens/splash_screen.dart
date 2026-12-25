import 'package:material_ui/material_ui.dart';

class Mark extends StatelessWidget {
  const Mark({super.key});
  @override
  Widget build(BuildContext context) => Container(
    width: 54,
    height: 54,
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(17),
      color: const Color(0xff9ce6cf),
    ),
    child: const Stack(
      alignment: Alignment.center,
      children: [
        Icon(Icons.rounded_corner, color: Color(0xff132b25), size: 36),
        Positioned(
          left: 14,
          bottom: 14,
          child: DecoratedBox(
            decoration: BoxDecoration(
              color: Color(0xff132b25),
              shape: BoxShape.circle,
            ),
            child: SizedBox.square(dimension: 10),
          ),
        ),
      ],
    ),
  );
}

class SplashScreen extends StatelessWidget {
  const SplashScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    body: Center(
      child: TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: 1),
        duration: const Duration(milliseconds: 450),
        builder: (context, t, child) => Opacity(opacity: t, child: child),
        child: const Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Mark(),
            SizedBox(height: 18),
            Text(
              'TouchBridge',
              style: TextStyle(fontSize: 26, fontWeight: FontWeight.w600),
            ),
          ],
        ),
      ),
    ),
  );
}

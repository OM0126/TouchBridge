import 'package:material_ui/material_ui.dart';

const padColors = {
  'Graphite': Color(0xff202124),
  'Silver': Color(0xffe4e5e7),
  'Midnight': Color(0xff192e48),
  'Sage': Color(0xffa9c4b6),
  'Blush': Color(0xffecc0b7),
  'Lavender': Color(0xffc3bbdf),
};
Color padInk(Color surface) =>
    surface.computeLuminance() > .35 ? Colors.black : Colors.white;

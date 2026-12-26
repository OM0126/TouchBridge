import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:touchbridge/core/network/bridge.dart';

Future<void> main() async {
  final link = Bridge(write: stdout.writeln);
  stdout.writeln("started");
  await for (final line
      in stdin.transform(utf8.decoder).transform(const LineSplitter())) {
    final first = !link.connected;
    link.receive(line);
    if (first) {
      link.send({'type': 'move', 'dx': 0.5, 'dy': 1});
      link.send({'type': 'move', 'dx': 1.5, 'dy': 2});
      link.send({'type': 'click', 'button': 'left'});
      link.send({'type': 'button_down', 'button': 'left'});
      link.send({'type': 'move', 'dx': 3, 'dy': -1});
      link.send({'type': 'button_up', 'button': 'left'});
      link.send({'type': 'scroll', 'dx': 0, 'dy': 60});
    } else {
      link.send({'type': 'click', 'button': 'right'});
      link.close();
      break;
    }
  }
}

import 'dart:convert';
import 'dart:io';

const currentVersion = '0.5.0';
const releasePath = 'OM0126/TouchBridge';
const apkName = 'touchbridge-android-debug.apk';

class Upgrade {
  final String tag, digest;
  const Upgrade(this.tag, this.digest);
  String get version => tag.replaceFirst(RegExp(r'^(preview-|v)'), '');
}

bool newer(String a, String b) {
  final x = a.split('.').map(int.parse).toList();
  final y = b.split('.').map(int.parse).toList();
  for (int i = 0; i < 3; i++) {
    if (x[i] != y[i]) return x[i] > y[i];
  }
  return false;
}

Upgrade? findUpdate(List<dynamic> releases) {
  Upgrade? best;
  for (final r in releases) {
    if (r is! Map || r['draft'] != false || r['assets'] is! List) continue;
    final tag = r['tag_name'];
    if (tag is! String ||
        !RegExp(r'^(preview-|v)\d{1,5}\.\d{1,5}\.\d{1,5}$').hasMatch(tag)) {
      continue;
    }
    for (final file in r['assets']) {
      if (file is! Map ||
          file['name'] != apkName ||
          file['state'] != 'uploaded') {
        continue;
      }
      final digest = file['digest'];
      if (digest is! String ||
          !RegExp(r'^sha256:[0-9a-f]{64}$').hasMatch(digest)) {
        continue;
      }
      final next = Upgrade(tag, digest.substring(7));
      if (newer(next.version, best?.version ?? currentVersion)) best = next;
    }
  }
  return best;
}

Future<Upgrade?> checkUpdates() async {
  final http = HttpClient()..connectionTimeout = const Duration(seconds: 5);
  try {
    final request = await http.getUrl(
      Uri.https('api.github.com', '/repos/$releasePath/releases', {
        'per_page': '10',
      }),
    );
    request.headers.set('User-Agent', 'TouchBridge/$currentVersion');
    final response = await request.close().timeout(const Duration(seconds: 6));
    if (response.statusCode != 200) return null;
    final body = await response
        .transform(utf8.decoder)
        .join()
        .timeout(const Duration(seconds: 6));
    return findUpdate(jsonDecode(body) as List);
  } catch (_) {
    return null;
  } finally {
    http.close(force: true);
  }
}

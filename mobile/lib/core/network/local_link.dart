import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';

const receiverPort = 39634;

bool privateAddress(String value) {
  final ip = InternetAddress.tryParse(value);
  if (ip == null || ip.type != InternetAddressType.IPv4) return false;
  final octets = ip.rawAddress;
  return octets[0] == 10 ||
      (octets[0] == 172 && octets[1] >= 16 && octets[1] <= 31) ||
      (octets[0] == 192 && octets[1] == 168) ||
      (octets[0] == 169 && octets[1] == 254);
}

/// Obtain only the receiver's temporary certificate. This first handshake
/// is refused. No data is sent until a second connection pins the certificate.
/// Both devices must then compare a fresh code before granting input.
Future<String> certificatePin(String ip) async {
  if (!privateAddress(ip)) {
    throw const FormatException('Use a private IPv4 address');
  }
  String? pin;
  try {
    final socket = await SecureSocket.connect(
      ip,
      receiverPort,
      timeout: const Duration(seconds: 5),
      onBadCertificate: (cert) {
        pin = sha256.convert(cert.der).toString();
        return false;
      },
    );
    socket.destroy();
  } on HandshakeException {
    if (pin != null) return pin!;
  }
  throw const FormatException('Expected a TouchBridge certificate');
}

String matchCode(List<int> fingerprint, List<int> nonce, List<int> reply) {
  final hash = sha256.convert([...fingerprint, ...nonce, ...reply]).bytes;
  return (((hash[0] << 16) + (hash[1] << 8) + hash[2]) % 1000000)
      .toString()
      .padLeft(6, '0');
}

class LocalLink {
  LocalLink(this.onCode, this.onFrame, this.onClosed);
  final void Function(String) onCode, onFrame;
  final void Function() onClosed;
  SecureSocket? _socket;
  bool _closed = false;

  Future<void> connect(String ip) async {
    try {
      final pin = await certificatePin(ip);
      if (_closed) return;
      final socket = await SecureSocket.connect(
        ip,
        receiverPort,
        timeout: const Duration(seconds: 6),
        onBadCertificate: (cert) => sha256.convert(cert.der).toString() == pin,
      );
      _socket = socket;
      if (_closed) {
        socket.destroy();
        return;
      }
      final fingerprint = sha256.convert(socket.peerCertificate!.der);
      if (fingerprint.toString() != pin) throw const FormatException();
      socket.setOption(SocketOption.tcpNoDelay, true);
      final random = Random.secure();
      final nonce = List.generate(16, (_) => random.nextInt(256));
      socket.add([...ascii.encode('TBM4'), ...nonce]);
      final challenge = BytesBuilder();
      final line = BytesBuilder();
      await for (final data in socket) {
        if (_closed) break;
        for (final b in data) {
          if (challenge.length < 16) {
            challenge.addByte(b);
            if (challenge.length == 16) {
              onCode(matchCode(fingerprint.bytes, nonce, challenge.toBytes()));
            }
          } else if (b == 10) {
            onFrame(ascii.decode(line.takeBytes()));
          } else {
            if (line.length >= 2048 || b > 127) throw const FormatException();
            line.addByte(b);
          }
        }
      }
    } on Exception {
      // The caller displays one actionable retry message for link failures.
    } finally {
      final notify = !_closed;
      close();
      if (notify) onClosed();
    }
  }

  // IOSink.flush owns the sink until its future completes. The Bridge caps
  // outstanding writes and combines movement while an earlier send is busy.
  Future<void> _tail = Future.value();
  Future<void> write(String frame) => _tail = _tail.then((_) async {
    final socket = _socket;
    if (_closed || socket == null) throw const SocketException('Disconnected');
    socket.add(ascii.encode('$frame\n'));
    await socket.flush();
  });

  void close() {
    _closed = true;
    _socket?.destroy();
  }
}

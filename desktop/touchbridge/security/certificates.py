"""Private, per-installation TLS identity. Never log PEM data."""

import os
import ssl
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


def private_write(path: Path, data: bytes) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def identity(directory: Path) -> tuple[ssl.SSLContext, str]:
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    if directory.is_symlink() or directory.stat().st_mode & 0o077:
        raise PermissionError("Use a private configuration directory with mode 0700")
    path = directory / "identity.pem"
    if not path.exists():
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "TouchBridge")])
        now = datetime.now(UTC)
        cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=825))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("touchbridge.local")]), False)
            .sign(key, hashes.SHA256())
        )
        pem = serialization.Encoding.PEM
        private_write(
            path,
            cert.public_bytes(pem)
            + key.private_bytes(
                pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
            ),
        )
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise PermissionError("Protect identity.pem with mode 0600")
    cert = x509.load_pem_x509_certificate(path.read_bytes())
    if cert.not_valid_after_utc <= datetime.now(UTC):
        raise ValueError("Certificate expired. Rotate identity and pair again.")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(path)
    return context, cert.fingerprint(hashes.SHA256()).hex()

#!/usr/bin/env python3
"""Sign endpoints.json with the F6 feed-signing Ed25519 private key.

Usage (GitHub Actions):
    FEED_SIGNING_KEY_PEM=<PEM content> python3 sign_feed.py [endpoints.json]

Reads the private key (PEM, PKCS#8) from the FEED_SIGNING_KEY_PEM
environment variable, signs the exact bytes of endpoints.json, and
writes the base64 signature to endpoints.json.sig (same directory).
Verifies the signature with the matching public key before writing.

Local test:
    FEED_SIGNING_KEY_PEM="$(cat ~/.secrets/f6-feed-signing/private.pem)" python3 sign_feed.py
"""
import base64
import os
import sys

def main():
    feed_path = sys.argv[1] if len(sys.argv) > 1 else "endpoints.json"
    sig_path = os.path.join(os.path.dirname(os.path.abspath(feed_path)), "endpoints.json.sig")

    pem = os.environ.get("FEED_SIGNING_KEY_PEM", "")
    if not pem.strip():
        print("ERROR: FEED_SIGNING_KEY_PEM env var is empty", file=sys.stderr)
        return 1

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization

    priv = serialization.load_pem_private_key(pem.encode(), password=None)
    with open(feed_path, "rb") as f:
        data = f.read()
    sig = priv.sign(data)

    # Sanity-check: verify with the public key before writing.
    pub = priv.public_key()
    try:
        pub.verify(sig, data)
    except Exception as e:
        print(f"ERROR: self-verification failed: {e}", file=sys.stderr)
        return 1

    with open(sig_path, "w") as f:
        f.write(base64.b64encode(sig).decode())
    print(f"Signed {feed_path} ({len(data)} bytes) -> {sig_path} ({len(sig)}-byte sig, base64)")
    return 0

if __name__ == "__main__":
    sys.exit(main())

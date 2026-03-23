#!/usr/bin/env python3
"""Encrypt/decrypt ME-ANNA exact-recovery bundles with age-passphrase semantics."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import sys
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ME-ANNA exact recovery crypto helper")
    parser.add_argument("action", choices=["encrypt", "decrypt"])
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--passphrase-env", default="ME_ANNA_EXACT_RECOVERY_PASSPHRASE")
    parser.add_argument("--allow-test-stub", action="store_true")
    return parser.parse_args()


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def read_bytes(path: pathlib.Path) -> bytes:
    return path.read_bytes()


def write_bytes(path: pathlib.Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def use_test_stub(allow_test_stub: bool) -> bool:
    return allow_test_stub and coerce_text(os.environ.get("ME_ANNA_EXACT_RECOVERY_CRYPTO_STUB")).lower() in {"1", "true", "yes"}


def stub_encrypt(plain: bytes, passphrase: str) -> bytes:
    header = b"ME_ANNA_EXACT_RECOVERY_STUB_V1\n"
    return header + passphrase.encode("utf-8") + b"\n" + plain


def stub_decrypt(cipher: bytes, passphrase: str) -> bytes:
    header = b"ME_ANNA_EXACT_RECOVERY_STUB_V1\n"
    if not cipher.startswith(header):
        raise ValueError("stub ciphertext header missing")
    remainder = cipher[len(header):]
    stored_passphrase, _, payload = remainder.partition(b"\n")
    if stored_passphrase.decode("utf-8", errors="replace") != passphrase:
        raise ValueError("wrong passphrase")
    return payload


def load_pyrage() -> Any:
    try:
        import pyrage  # type: ignore
    except Exception as exc:  # pragma: no cover - exercised via failure path
        raise RuntimeError(
            "pyrage is not installed; install the exact-recovery crypto dependency first"
        ) from exc
    return pyrage


def encrypt_with_pyrage(plain: bytes, passphrase: str) -> bytes:
    pyrage = load_pyrage()
    return pyrage.passphrase.encrypt(plain, passphrase)


def decrypt_with_pyrage(cipher: bytes, passphrase: str) -> bytes:
    pyrage = load_pyrage()
    return pyrage.passphrase.decrypt(cipher, passphrase)


def main() -> int:
    args = parse_args()
    input_path = pathlib.Path(args.input).resolve()
    output_path = pathlib.Path(args.output).resolve()
    passphrase = coerce_text(os.environ.get(args.passphrase_env))
    if not passphrase:
        print(json.dumps({"status": "FAIL", "reason": f"missing passphrase in env {args.passphrase_env}"}))
        return 1
    if not input_path.exists():
        print(json.dumps({"status": "FAIL", "reason": f"input file missing: {input_path}"}))
        return 1
    try:
        source_bytes = read_bytes(input_path)
        if args.action == "encrypt":
            result = stub_encrypt(source_bytes, passphrase) if use_test_stub(args.allow_test_stub) else encrypt_with_pyrage(source_bytes, passphrase)
        else:
            result = stub_decrypt(source_bytes, passphrase) if use_test_stub(args.allow_test_stub) else decrypt_with_pyrage(source_bytes, passphrase)
        write_bytes(output_path, result)
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "reason": coerce_text(exc)}))
        return 1
    print(
        json.dumps(
            {
                "status": "PASS",
                "action": args.action,
                "input": str(input_path),
                "output": str(output_path),
                "usedTestStub": use_test_stub(args.allow_test_stub),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

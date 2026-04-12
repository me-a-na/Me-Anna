#!/usr/bin/env python3
"""Focused selftest for OpenClaw profile environment normalization."""

from __future__ import annotations

import pathlib

import backvoice_gateway


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    home_root = pathlib.Path.home()

    fastlane_env = backvoice_gateway.build_client_env("fastlane", {"OPENCLAW_HOME": r"C:\bad\root"})
    expect(
        str(fastlane_env.get("OPENCLAW_HOME") or "") == str(home_root),
        "fastlane client env should reset OPENCLAW_HOME to the real user home, not the profiled runtime root",
        failures,
    )
    expect(
        str(fastlane_env.get("OPENCLAW_STATE_DIR") or "") == str(home_root / ".openclaw-fastlane"),
        "fastlane client env should pin OPENCLAW_STATE_DIR to the fastlane profile root",
        failures,
    )
    expect(
        str(fastlane_env.get("OPENCLAW_CONFIG_PATH") or "") == str(home_root / ".openclaw-fastlane" / "openclaw.json"),
        "fastlane client env should pin OPENCLAW_CONFIG_PATH to the fastlane profile config",
        failures,
    )

    backvoice_env = backvoice_gateway.build_client_env("fastlane-backvoice", {"OPENCLAW_HOME": r"C:\bad\root"})
    expect(
        str(backvoice_env.get("OPENCLAW_HOME") or "") == str(home_root),
        "backvoice client env should reset OPENCLAW_HOME to the real user home, not the profiled runtime root",
        failures,
    )
    expect(
        str(backvoice_env.get("OPENCLAW_STATE_DIR") or "") == str(home_root / ".openclaw-fastlane-backvoice"),
        "backvoice client env should pin OPENCLAW_STATE_DIR to the backvoice profile root",
        failures,
    )
    expect(
        str(backvoice_env.get("OPENCLAW_CONFIG_PATH") or "") == str(home_root / ".openclaw-fastlane-backvoice" / "openclaw.json"),
        "backvoice client env should pin OPENCLAW_CONFIG_PATH to the backvoice profile config",
        failures,
    )
    expect(
        ".openclaw-fastlane-backvoice\\.openclaw-fastlane-backvoice\\" not in str(backvoice_env.get("OPENCLAW_CONFIG_PATH") or ""),
        "backvoice config path should never contain a doubled profile root",
        failures,
    )

    template_paths = [
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\config\windows_service_templates\me-anna-main-gateway-winsw.xml.template"),
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\config\windows_service_templates\me-anna-backvoice-gateway-winsw.xml.template"),
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\config\windows_service_templates\me-anna-backvoice-worker-winsw.xml.template"),
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\config\windows_service_templates\me-anna-body-loop-winsw.xml.template"),
        pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\config\windows_service_templates\me-anna-controller-daemon-winsw.xml.template"),
    ]
    for template_path in template_paths:
        text = template_path.read_text(encoding="utf-8")
        expect(
            '<env name="OPENCLAW_HOME" value="{{USERPROFILE}}" />' in text,
            f"{template_path.name} should pin OPENCLAW_HOME to USERPROFILE, not a profiled runtime root",
            failures,
        )

    if failures:
        raise SystemExit("FAIL openclaw_profile_env_selftest\n- " + "\n- ".join(failures))
    print("PASS openclaw_profile_env_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Regression selftest for WinSW helper healing restart hygiene."""

from __future__ import annotations

import pathlib


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    script_path = pathlib.Path(__file__).with_name("main-gateway-winsw.ps1")
    text = script_path.read_text(encoding="utf-8")

    expect("[switch]$SkipVisibleWindow" in text, "main-gateway-winsw helper should expose -SkipVisibleWindow", failures)
    expect(
        'action,\n            "-SkipVisibleWindow",' in pathlib.Path(__file__).with_name("me_anna_ctl_core.py").read_text(encoding="utf-8"),
        "controller WinSW supervision helper call should pass -SkipVisibleWindow",
        failures,
    )

    restart_anchor = text.find("'restart' {")
    expect(restart_anchor >= 0, "main-gateway-winsw helper should define a restart action", failures)
    if restart_anchor >= 0:
        restart_block = text[restart_anchor : restart_anchor + 700]
        expect("Stop-GuardianManagedMainGateway" in restart_block, "restart action should evict legacy gateway owners before WinSW restart", failures)
        expect("Wait-MainGatewayStopped" in restart_block, "restart action should wait for legacy owners to stop before WinSW restart", failures)
        expect("Wait-MainGatewayHealth" in restart_block, "restart action should wait for WinSW health before claiming success", failures)

    start_anchor = text.find("'start' {")
    expect(start_anchor >= 0, "main-gateway-winsw helper should define a start action", failures)
    if start_anchor >= 0:
        start_block = text[start_anchor : start_anchor + 700]
        expect("Stop-GuardianManagedMainGateway" in start_block, "start action should evict legacy gateway owners before WinSW start", failures)
        expect("Wait-MainGatewayStopped" in start_block, "start action should wait for legacy owners to stop before WinSW start", failures)
        expect("Wait-MainGatewayHealth" in start_block, "start action should wait for WinSW health before claiming success", failures)

    viewer_anchor = text.find("function Start-MainGatewayVisibleWindow")
    expect(viewer_anchor >= 0, "main-gateway-winsw helper should define Start-MainGatewayVisibleWindow", failures)
    if viewer_anchor >= 0:
        viewer_block = text[viewer_anchor : viewer_anchor + 220]
        expect("if ($SkipVisibleWindow)" in viewer_block, "visible window helper should honor -SkipVisibleWindow", failures)

    if failures:
        for message in failures:
            print(f"FAIL: {message}")
        return 1

    print("PASS: main_gateway_winsw_healing_restart_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

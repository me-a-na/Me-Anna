#!/usr/bin/env python3
"""Self-tests for the persisted auth lock selection and drift repair."""

from __future__ import annotations

import base64
import json
import pathlib
import tempfile

import me_anna_ctl


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def read_json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def fake_access_token(account_id: str, email: str) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode("utf-8")).decode("ascii").rstrip("=")
    payload = base64.urlsafe_b64encode(
        json.dumps(
            {
                "https://api.openai.com/auth": {
                    "chatgpt_account_id": account_id,
                },
                "https://api.openai.com/profile": {
                    "email": email,
                },
            },
            ensure_ascii=True,
        ).encode("utf-8")
    ).decode("ascii").rstrip("=")
    return f"{header}.{payload}.sig"


def auth_payload(
    primary_profile: str,
    primary_account: str,
    secondary_profile: str,
    secondary_account: str,
    *,
    include_top_level_account: bool = True,
) -> dict:
    return {
        "version": 1,
        "profiles": {
            primary_profile: {
                "type": "oauth",
                "provider": "openai-codex",
                "access": fake_access_token(primary_account, f"{primary_profile.replace(':', '_')}@example.test"),
                "refresh": f"refresh-{primary_profile}",
                "expires": 1779999999000,
                **({"accountId": primary_account} if include_top_level_account else {}),
            },
            secondary_profile: {
                "type": "oauth",
                "provider": "openai-codex",
                "access": fake_access_token(secondary_account, f"{secondary_profile.replace(':', '_')}@example.test"),
                "refresh": f"refresh-{secondary_profile}",
                "expires": 1779999999000,
                **({"accountId": secondary_account} if include_top_level_account else {}),
            },
        },
        "order": {"openai-codex": [primary_profile, secondary_profile]},
        "lastGood": {"openai-codex": primary_profile},
        "usageStats": {},
    }


def main() -> int:
    root = pathlib.Path(tempfile.mkdtemp(prefix="me_anna_auth_lock_"))
    workspace = root / "workspace"
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)

    main_auth = root / "main-auth-profiles.json"
    backvoice_auth = root / "backvoice-auth-profiles.json"
    backvoice_default_auth = root / "backvoice-default-auth-profiles.json"
    backvoice_runtime_auth = root / "backvoice-runtime-auth-profiles.json"

    write_json(
        main_auth,
        auth_payload(
            "openai-codex:alt-main",
            "main-account-alt",
            "openai-codex:default",
            "main-account-default",
            include_top_level_account=False,
        ),
    )
    write_json(
        backvoice_auth,
        auth_payload(
            "openai-codex:default",
            "backvoice-account-default",
            "openai-codex:profile-romeogmail",
            "backvoice-account-romeo",
        ),
    )
    write_json(
        backvoice_runtime_auth,
        auth_payload(
            "openai-codex:default",
            "backvoice-account-default",
            "openai-codex:profile-romeogmail",
            "backvoice-account-romeo",
        ),
    )
    write_json(
        backvoice_default_auth,
        auth_payload(
            "openai-codex:default",
            "backvoice-account-default",
            "openai-codex:profile-romeogmail",
            "backvoice-account-romeo",
        ),
    )

    locked = me_anna_ctl.write_auth_profile_lock_state(
        workspace,
        {
            "mainDesiredProfileId": "openai-codex:default",
            "mainDesiredAccountId": "main-account-default",
            "mainDesiredAccountFingerprint": "account:main-account-default|email:openai-codex_default@example.test",
            "backvoiceDesiredProfileId": "openai-codex:profile-romeogmail",
            "backvoiceDesiredAccountId": "backvoice-account-romeo",
            "backvoiceDesiredAccountFingerprint": "account:backvoice-account-romeo|email:openai-codex_profile-romeogmail@example.test",
            "mainSourceAuthPath": str(main_auth),
            "backvoiceSourceAuthPath": str(backvoice_auth),
            "backvoiceDefaultAuthPath": str(backvoice_default_auth),
            "backvoiceRuntimeAuthPath": str(backvoice_runtime_auth),
        },
    )
    assert_true(bool(locked.get("available")), "auth lock should become available")

    runtime = me_anna_ctl.default_runtime_state()
    main_before_inspect = main_auth.read_text(encoding="utf-8")
    backvoice_before_inspect = backvoice_auth.read_text(encoding="utf-8")
    backvoice_default_before_inspect = backvoice_default_auth.read_text(encoding="utf-8")
    backvoice_runtime_before_inspect = backvoice_runtime_auth.read_text(encoding="utf-8")
    runtime, inspected_state, inspect_result = me_anna_ctl.inspect_auth_profile_lock(
        workspace,
        runtime,
        source_ref="auth_profile_lock_selftest_inspect",
        persist_event=False,
    )
    assert_true(str(inspect_result.get("status")) == "FAIL", "hot-path inspection should report selection drift")
    assert_true(
        "main selection drifted behind the locked profile slot" in list(inspect_result.get("failures") or []),
        "inspect should report main selection drift explicitly",
    )
    assert_true(main_auth.read_text(encoding="utf-8") == main_before_inspect, "inspect must not rewrite main auth")
    assert_true(backvoice_auth.read_text(encoding="utf-8") == backvoice_before_inspect, "inspect must not rewrite backvoice auth")
    assert_true(
        backvoice_default_auth.read_text(encoding="utf-8") == backvoice_default_before_inspect,
        "inspect must not rewrite backvoice default auth",
    )
    assert_true(
        backvoice_runtime_auth.read_text(encoding="utf-8") == backvoice_runtime_before_inspect,
        "inspect must not rewrite backvoice runtime auth",
    )
    assert_true(
        bool(((inspected_state.get("mainCurrent") or {}) if isinstance(inspected_state.get("mainCurrent"), dict) else {}).get("fileSha256")),
        "inspection should persist current auth snapshot metadata",
    )

    runtime, updated_state, result = me_anna_ctl.reconcile_auth_profile_lock(
        workspace,
        runtime,
        source_ref="auth_profile_lock_selftest_apply",
        persist_event=False,
    )
    assert_true(str(result.get("status")) == "PASS", "explicit auth apply should repair selection drift")
    assert_true("main_selection" in list(result.get("changes") or []), "main selection should be repaired")
    assert_true("backvoice_selection" in list(result.get("changes") or []), "backvoice selection should be repaired")
    assert_true("backvoice_default_selection" in list(result.get("changes") or []), "backvoice default selection should be repaired")
    assert_true("backvoice_runtime_selection" in list(result.get("changes") or []), "backvoice runtime selection should be repaired")

    main_after = read_json(main_auth)
    backvoice_after = read_json(backvoice_auth)
    backvoice_runtime_after = read_json(backvoice_runtime_auth)
    assert_true(main_after["order"]["openai-codex"][0] == "openai-codex:default", "main order should prefer the locked profile")
    assert_true(main_after["lastGood"]["openai-codex"] == "openai-codex:default", "main lastGood should prefer the locked profile")
    assert_true(backvoice_after["order"]["openai-codex"][0] == "openai-codex:profile-romeogmail", "backvoice order should prefer the locked profile")
    assert_true(backvoice_runtime_after["order"]["openai-codex"][0] == "openai-codex:profile-romeogmail", "backvoice runtime order should prefer the locked profile")
    assert_true(
        me_anna_ctl.active_auth_profile_snapshot(main_auth).get("selectedAccountFingerprint")
        == "account:main-account-default|email:openai-codex_default@example.test",
        "main fingerprint should be decoded from the refreshed token when top-level accountId is absent",
    )
    assert_true(
        "accountId" not in main_after["profiles"]["openai-codex:default"],
        "main selftest should cover the no-top-level-accountId case",
    )
    assert_true(
        main_after["profiles"]["openai-codex:default"]["refresh"] == "refresh-openai-codex:default",
        "token material should be preserved while selection order is rewritten",
    )
    assert_true(
        backvoice_after["profiles"]["openai-codex:profile-romeogmail"]["refresh"] == "refresh-openai-codex:profile-romeogmail",
        "backvoice token material should remain untouched",
    )

    # Simulate external drift and ensure hot-path inspection does not repair it.
    main_drift = read_json(main_auth)
    main_drift["order"]["openai-codex"] = ["openai-codex:alt-main", "openai-codex:default"]
    main_drift["lastGood"]["openai-codex"] = "openai-codex:alt-main"
    write_json(main_auth, main_drift)
    main_drift_before = main_auth.read_text(encoding="utf-8")
    runtime, _, drift_result = me_anna_ctl.inspect_auth_profile_lock(
        workspace,
        runtime,
        source_ref="auth_profile_lock_selftest_drift_inspect",
        persist_event=False,
    )
    assert_true(str(drift_result.get("status")) == "FAIL", "inspect should report drift without mutating auth")
    assert_true(main_auth.read_text(encoding="utf-8") == main_drift_before, "inspect should leave drifted auth untouched")
    runtime, _, drift_apply = me_anna_ctl.reconcile_auth_profile_lock(
        workspace,
        runtime,
        source_ref="auth_profile_lock_selftest_drift_apply",
        persist_event=False,
    )
    assert_true(str(drift_apply.get("status")) == "PASS", "explicit apply should repair drift")
    assert_true(read_json(main_auth)["order"]["openai-codex"][0] == "openai-codex:default", "main drift should be repaired back to the locked profile")
    assert_true(str(updated_state.get("mainDesiredProfileId")) == "openai-codex:default", "lock state should retain the desired main profile")
    assert_true(
        str(updated_state.get("mainDesiredAccountFingerprint")) == "account:main-account-default|email:openai-codex_default@example.test",
        "lock state should retain the decoded main account fingerprint",
    )
    assert_true(
        str(((runtime.get("authProfileLockState") or {}) if isinstance(runtime.get("authProfileLockState"), dict) else {}).get("mainDesiredProfileId"))
        == "openai-codex:default",
        "runtime should expose the locked main profile",
    )

    # Same profile slot but different account behind the token should surface as drift.
    drift_payload = read_json(main_auth)
    drift_payload["profiles"]["openai-codex:default"]["access"] = fake_access_token("unexpected-account", "swapped@example.test")
    write_json(main_auth, drift_payload)
    _, _, fingerprint_drift = me_anna_ctl.reconcile_auth_profile_lock(
        workspace,
        runtime,
        source_ref="auth_profile_lock_selftest_fingerprint_drift",
        persist_event=False,
    )
    assert_true(str(fingerprint_drift.get("status")) == "FAIL", "fingerprint drift inside the same profile slot should be detected")
    assert_true(
        "main account fingerprint drifted behind the locked profile slot" in list(fingerprint_drift.get("failures") or []),
        "fingerprint drift should be reported explicitly",
    )

    # Expired desired profile must never be promoted by the explicit apply path.
    expired_payload = read_json(main_auth)
    expired_payload["profiles"]["openai-codex:default"]["expires"] = 1
    expired_payload["order"]["openai-codex"] = ["openai-codex:alt-main", "openai-codex:default"]
    expired_payload["lastGood"]["openai-codex"] = "openai-codex:alt-main"
    write_json(main_auth, expired_payload)
    expired_before = main_auth.read_text(encoding="utf-8")
    _, _, expired_result = me_anna_ctl.reconcile_auth_profile_lock(
        workspace,
        runtime,
        source_ref="auth_profile_lock_selftest_expired_apply",
        persist_event=False,
    )
    assert_true(str(expired_result.get("status")) == "FAIL", "explicit auth apply must refuse expired desired profiles")
    assert_true(
        "desired profile is expired: openai-codex:default" in list(expired_result.get("failures") or []),
        "expired desired profile should be reported explicitly",
    )
    assert_true(main_auth.read_text(encoding="utf-8") == expired_before, "expired apply refusal must not rewrite main auth")

    # Legacy backvoice token sink should be import-only. If it is fresher than the
    # canonical runtime sink, explicit reconcile may promote it once without
    # treating both files as active writers forever.
    write_json(
        main_auth,
        auth_payload(
            "openai-codex:default",
            "main-account-default",
            "openai-codex:alt-main",
            "main-account-alt",
        ),
    )
    runtime = me_anna_ctl.default_runtime_state()
    legacy_backvoice_auth = root / "legacy-backvoice-auth-profiles.json"
    default_backvoice_auth = root / "default-backvoice-auth-profiles.json"
    canonical_backvoice_auth = root / "canonical-backvoice-auth-profiles.json"
    write_json(
        legacy_backvoice_auth,
        auth_payload(
            "openai-codex:default",
            "backvoice-account-default",
            "openai-codex:profile-romeogmail",
            "backvoice-account-romeo",
        ),
    )
    expired_backvoice_payload = auth_payload(
        "openai-codex:default",
        "backvoice-account-default",
        "openai-codex:profile-romeogmail",
        "backvoice-account-romeo",
    )
    expired_backvoice_payload["profiles"]["openai-codex:profile-romeogmail"]["expires"] = 1
    expired_backvoice_payload["order"]["openai-codex"] = ["openai-codex:profile-romeogmail", "openai-codex:default"]
    expired_backvoice_payload["lastGood"]["openai-codex"] = "openai-codex:profile-romeogmail"
    write_json(canonical_backvoice_auth, expired_backvoice_payload)
    write_json(default_backvoice_auth, expired_backvoice_payload)
    lock_with_legacy = me_anna_ctl.write_auth_profile_lock_state(
        workspace,
        {
            "backvoiceDesiredProfileId": "openai-codex:profile-romeogmail",
            "backvoiceDesiredAccountId": "backvoice-account-romeo",
            "backvoiceDesiredAccountFingerprint": "account:backvoice-account-romeo|email:openai-codex_profile-romeogmail@example.test",
            "backvoiceSourceAuthPath": str(canonical_backvoice_auth),
            "backvoiceLegacyAuthPath": str(legacy_backvoice_auth),
            "backvoiceDefaultAuthPath": str(default_backvoice_auth),
            "backvoiceRuntimeAuthPath": str(canonical_backvoice_auth),
        },
    )
    assert_true(
        str(lock_with_legacy.get("backvoiceSourceAuthPath")) == str(canonical_backvoice_auth),
        "canonical backvoice source path should remain the runtime auth path",
    )
    pre_import_review = me_anna_ctl.cmd_auth_lock_review(type("Args", (), {"workspace": str(workspace)})())
    assert_true(str(pre_import_review.get("status")) == "FAIL", "auth-lock-review must fail when the selected backvoice profile is expired")
    assert_true(
        any("backvoice" in str(item) and "expired" in str(item) for item in list(pre_import_review.get("driftLines") or [])),
        "auth-lock-review must surface expired backvoice auth as drift",
    )
    _, imported_state, imported_result = me_anna_ctl.reconcile_auth_profile_lock(
        workspace,
        runtime,
        source_ref="auth_profile_lock_selftest_legacy_import",
        persist_event=False,
    )
    assert_true(str(imported_result.get("status")) == "PASS", "legacy backvoice import should be treated as a successful reconcile")
    assert_true(
        "backvoice_legacy_token_sink_import" in list(imported_result.get("changes") or []),
        "legacy backvoice auth payload should be imported into the canonical sink",
    )
    canonical_after_import = read_json(canonical_backvoice_auth)
    assert_true(
        canonical_after_import["profiles"]["openai-codex:profile-romeogmail"]["refresh"] == "refresh-openai-codex:profile-romeogmail",
        "canonical backvoice sink should inherit the fresher legacy token material",
    )
    assert_true(
        me_anna_ctl.active_auth_profile_snapshot(canonical_backvoice_auth).get("expired") is False,
        "canonical backvoice sink should no longer be expired after legacy import",
    )
    assert_true(
        str(imported_state.get("backvoiceSourceAuthPath")) == str(canonical_backvoice_auth),
        "lock state should stay collapsed to the canonical backvoice sink after import",
    )

    print("PASS auth_profile_lock_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

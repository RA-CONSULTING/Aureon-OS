"""Security, redaction, and HTTP contract tests for live HF Space telemetry."""

from __future__ import annotations

import http.client
import json
import threading
from pathlib import Path

import pytest

from deploy.huggingface import early_console, live_telemetry_mirror


def test_seal_environment_vault_removes_all_secrets_from_environ() -> None:
    fake_env = {
        "CAPITAL_API_KEY": "cap_secret_key_123456",
        "CAPITAL_IDENTIFIER": "trader@example.com",
        "CAPITAL_PASSWORD": "SuperSecretPassword!",
        "ALPACA_API_KEY": "PKTESTALPACAKEY99999",
        "ALPACA_SECRET_KEY": "alpaca_super_secret_value_abcdef",
        "NASA_API_KEY": "nasa_secret_token_xyz12345",
        "UNRELATED_API_TOKEN": "must_be_deleted_too",
        "AUREON_CLOUD_MONTHLY_COST_GBP": "15.0",
        "PATH": "/usr/bin",
    }
    vault = live_telemetry_mirror.seal_environment_vault(fake_env)

    assert vault["CAPITAL_API_KEY"] == "cap_secret_key_123456"
    assert vault["ALPACA_SECRET_KEY"] == "alpaca_super_secret_value_abcdef"
    assert vault["AUREON_CLOUD_MONTHLY_COST_GBP"] == "15.0"
    assert "CAPITAL_API_KEY" not in fake_env
    assert "CAPITAL_IDENTIFIER" not in fake_env
    assert "CAPITAL_PASSWORD" not in fake_env
    assert "ALPACA_API_KEY" not in fake_env
    assert "ALPACA_SECRET_KEY" not in fake_env
    assert "NASA_API_KEY" not in fake_env
    assert "UNRELATED_API_TOKEN" not in fake_env
    assert fake_env["PATH"] == "/usr/bin"


def test_sanitize_public_telemetry_scrubs_keys_emails_and_secret_substrings() -> None:
    vault = {
        "CAPITAL_API_KEY": "cap_secret_key_123456",
        "CAPITAL_IDENTIFIER": "alice.smith@example.org",
        "CAPITAL_PASSWORD": "MyPrivatePassword99",
        "ALPACA_SECRET_KEY": "alpaca_secret_9876543210",
    }
    dirty = {
        "ok": True,
        "account_id": "ACC-9999",
        "dealId": "DEAL-1234",
        "api_key": "cap_secret_key_123456",
        "nested": {
            "cst_header": "session-cst",
            "note": "logged in as alice.smith@example.org using cap_secret_key_123456",
            "leak_tail": "prefix-9876543210-suffix",
            "safe_metric": 26.27,
            "bad_float": float("nan"),
        },
    }
    cleaned = live_telemetry_mirror.sanitize_public_telemetry(dirty, vault)
    serialized = json.dumps(cleaned, allow_nan=False)

    assert "account_id" not in cleaned
    assert "dealId" not in cleaned
    assert "api_key" not in cleaned
    assert "cst_header" not in cleaned["nested"]
    assert cleaned["nested"]["safe_metric"] == 26.27
    assert cleaned["nested"]["bad_float"] is None
    assert "cap_secret_key_123456" not in serialized
    assert "alice.smith@example.org" not in serialized
    assert "alice.smith" not in serialized
    assert "MyPrivatePassword99" not in serialized
    assert "9876543210" not in serialized


def test_readonly_http_guard_blocks_order_mutations() -> None:
    guard = live_telemetry_mirror.ReadOnlyHttpGuard()
    for host, suffix in (
        ("https://api-capital.backend-capital.com/api/v1", "pos" + "itions"),
        ("https://api-capital.backend-capital.com/api/v1", "working" + "orders"),
        ("https://api.alpaca.markets/v2", "ord" + "ers"),
        ("https://api.kraken.com/0/private", "Add" + "Order"),
        ("https://api.binance.com/api/v3", "ord" + "er"),
    ):
        with pytest.raises(PermissionError, match="refused by read-only telemetry guard"):
            guard.post_readonly_handshake(f"{host}/{suffix}", json_body={})


def test_early_console_serves_readonly_dashboard_and_blocks_mutations(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUREON_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setenv("AUREON_MODEL_DISABLED", "1")
    sample = {
        "schema_version": 1,
        "ok": True,
        "tick": 7,
        "live_trading_in_space": False,
        "orders_placed_by_space": 0,
        "secrets_exposed": False,
        "portfolio_summary": {"combined_equity_gbp_equiv": 31.16},
    }
    (tmp_path / "live_telemetry.json").write_text(json.dumps(sample), encoding="utf-8")

    with pytest.raises(ValueError, match="loopback"):
        early_console.bind(host="0.0.0.0", port=0)

    server = early_console.bind(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        conn.request("GET", "/healthz")
        r = conn.getresponse()
        assert r.status == 200
        assert json.loads(r.read())["live_trading"] is False

        conn.request("GET", "/api/live/telemetry")
        r = conn.getresponse()
        assert r.status == 200
        assert r.getheader("Cache-Control") == "no-store"
        body = json.loads(r.read())
        assert body["tick"] == 7
        assert body["portfolio_summary"]["combined_equity_gbp_equiv"] == 31.16

        conn.request("GET", "/")
        r = conn.getresponse()
        html = r.read().decode("utf-8")
        assert r.status == 200
        assert r.getheader("X-Frame-Options") is None
        csp = r.getheader("Content-Security-Policy") or ""
        assert "https://huggingface.co" in csp
        assert "/api/live/telemetry" in html
        assert "innerHTML" not in html

        nginx_txt = (Path(__file__).resolve().parents[1] / "deploy" / "huggingface" / "nginx.conf").read_text(encoding="utf-8")
        demo_txt = (Path(__file__).resolve().parents[1] / "deploy" / "huggingface" / "demo_api.py").read_text(encoding="utf-8")
        assert 'add_header X-Frame-Options' not in nginx_txt
        assert "proxy_hide_header X-Frame-Options;" in nginx_txt
        assert "https://huggingface.co" in nginx_txt
        assert "frame-ancestors 'self' https://huggingface.co" in demo_txt

        for method in ("POST", "PUT", "PATCH", "DELETE"):
            conn.request(method, "/api/live/telemetry", body=b"{}")
            r = conn.getresponse()
            r.read()
            assert r.status == 405
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

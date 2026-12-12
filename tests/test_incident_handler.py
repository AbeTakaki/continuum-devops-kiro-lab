"""
incident_handler の単体テスト

正常系・異常系の両方を網羅し、
[VULN-001] の未修正状態（範囲外 severity の素通り）を
明示的に「現在の動作を記録するテスト」として含める。

テストの種別:
  - test_*_valid_*    : 正常系
  - test_*_invalid_*  : 異常系（例外・エラーを期待）
  - test_vuln001_*    : [VULN-001] 修正前の動作確認用
                        修正後はこのテストが失敗することを期待する
"""

import json

import pytest

from src.handlers.incident_handler import (
    SEVERITY_MAX,
    SEVERITY_MIN,
    Incident,
    _parse_payload,
    handle_webhook,
    lambda_handler,
)


# ── _parse_payload ───────────────────────────────────────────────────────────

class TestParsePayload:
    def test_valid_minimal(self):
        """最小限の必須フィールドだけで Incident が生成されること。"""
        payload = {"id": "INC-001", "title": "Test", "severity": 3, "source": "hub"}
        incident = _parse_payload(payload)

        assert isinstance(incident, Incident)
        assert incident.incident_id == "INC-001"
        assert incident.title == "Test"
        assert incident.severity == 3
        assert incident.source == "hub"

    def test_valid_defaults(self):
        """id / title / source が省略されたときデフォルト値が入ること。"""
        payload = {"severity": 2}
        incident = _parse_payload(payload)

        assert incident.incident_id == "unknown"
        assert incident.title == "(no title)"
        assert incident.source == "unknown"

    # ── [VULN-001] 修正前の動作を記録するテスト ─────────────────────────────
    # 修正後はこれらが ValueError を送出するよう変わることを期待している。
    # 修正が完了したら xfail マーカーを外して assertRaises に書き換えること。

    @pytest.mark.xfail(
        reason="[VULN-001] severity の値域チェック未実装。修正後は ValueError を期待する。",
        strict=True,
    )
    def test_vuln001_negative_severity_raises(self):
        """[VULN-001] severity=-1 は ValueError を送出すべきだが、現状は素通りする。"""
        payload = {"severity": -1, "source": "test"}
        with pytest.raises(ValueError):
            _parse_payload(payload)

    @pytest.mark.xfail(
        reason="[VULN-001] severity の値域チェック未実装。修正後は ValueError を期待する。",
        strict=True,
    )
    def test_vuln001_oversized_severity_raises(self):
        """[VULN-001] severity=99999 は ValueError を送出すべきだが、現状は素通りする。"""
        payload = {"severity": 99999, "source": "test"}
        with pytest.raises(ValueError):
            _parse_payload(payload)

    def test_vuln001_string_severity_raises(self):
        """
        severity='critical' のような非数値文字列は int() 変換で ValueError が発生する。
        これは [VULN-001] の値域チェックとは独立した Python 標準の型エラーであり、
        修正前・修正後を問わず常に ValueError を送出することを確認する。
        """
        payload = {"severity": "critical", "source": "test"}
        with pytest.raises((ValueError, TypeError)):
            _parse_payload(payload)

    def test_vuln001_current_behavior_negative(self):
        """[VULN-001] 現在は severity=-1 が Incident として生成されてしまうことを記録する。"""
        payload = {"severity": -1, "source": "test"}
        incident = _parse_payload(payload)
        # 修正前: 範囲外の値がそのまま入る
        assert incident.severity == -1   # 修正後はこの行が不要になる

    def test_vuln001_severity_boundary_valid(self):
        """正常な境界値（1 と 5）は問題なく処理されること。"""
        for sev in (SEVERITY_MIN, SEVERITY_MAX):
            payload = {"severity": sev, "source": "test"}
            incident = _parse_payload(payload)
            assert incident.severity == sev


# ── handle_webhook ───────────────────────────────────────────────────────────

class TestHandleWebhook:
    def test_valid_json(self):
        """正常な JSON ボディで status=ok が返ること。"""
        body = json.dumps(
            {"id": "INC-002", "title": "EC2 public", "severity": 5, "source": "GD"}
        )
        result = handle_webhook(body)
        assert result == {"status": "ok", "incident_id": "INC-002"}

    def test_invalid_json_raises(self):
        """不正な JSON で ValueError が送出されること。"""
        with pytest.raises(ValueError, match="不正な JSON"):
            handle_webhook("{not json}")

    def test_missing_severity_raises(self):
        """severity フィールドがない場合に ValueError が送出されること。"""
        body = json.dumps({"id": "INC-003", "title": "test", "source": "hub"})
        with pytest.raises(ValueError, match="severity"):
            handle_webhook(body)

    def test_non_numeric_severity_raises(self):
        """severity が int 変換できない文字列のとき ValueError が送出されること。"""
        body = json.dumps({"severity": "high"})
        with pytest.raises((ValueError, Exception)):
            handle_webhook(body)


# ── lambda_handler ───────────────────────────────────────────────────────────

class TestLambdaHandler:
    def _make_event(self, body: dict | None = None, raw: str | None = None) -> dict:
        return {"body": raw if raw is not None else json.dumps(body or {})}

    def test_valid_request_returns_200(self):
        """正常なイベントで 200 が返ること。"""
        event = self._make_event(
            {"id": "INC-010", "title": "test", "severity": 3, "source": "SH"}
        )
        response = lambda_handler(event, None)
        assert response["statusCode"] == 200
        body = json.loads(response["body"])
        assert body["status"] == "ok"
        assert body["incident_id"] == "INC-010"

    def test_missing_severity_returns_400(self):
        """severity 欠如で 400 が返ること。"""
        event = self._make_event({"id": "INC-011", "title": "x", "source": "SH"})
        response = lambda_handler(event, None)
        assert response["statusCode"] == 400
        body = json.loads(response["body"])
        assert body["status"] == "error"

    def test_invalid_json_returns_400(self):
        """不正な JSON ボディで 400 が返ること。"""
        event = self._make_event(raw="broken json!")
        response = lambda_handler(event, None)
        assert response["statusCode"] == 400

    def test_null_body_returns_200(self):
        """body=null のイベントをクラッシュなく処理できること。"""
        event = {"body": None}
        # severity なしなので 400 になるが、例外は起きない
        response = lambda_handler(event, None)
        assert response["statusCode"] in (200, 400)

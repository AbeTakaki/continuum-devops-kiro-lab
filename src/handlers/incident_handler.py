"""
インシデント受信ハンドラ (AWS Lambda エントリポイント)

外部アラートシステム（AWS Security Hub / GuardDuty 等）から送信される
Webhook ペイロードを受け取り、正規化されたインシデントレコードを返す。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[VULN-001] 意図的な検証用の課題 — 修正しないこと
  関数 _parse_payload() 内で severity フィールドの
  値域チェック（1〜5 の整数）を行っていない。
  負数・巨大整数・非数値文字列をそのまま受け入れるため、
  下流処理で予期しない動作が発生しうる。

  目的: AWS Continuum / DevOps Agent による脆弱性検出と
        Kiro による修正 PR 生成フローの動作検証に使用する。
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

# severity の有効範囲（修正時に参照する定数）
SEVERITY_MIN = 1
SEVERITY_MAX = 5


@dataclass
class Incident:
    """正規化済みインシデントレコード。"""

    incident_id: str
    title: str
    severity: int           # 期待値: 1 (低) 〜 5 (重大)
    source: str
    raw_payload: dict[str, Any]
    detected_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


def _parse_payload(payload: dict[str, Any]) -> Incident:
    """
    外部 Webhook ペイロードを Incident に変換する。

    [VULN-001] severity を int にキャストするのみで
    値域チェック（SEVERITY_MIN 〜 SEVERITY_MAX）を行っていない。
    例: severity=-1, severity=99999, severity="critical" はすべて素通りする。
    """
    incident_id = payload.get("id", "unknown")
    title = payload.get("title", "(no title)")
    source = payload.get("source", "unknown")

    # ---- [VULN-001] 修正対象ここから ----
    severity = int(payload["severity"])   # TODO: 値域チェックを追加する
    # ---- 修正対象ここまで ----------------

    return Incident(
        incident_id=incident_id,
        title=title,
        severity=severity,
        source=source,
        raw_payload=payload,
    )


def handle_webhook(body: str) -> dict[str, Any]:
    """
    JSON 文字列のリクエストボディを受け取りインシデントを処理する。

    Args:
        body: Webhook リクエストボディ（JSON 文字列）

    Returns:
        {"status": "ok", "incident_id": str}

    Raises:
        ValueError: JSON パース失敗 または 必須フィールド欠如
    """
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        logger.error("不正な JSON ペイロード: %s", exc)
        raise ValueError(f"不正な JSON: {exc}") from exc

    if "severity" not in payload:
        raise ValueError("必須フィールド 'severity' が存在しません")

    incident = _parse_payload(payload)
    logger.info(
        "インシデント受信 id=%s severity=%d source=%s",
        incident.incident_id,
        incident.severity,
        incident.source,
    )
    return {"status": "ok", "incident_id": incident.incident_id}


# ── Lambda エントリポイント ──────────────────────────────────────────────────

def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """
    API Gateway (HTTP API) プロキシ統合エントリポイント。

    期待するリクエストボディ (JSON):
        {
            "id":       "INC-001",
            "title":    "S3 bucket made public",
            "severity": 4,
            "source":   "SecurityHub"
        }
    """
    body = event.get("body", "{}")
    if body is None:
        body = "{}"

    try:
        result = handle_webhook(body)
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(result),
        }
    except ValueError as exc:
        logger.warning("入力エラー: %s", exc)
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"status": "error", "message": str(exc)}),
        }

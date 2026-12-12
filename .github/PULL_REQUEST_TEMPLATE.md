## 変更概要

<!-- 何を・なぜ変更したかを 2〜3 文で記述してください -->

## 対応する Continuum 検出内容

<!-- Continuum の検出 ID・ファイル・検出内容を貼り付けてください -->

| 項目 | 内容 |
|------|------|
| 検出 ID | <!-- 例: VULN-001 --> |
| 対象ファイル | <!-- 例: src/handlers/incident_handler.py --> |
| 検出内容 | <!-- 例: severity フィールドの値域チェック漏れ --> |

---

## テスト・カバレッジ結果

### pytest 出力

<!-- `.venv\Scripts\python.exe -m pytest -v`（Windows）または `.venv/bin/python -m pytest -v`（macOS/Linux）の出力全文を貼り付けてください -->

```
（ここに出力を貼り付け）
```

### カバレッジ

<!-- `pytest --cov=src --cov-report=term-missing` の結果を貼り付けてください -->

```
（ここに出力を貼り付け）
```

### xfail 解除の確認

<!-- VULN-001 の修正が完了した場合は以下を確認してください -->

- [ ] `test_vuln001_negative_severity_raises` の `xfail` マーカーを通常テストに変更した
- [ ] `test_vuln001_oversized_severity_raises` の `xfail` マーカーを通常テストに変更した
- [ ] `test_vuln001_current_behavior_negative`（修正前の動作記録テスト）を削除または更新した
- [ ] すべてのテストが `PASSED`（`xfailed: 0`）になっていることを確認した

---

## 変更対象パスの確認

**変更を許可するパス（`src/` と `tests/` のみ）:**

- [ ] 変更ファイルが `src/` または `tests/` 配下のみである

**変更してはいけないパス（以下に変更が含まれていないこと）:**

- [ ] `infra/` に変更を加えていない（CDK インフラコードは人間がレビューして変更する）
- [ ] `.kiro/` に変更を加えていない（Kiro のスコープ設定ファイル）
- [ ] `.github/workflows/` に変更を加えていない（CI/CD・自動マージ設定）
- [ ] `README.md`（ルート）に変更を加えていない

> スコープルールの詳細: [`.kiro/steering/scope.md`](../.kiro/steering/scope.md)

---

## ガバナンス確認

- [ ] `main` ブランチへ直接コミット・push していない（別ブランチからの PR である）
- [ ] 自動マージの設定を追加していない
- [ ] AWS 認証情報・シークレット・パスワードをコードに埋め込んでいない
- [ ] レビュアーを 1 名以上アサインした

---

## レビュアーへのメモ

<!-- レビュー時に注目してほしい点や補足があれば記載してください（任意） -->

# continuum-devops-kiro-lab

AWS Continuum と Kiro の連携フローを**最小コスト**で体験するための教育用リポジトリ。

**体験できる流れ:**

```
コードの脆弱性検出・修正案提示（Continuum）
  → コード修正・テスト実行・PR 作成（Kiro）
    → 人間によるレビュー・マージ
```

> ⚠️ **自動マージ・本番への自動デプロイは含みません。**
> 修正はすべて別ブランチ + PR レビューを経由します。

---

## ディレクトリ構成

```
continuum-devops-kiro-lab/
├── src/                          # ✅ Kiro の修正対象
│   └── handlers/
│       └── incident_handler.py   # Lambda ハンドラ（VULN-001 を含む）
├── tests/                        # ✅ 修正対象
│   └── test_incident_handler.py
├── infra/                        # ❌ AI 自動修正の対象外（人間レビュー必須）
│   ├── bin/app.ts                # CDK エントリポイント
│   ├── lib/incident-api-stack.ts # スタック定義（Lambda + API Gateway）
│   ├── package.json
│   ├── tsconfig.json
│   └── cdk.json
├── .kiro/
│   └── steering/
│       └── scope.md              # Kiro の作業スコープ定義
├── pyproject.toml                # Python プロジェクト設定・pytest 設定
└── README.md
```

### AI エージェントのスコープルール

| パス | Kiro による変更 | 理由 |
|------|----------------|------|
| `src/` | ✅ 許可 | 検証・修正対象のアプリコード |
| `tests/` | ✅ 許可 | テストの追加・修正 |
| `infra/` | ❌ **禁止** | インフラ変更はチームレビュー必須 |
| `.github/workflows/` | ❌ **禁止** | 自動マージ設定が含まれる |
| `.kiro/` | ❌ **禁止** | Kiro 自身の制御ファイル |

詳細: [`.kiro/steering/scope.md`](.kiro/steering/scope.md)

---

## 意図的な検証用課題（VULN-001）

| ID | ファイル | 内容 |
|----|----------|------|
| **VULN-001** | `src/handlers/incident_handler.py` | `severity` フィールドの入力値域チェック漏れ |

`severity=-1` や `severity=99999` のような範囲外の値が検証なしに通過します。
Continuum がこのバグを検出して修正案を提示し、Kiro が修正 PR を作成する
**一連のフローを動かすための教材**として意図的に残しています。

修正が完了したら `tests/test_incident_handler.py` の `xfail` マーカーを通常テストに書き換えます。

---

## ステップ 0: 前提ツールのインストール

| ツール | 用途 | インストール |
|--------|------|-------------|
| [uv](https://docs.astral.sh/uv/) | Python 環境管理 | 下記参照 |
| [Node.js 20+](https://nodejs.org/) | CDK ビルド | 公式サイト |
| [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) | AWS 操作 | 公式サイト |
| [AWS CDK v2](https://docs.aws.amazon.com/cdk/v2/guide/getting_started.html) | インフラデプロイ | `npm install -g aws-cdk` |

**uv のインストール（Windows PowerShell）:**

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# 新しいターミナルを開いて確認
uv --version
```

**uv のインストール（macOS/Linux）:**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv --version
```

---

## ステップ 1: リポジトリのクローンとローカル環境セットアップ

```bash
git clone https://github.com/<your-org>/continuum-devops-kiro-lab.git
cd continuum-devops-kiro-lab
```

### Python 仮想環境の作成

Lambda ランタイム（`python3.12`）と揃えるため Python 3.12 を明示指定します。
**`WindowsApps\python.exe` は使用しないこと。** 必ず uv / `.venv` 経由で実行してください。

```bash
# .venv を Python 3.12 で作成
uv venv .venv --python 3.12

# 依存インストール（Windows）
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"

# 依存インストール（macOS/Linux）
uv pip install --python .venv/bin/python -e ".[dev]"
```

---

## ステップ 2: テストの実行（ローカル確認）

```bash
# Windows
.venv\Scripts\python.exe -m pytest -v

# macOS/Linux
.venv/bin/python -m pytest -v
```

**期待される出力:**

```
platform win32 -- Python 3.12.12, pytest-9.2.0
collected 15 items

tests/test_incident_handler.py::TestParsePayload::test_valid_minimal                    PASSED
tests/test_incident_handler.py::TestParsePayload::test_valid_defaults                   PASSED
tests/test_incident_handler.py::TestParsePayload::test_vuln001_negative_severity_raises  XFAIL  ← 未修正を記録
tests/test_incident_handler.py::TestParsePayload::test_vuln001_oversized_severity_raises XFAIL  ← 未修正を記録
tests/test_incident_handler.py::TestParsePayload::test_vuln001_string_severity_raises   PASSED
tests/test_incident_handler.py::TestParsePayload::test_vuln001_current_behavior_negative PASSED
tests/test_incident_handler.py::TestParsePayload::test_vuln001_severity_boundary_valid  PASSED
tests/test_incident_handler.py::TestHandleWebhook::test_valid_json                      PASSED
tests/test_incident_handler.py::TestHandleWebhook::test_invalid_json_raises             PASSED
tests/test_incident_handler.py::TestHandleWebhook::test_missing_severity_raises         PASSED
tests/test_incident_handler.py::TestHandleWebhook::test_non_numeric_severity_raises     PASSED
tests/test_incident_handler.py::TestLambdaHandler::test_valid_request_returns_200       PASSED
tests/test_incident_handler.py::TestLambdaHandler::test_missing_severity_returns_400    PASSED
tests/test_incident_handler.py::TestLambdaHandler::test_invalid_json_returns_400        PASSED
tests/test_incident_handler.py::TestLambdaHandler::test_null_body_returns_200           PASSED

======================== 13 passed, 2 xfailed in 0.07s ========================
```

`XFAIL` は「修正前の動作を記録している」テストです。VULN-001 修正後に `PASSED` へ変わることで修正完了を確認します。

**カバレッジ確認:**

```bash
# Windows
.venv\Scripts\python.exe -m pytest --cov=src --cov-report=term-missing

# macOS/Linux
.venv/bin/python -m pytest --cov=src --cov-report=term-missing
```

```
Name                               Stmts   Miss  Cover
------------------------------------------------------
src\handlers\incident_handler.py      44      0   100%
------------------------------------------------------
TOTAL                                 44      0   100%
```

---

## ステップ 3: AWS 認証の設定

CDK でデプロイする前に AWS 認証が必要です。

### AWS IAM Identity Center（SSO）を使っている場合

```bash
aws configure sso
# プロファイル名を設定（例: dev）
aws sso login --profile dev
export AWS_PROFILE=dev        # macOS/Linux
$env:AWS_PROFILE = "dev"      # Windows PowerShell
```

### IAM ユーザーのアクセスキーを使っている場合

```bash
aws configure
# AWS Access Key ID, Secret Access Key, リージョン（ap-northeast-1）を入力
```

**確認:**

```bash
aws sts get-caller-identity
# 出力例:
# {
#     "UserId": "AIDA...",
#     "Account": "123456789012",
#     "Arn": "arn:aws:iam::123456789012:user/your-name"
# }
```

---

## ステップ 4: CDK Bootstrap（初回のみ）

CDK が S3・IAM リソースを作成するための初期化です。**同じアカウント×リージョンで 1 回だけ実行します。**

```bash
cd infra
npm install
npx cdk bootstrap aws://<AWSアカウントID>/ap-northeast-1
```

**AWSコンソールでの確認方法:**

1. CloudFormation コンソールを開く
2. `CDKToolkit` スタックが `CREATE_COMPLETE` になっていれば成功

> Bootstrap で作成されるのは CDK 専用の S3 バケット・IAM ロールのみ。
> 月額コストはほぼゼロ（S3 ストレージ数 KB 程度）。

---

## ステップ 5: デプロイ

```bash
cd infra   # ステップ 4 から続けている場合はスキップ
npx cdk deploy
```

**出力例:**

```
✅  IncidentApiStack

✨  Deployment time: 28.5s

Outputs:
IncidentApiStack.ApiEndpoint        = https://xxxxxxxxxx.execute-api.ap-northeast-1.amazonaws.com/incidents
IncidentApiStack.LambdaFunctionName = IncidentApiStack-IncidentHandler...

Stack ARN:
arn:aws:cloudformation:ap-northeast-1:123456789012:stack/IncidentApiStack/...
```

**AWSコンソールでの確認方法:**

| 確認場所 | 確認内容 |
|---------|---------|
| CloudFormation → スタック一覧 | `IncidentApiStack` が `CREATE_COMPLETE` |
| Lambda → 関数一覧 | `IncidentApiStack-IncidentHandler...` が存在する |
| API Gateway → API 一覧 | `incident-webhook-api` が存在する |

### デプロイ後の動作確認

```bash
# 正常リクエスト（severity=4 は有効範囲）
curl -X POST https://<API_ID>.execute-api.ap-northeast-1.amazonaws.com/incidents \
  -H "Content-Type: application/json" \
  -d '{"id":"INC-001","title":"S3 bucket made public","severity":4,"source":"SecurityHub"}'
# → {"status": "ok", "incident_id": "INC-001"}

# VULN-001 の再現（severity=-1 は範囲外だが現状は通過してしまう）
curl -X POST https://<API_ID>.execute-api.ap-northeast-1.amazonaws.com/incidents \
  -H "Content-Type: application/json" \
  -d '{"id":"INC-002","title":"Test","severity":-1,"source":"Test"}'
# → {"status": "ok", "incident_id": "INC-002"}  ← 修正前は 200 で返ってしまう
```

---

## ステップ 6: Continuum と Kiro の連携フロー

### 全体像

```
[1] AWS Continuum
    src/ のコードをスキャン
    → VULN-001（severity 値域チェック漏れ）を検出
    → 修正案（値域チェックの追加）を提示
         ↓ 修正指示を受け取る
[2] Kiro
    fix/vuln-001-severity-validation ブランチを作成
    src/handlers/incident_handler.py に値域チェックを追加
    tests/test_incident_handler.py の xfail を通常テストに変更
    pytest を実行してテスト通過を確認
    Pull Request を作成（自動マージはしない）
         ↓ PR 作成
[3] 人間（レビュアー）
    PR の差分・テスト結果を確認 → 承認 → マージ
         ↓ マージ後
[4] 確認
    pytest を実行 → 2 xfailed が 0 になり 15 passed に変わることで修正完了を確認
```

### Kiro へ渡すプロンプト

Continuum のスキャン結果が出たら、以下のプロンプトをそのまま Kiro にコピー＆ペーストしてください。

```
以下の AWS Continuum の検出結果を修正して PR を作成してください。

[ここに Continuum の検出内容・修正案を貼り付け]
```

**プロンプト使用例（VULN-001 の場合）:**

```
以下の AWS Continuum の検出結果を修正して PR を作成してください。

ファイル: src/handlers/incident_handler.py
検出内容: _parse_payload() 関数で severity フィールドの値域チェックが行われていない。
          負数・5 超の整数がそのまま受け入れられる（例: severity=-1, severity=99999）。
修正案:   int() キャスト後に 1 〜 5 の範囲チェックを追加し、
          範囲外の場合は ValueError を送出する。
```

> **作業スコープとルールは自動適用されます。**
> Kiro は `.kiro/steering/scope.md` を常時参照しており、
> `src/` と `tests/` のみ変更・`infra/` や `.github/workflows/` には触れない・
> `main` への直接コミット禁止・自動マージ禁止などのルールがプロンプトなしで適用されます。
> 利用者はプロンプトに検出内容を貼るだけで構いません。

### AWSコンソールでの確認箇所

**AWS Continuum:**

- コンソール → Continuum → スキャン結果
- 検出された所見に VULN-001 相当のエントリ（`severity` の入力検証不備）があることを確認
- 提示された修正案に「1〜5 の範囲チェックを追加する」旨が含まれることを確認

**Kiro（PR 確認）:**

- GitHub リポジトリ → Pull Requests
- Kiro が作成したブランチ `fix/vuln-001-severity-validation` の差分を確認
- 変更が `src/` と `tests/` のみに留まっていること（`infra/` は変更されていないこと）を確認

---

## ステップ 7: 低コスト運用と後片付け

### コスト構造の確認

| リソース | 課金モデル | 検証中の目安 |
|---------|-----------|-------------|
| Lambda | リクエスト数 × 実行時間 | テスト数十回なら $0.00 |
| API Gateway HTTP API | リクエスト数 | テスト数十回なら $0.00 |
| CloudWatch Logs | ログ保存量 | 数 KB なら $0.00 |
| CDKToolkit S3 | 保存量 | 数 KB → $0.001 未満/月 |

常時稼働する NAT Gateway・RDS・専用 VPC は含まないため、
**リクエストがなければ費用はほぼゼロ**です。

### AWS Budgets の設定（推奨）

万一の想定外課金を検知するため、コンソールで予算アラートを設定します。

1. AWS コンソール → `Billing and Cost Management` → `Budgets`
2. `予算を作成` → `コスト予算`
3. 設定値:
   ```
   予算名:    continuum-lab-budget
   金額:      $5.00 / 月
   アラート:  実際のコストが 80%（$4.00）に達したらメール通知
   ```

### 検証終了後のリソース削除

```bash
cd infra
npx cdk destroy
```

確認プロンプトに `y` と入力すると Lambda・API Gateway が削除されます。

**削除後にコンソールで確認する場所:**

1. CloudFormation → `IncidentApiStack` が消えていること
2. Lambda → 関数一覧に `IncidentHandler` がないこと
3. API Gateway → `incident-webhook-api` がないこと

> CDKToolkit スタック（Bootstrap で作成）は残したままで問題ありません。
> 削除したい場合は CloudFormation から手動で削除してください。

---

## ブランチ戦略と PR ルール

### ブランチ命名規則

```
fix/vuln-001-severity-validation    # Kiro が作成する修正ブランチ
feat/<機能名>                        # 機能追加
docs/<対象>                          # ドキュメントのみの変更
```

### PR に含めるべき内容

- **変更の概要**: 何を・なぜ修正したか
- **修正前後のコード差分**
- **テスト結果**: `pytest -v` の出力全文
- **カバレッジ**: `--cov=src --cov-report=term-missing` の結果
- **`xfail` を外した根拠**: 値域チェックが追加されたことの確認

### マージ条件

- [ ] すべてのテストが `PASSED`（`xfailed` が 0）
- [ ] `src/` のカバレッジが 100% を維持
- [ ] `infra/` に変更が含まれていない
- [ ] レビュアーが 1 名以上承認済み

---

## セキュリティ上の注意事項

- AWS 認証情報をコードにハードコードしない（環境変数・IAM ロールを使用する）
- `cdk.context.json` はデプロイ済み環境のアカウント情報を含むため `.gitignore` で除外済み
- `main` ブランチへの直接 push を禁止するブランチ保護ルールを GitHub で設定すること
  - Settings → Branches → Branch protection rules → `Require a pull request before merging`

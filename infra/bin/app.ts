#!/usr/bin/env node
/**
 * CDK アプリケーションエントリポイント
 *
 * ⚠️  このディレクトリ (infra/) は AI 診断・自動修正の対象外です。
 *     変更は必ず人間によるレビューを経てからマージしてください。
 *     詳細は .kiro/steering/scope.md および README.md を参照。
 */
import * as cdk from "aws-cdk-lib";
import { IncidentApiStack } from "../lib/incident-api-stack";

const app = new cdk.App();

new IncidentApiStack(app, "IncidentApiStack", {
  env: {
    account: process.env.CDK_DEFAULT_ACCOUNT,
    region: process.env.CDK_DEFAULT_REGION ?? "ap-northeast-1",
  },
  description:
    "Continuum/DevOps Agent/Kiro 連携検証用 — Lambda + HTTP API (最小構成)",
});

/**
 * IncidentApiStack
 *
 * 常時稼働リソースを持たない最小コスト構成:
 *   Lambda (従量課金) + API Gateway HTTP API (従量課金)
 *
 * 意図的に以下のコスト増加要因を排除している:
 *   - NAT Gateway
 *   - RDS / DynamoDB (今回はロギングなし)
 *   - 専用 VPC (デフォルト VPC を使用しない — Lambda はパブリックエンドポイント)
 *
 * ⚠️  このファイルは AI 診断・自動修正の対象外です。
 */
import * as path from "path";
import * as cdk from "aws-cdk-lib";
import * as apigwv2 from "aws-cdk-lib/aws-apigatewayv2";
import * as integrations from "aws-cdk-lib/aws-apigatewayv2-integrations";
import * as lambda from "aws-cdk-lib/aws-lambda";
import { Construct } from "constructs";

export class IncidentApiStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // ── Lambda 関数 ───────────────────────────────────────────────────────
    const incidentFn = new lambda.Function(this, "IncidentHandler", {
      runtime: lambda.Runtime.PYTHON_3_12,
      handler: "handlers.incident_handler.lambda_handler",
      // src/ ディレクトリをそのままパッケージとしてデプロイ
      code: lambda.Code.fromAsset(path.join(__dirname, "../../src")),
      timeout: cdk.Duration.seconds(10),
      memorySize: 128, // 最小メモリ — コスト最小化
      description: "インシデント Webhook 受信ハンドラ (検証用)",
      environment: {
        LOG_LEVEL: "INFO",
        POWERTOOLS_SERVICE_NAME: "incident-handler",
      },
      // 注意: reservedConcurrentExecutions は設定しない
      // アカウントの UnreservedConcurrentExecution が最低 10 必要なため、
      // 小さい値を設定するとデプロイが失敗する。検証用途では制限不要。
    });

    // ── API Gateway HTTP API ───────────────────────────────────────────────
    const httpApi = new apigwv2.HttpApi(this, "IncidentApi", {
      apiName: "incident-webhook-api",
      description: "インシデント Webhook エンドポイント (検証用)",
    });

    httpApi.addRoutes({
      path: "/incidents",
      methods: [apigwv2.HttpMethod.POST],
      integration: new integrations.HttpLambdaIntegration(
        "IncidentIntegration",
        incidentFn
      ),
    });

    // ── 出力 ──────────────────────────────────────────────────────────────
    new cdk.CfnOutput(this, "ApiEndpoint", {
      value: `${httpApi.apiEndpoint}/incidents`,
      description: "Webhook エンドポイント URL",
    });

    new cdk.CfnOutput(this, "LambdaFunctionName", {
      value: incidentFn.functionName,
      description: "Lambda 関数名",
    });
  }
}

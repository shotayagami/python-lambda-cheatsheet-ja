# AWS Lambda

この文書は Java で書いてきた Lambda のハンドラー・初期化・SDK の使い方について、Python での書き方を対応させて示します。
API Gateway・DynamoDB・SQS との連携や、SAM によるデプロイの手順は、関連リポジトリの [aws-lambda-tutorial](https://github.com/shotayagami/aws-lambda-tutorial) で扱います。
Python の文法・型ヒント・pytest は [基本文法](01-basics.md) から [プロジェクト構成と開発ツール](05-project-and-tools.md) までの文書を、Java の癖で踏む誤りは [落とし穴](07-pitfalls.md) を参照してください。

## 早見表

Java で書いていたものを Java の列で探し、同じ行の Python の列で書き方を確かめてください。

| 項目 | Java | Python |
|---|---|---|
| ハンドラー | `RequestHandler<I, O>` を実装し、`handleRequest(I input, Context context)` を書く | `def lambda_handler(event, context):` を書く |
| ハンドラー設定 | `example.OrderHandler` | `lambda_function.lambda_handler` |
| 入力 | ランタイムが record (Java 16 以降) やクラスにデシリアライズする | `dict` (辞書) のまま受け取る |
| 初期化 | `static` フィールドとコンストラクター | モジュールの先頭 (関数の外) |
| SDK のクライアント | `S3Client.builder().build()` | `boto3.client("s3")` |
| サービスの例外 | `S3Exception` など | `botocore.exceptions.ClientError` |
| ログ | `context.getLogger().log(...)` | 標準ライブラリの `logging` か `print` (構造化ログには Powertools の `Logger`) |
| context の型 | `com.amazonaws.services.lambda.runtime.Context` | Powertools の `LambdaContext` (型ヒント) |
| テスト | JUnit | pytest |
| ランタイム | `java21` など | `python3.13` など |

## ハンドラー

Java ではインターフェースを実装したクラスのメソッドがハンドラーになりますが、Python ではモジュールに書いた関数がそのままハンドラーになります。
次の Java の例は入力の型に record を使っており、Lambda で record の入力を扱うことができるのは java17 以降のランタイムです。

```java
package example;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;

public class OrderHandler implements RequestHandler<OrderHandler.Order, String> {

    public record Order(String orderId, double amount, String item) {}

    @Override
    public String handleRequest(Order event, Context context) {
        context.getLogger().log("order " + event.orderId());
        return "Success";
    }
}
```

```python
# lambda_function.py
def lambda_handler(event, context):
    order_id = event["orderId"]
    return f"Success: {order_id}"


# ローカルではただの関数として呼べる
event = {"orderId": "12345", "amount": 199.99, "item": "Wireless Headphones"}
assert lambda_handler(event, None) == "Success: 12345"
```

引数は 2 つ必須で、`event` と `context` という名前は慣例です。
関数の設定に書くハンドラーの文字列は、次のように対応します。

| 書き方 | ハンドラー設定の形 | 例 |
|---|---|---|
| Java (インターフェースを実装したクラス) | `パッケージ.クラス` | `example.OrderHandler` |
| Java (インターフェースを実装しないクラス) | `パッケージ.クラス::メソッド` | `example.Handler::mainHandler` |
| Python | `ファイル名.関数名` | `lambda_function.lambda_handler` |

`async def` で書いたハンドラーは使うことができないため、ハンドラーは通常の `def` で書いてください。

## event と context

Java のランタイムは入力を record やクラスにデシリアライズしますが、Python の `event` は `dict` (辞書) のまま届きます。
必ずあるキーは `event["orderId"]` で、無いこともあるキーは `event.get("items", [])` で取り出します。
`context` は Java の `Context` と同じく呼び出しの情報を持ちますが、Python では残り時間を除いてメソッドではなく属性で読みます。

| Python | Java | 内容 |
|---|---|---|
| `context.aws_request_id` | `getAwsRequestId()` | 呼び出しの ID |
| `context.function_name` | `getFunctionName()` | 関数名 |
| `context.function_version` | `getFunctionVersion()` | 関数のバージョン |
| `context.invoked_function_arn` | `getInvokedFunctionArn()` | 呼び出しに使われた ARN |
| `context.memory_limit_in_mb` | `getMemoryLimitInMB()` | 割り当てたメモリ |
| `context.log_group_name`、`context.log_stream_name` | `getLogGroupName()`、`getLogStreamName()` | ログの出力先 |
| `context.get_remaining_time_in_millis()` | `getRemainingTimeInMillis()` | タイムアウトまでの残り時間 (ミリ秒) |

ローカルで呼ぶときは本物の `context` が無いため、使う属性だけを持つ代わりのオブジェクトを渡します。

```python
from dataclasses import dataclass


@dataclass
class FakeContext:
    aws_request_id: str = "00000000-0000-0000-0000-000000000000"

    def get_remaining_time_in_millis(self) -> int:
        return 3000


def lambda_handler(event, context):
    order_id = event["orderId"]          # 必ずあるキー (無ければ KeyError)
    items = event.get("items", [])       # 無いこともあるキーは get で既定値
    return {
        "orderId": order_id,
        "count": len(items),
        "requestId": context.aws_request_id,
        "hasTime": context.get_remaining_time_in_millis() > 1000,
    }


result = lambda_handler({"orderId": "A-1", "items": [{"sku": "x"}, {"sku": "y"}]}, FakeContext())
assert result == {"orderId": "A-1", "count": 2, "requestId": "00000000-0000-0000-0000-000000000000", "hasTime": True}
assert lambda_handler({"orderId": "A-2"}, FakeContext())["count"] == 0
```

## 初期化とコールドスタート

Java では static なコードとコンストラクターが最初の呼び出しの前の初期化で実行され、Python ではモジュールの先頭 (関数の外) に書いたコードがこれに当たります。
実行環境が再利用される間は、モジュールの先頭で作ったクライアントや設定値が次の呼び出しでもそのまま使われるため、呼び出しごとに作り直す時間を省くことができます。

```python
import os

import boto3

# モジュールの先頭: 実行環境ごとに 1 回だけ動く (Java の static 初期化に当たる)
TABLE_NAME = os.environ.get("TABLE_NAME", "orders")
dynamodb = boto3.client("dynamodb")


def lambda_handler(event, context):
    # ハンドラーの中: 呼び出しのたびに動く
    return {"table": TABLE_NAME, "client": type(dynamodb).__name__}


assert lambda_handler({}, None) == {"table": "orders", "client": "DynamoDB"}
```

Lambda の実行環境では環境変数 `AWS_DEFAULT_REGION` が設定されていますが、このコードを手元で動かすときは自分でこの変数を設定しないと `boto3.client("dynamodb")` が `NoRegionError` になります。
コールドスタートと呼ばれる起動の遅れの最も大きな要因は、関数のコードの読み込み・ランタイムの起動・初期化のコードの実行にかかる時間です。
モジュールの変数は呼び出しをまたいで残るため、利用者ごとのデータやイベントの中身をモジュールの変数に置かないでください。
SnapStart はバージョンを発行したときに初期化を済ませた実行環境のスナップショットを取り、そこから新しい実行環境を再開して起動を速くする機能です。
Java 11 以降に加えて Python 3.12 以降でも使うことができますが、次の条件があります。

- 発行したバージョンと、それを指すエイリアスだけで使うことができ、`$LATEST` では使うことができません。
- プロビジョニングされた同時実行、EFS、Amazon S3 Files、512 MB を超える一時ストレージとは併用できません。

## boto3 と AWS SDK for Java

Python の AWS SDK は boto3 で、AWS SDK for Java 2.x とは次のように対応します。

| 項目 | AWS SDK for Java 2.x | boto3 |
|---|---|---|
| クライアントの作成 | `S3Client.builder().build()` | `boto3.client("s3")` |
| 置き場所 | `private static final` フィールド | モジュールの先頭 |
| API の呼び出し | `putObject(PutObjectRequest, RequestBody)` | `s3.put_object(Bucket=..., Key=..., Body=...)` |
| 戻り値 | 型付きのレスポンス | `dict` |
| サービスの例外 | `S3Exception` など | `botocore.exceptions.ClientError` |
| エラーコード | `e.awsErrorDetails().errorCode()` | `e.response["Error"]["Code"]` |
| エラーメッセージ | `e.awsErrorDetails().errorMessage()` | `e.response["Error"]["Message"]` |

Java ではサービスごとの例外クラスで catch を分けますが、boto3 では `ClientError` を受けてエラーコードの文字列で分けます。
`s3.exceptions.NoSuchKey` のようにクライアントが持つ例外クラス (`ClientError` のサブクラス) で受けることもできますが、例外クラスの無いエラーコードもあるため、次の例では `ClientError` とエラーコードで分けます。

```python
import boto3
from botocore.exceptions import ClientError
from botocore.stub import Stubber

s3 = boto3.client("s3")


def read_text(bucket: str, key: str) -> str | None:
    try:
        obj = s3.get_object(Bucket=bucket, Key=key)
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            return None
        raise
    return obj["Body"].read().decode("utf-8")


with Stubber(s3) as stub:
    stub.add_client_error("get_object", service_error_code="NoSuchKey", http_status_code=404)
    assert read_text("my-bucket", "missing.txt") is None
```

扱わないエラーコードは上の例のように `raise` で投げ直します。

## 型ヒント

Lambda の公式文書のうち [Python handler](https://docs.aws.amazon.com/lambda/latest/dg/python-handler.html) のページは `def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:` のように型ヒントを付けた例を示し、AWS の型には `aws-lambda-typing` パッケージを案内しています。
ライブラリの [Powertools for AWS Lambda](#powertools-for-aws-lambda) (後述) を入れているなら、`context` には `LambdaContext` を付けることができます。

```python
from types import SimpleNamespace
from typing import Any

from aws_lambda_powertools.utilities.typing import LambdaContext


# 公式文書の例の Dict[str, Any] は、組み込みの dict[str, Any] でも書ける
def lambda_handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    return {"statusCode": 200, "body": context.function_name}


# 型ヒントは実行時に検査されないので、テストでは代わりのオブジェクトを渡せる
fake = SimpleNamespace(function_name="order-function")
assert lambda_handler({}, fake) == {"statusCode": 200, "body": "order-function"}
```

型ヒントは実行時に強制されないため、型の検査には mypy などの型検査器を使います (詳しくは [例外と型ヒント](04-exceptions-and-types.md) を参照してください)。

## Powertools for AWS Lambda

Powertools for AWS Lambda (Python) は、Logger・Tracer・Metrics・Event Handler・Parameters・Parser・Batch Processing・Idempotency・Validation・イベントのデータクラス (Event Source Data Classes) などの機能をまとめたライブラリです。
対応する Python は 3.10〜3.14 で、次のコマンドで入れます (追加の機能は `[tracer]` `[parser]` `[all]` などを付けて入れます)。

```bash
pip install "aws-lambda-powertools"
```

### Logger

`Logger` は JSON 形式のログを出力し、`@logger.inject_lambda_context` を付けると、関数名やリクエスト ID などの context の情報と、コールドスタートかどうかをログに加えます。

```python
from dataclasses import dataclass

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.typing import LambdaContext

logger = Logger()  # サービス名は環境変数 POWERTOOLS_SERVICE_NAME から読む


@logger.inject_lambda_context
def lambda_handler(event: dict, context: LambdaContext) -> dict:
    logger.info("order received", extra={"order_id": event["orderId"]})
    return {"ok": True}


@dataclass
class FakeContext:
    function_name: str = "order-function"
    memory_limit_in_mb: int = 128
    invoked_function_arn: str = "arn:aws:lambda:ap-northeast-1:123456789012:function:order-function"
    aws_request_id: str = "00000000-0000-0000-0000-000000000000"


assert lambda_handler({"orderId": "A-1"}, FakeContext()) == {"ok": True}
```

### Event Handler

`APIGatewayRestResolver` を使うと、API Gateway のイベントを Spring の `@GetMapping` のようにパスとメソッドで関数へ振り分けることができます。

```python
import json
from dataclasses import dataclass

from aws_lambda_powertools.event_handler import APIGatewayRestResolver
from aws_lambda_powertools.utilities.typing import LambdaContext

app = APIGatewayRestResolver()


@app.get("/orders/<order_id>")
def get_order(order_id: str) -> dict:
    return {"orderId": order_id}


def lambda_handler(event: dict, context: LambdaContext) -> dict:
    return app.resolve(event, context)


event = {"httpMethod": "GET", "path": "/orders/A-1", "headers": {}, "requestContext": {}}
response = lambda_handler(event, None)
assert response["statusCode"] == 200
assert json.loads(response["body"]) == {"orderId": "A-1"}
```

### イベントのデータクラス

`event_source` デコレーターとデータクラスを使うと、`event` を dict のキーではなくプロパティで読むことができ、Java の aws-lambda-java-events の型 (`SQSEvent` など) に近い書き方になります。

```python
from aws_lambda_powertools.utilities.data_classes import APIGatewayProxyEvent, event_source
from aws_lambda_powertools.utilities.typing import LambdaContext


@event_source(data_class=APIGatewayProxyEvent)
def lambda_handler(event: APIGatewayProxyEvent, context: LambdaContext) -> dict:
    user = event.get_query_string_value("user", default_value="guest")   # キーが無いときは既定値を返す
    return {"statusCode": 200, "body": f"{event.http_method} {event.path} {user}"}


raw = {"httpMethod": "GET", "path": "/hello", "queryStringParameters": {"user": "duke"}}
assert lambda_handler(raw, None)["body"] == "GET /hello duke"
```

Tracer・Idempotency などのほかの機能は、[Powertools の公式文書](https://docs.aws.amazon.com/powertools/python/latest/) を参照してください。

## デプロイパッケージとランタイム

デプロイパッケージの形は zip とコンテナイメージの 2 つで、レイヤーは zip の関数にだけ追加することができ、大きさの上限は次のとおりです。

| 形 | 大きさの上限 |
|---|---|
| zip のデプロイパッケージ | 直接アップロードは圧縮後 50 MB、展開後はレイヤーを含めて 250 MB |
| レイヤー (zip の関数に追加) | zip のデプロイパッケージと合わせて展開後 250 MB |
| コンテナイメージ | 展開後 10 GB |

パッケージの作り方と SAM によるデプロイは、関連リポジトリの [aws-lambda-tutorial](https://github.com/shotayagami/aws-lambda-tutorial) を参照してください。
Amazon Linux 2 は 2026-06-30 にサポートが終了しているため、新しく作る関数には Amazon Linux 2023 のランタイムを選んでください。

| 言語 | ランタイム識別子 | OS | 廃止予定日 |
|---|---|---|---|
| Python | `python3.15`、`python3.14`、`python3.13` | Amazon Linux 2023 | 2029-06-30 |
| Python | `python3.12` | Amazon Linux 2023 | 2028-10-31 |
| Python | `python3.11` | Amazon Linux 2 | 2027-06-30 |
| Java | `java25`、`java21`、`java17.al2023`、`java11.al2023`、`java8.al2023` | Amazon Linux 2023 | 2029-06-30 |
| Java | `java17`、`java11`、`java8.al2` | Amazon Linux 2 | 2027-06-30 |

## ローカルテスト

Python のハンドラーはただの関数なので、pytest から `event` の `dict` と代わりの `context` を渡して直接呼ぶことができます。

```python
import json

import pytest


def lambda_handler(event, context):
    body = json.loads(event["body"])
    if "orderId" not in body:
        return {"statusCode": 400, "body": json.dumps({"error": "orderId is required"})}
    return {"statusCode": 200, "body": json.dumps({"orderId": body["orderId"]})}


@pytest.mark.parametrize(
    ("body", "status"),
    [({"orderId": "A-1"}, 200), ({}, 400)],
)
def test_lambda_handler(body, status):
    event = {"body": json.dumps(body)}
    assert lambda_handler(event, None)["statusCode"] == status
```

boto3 の呼び出しは [boto3 の節](#boto3-と-aws-sdk-for-java) の `Stubber` で差し替え、フィクスチャ (`fixture`) や monkeypatch は [プロジェクト構成と開発ツール](05-project-and-tools.md) を参照してください。

## 主な制限

関数を設計する前に確かめておく主な上限は、次のとおりです。

| 項目 | 上限 |
|---|---|
| タイムアウト | 1,800 秒 (30 分) |
| メモリ | 128 MB〜10,240 MB (1 MB 単位) |
| `/tmp` (一時ストレージ) | 512 MB〜10,240 MB |
| デプロイパッケージ | [デプロイパッケージとランタイム](#デプロイパッケージとランタイム) の表を参照 |

## 参考

本文の Lambda の数値と仕様は、2026-12-12 時点の次の公式文書に基づきます。

| 内容 | 出典 |
|---|---|
| ランタイムと廃止予定日 | [Lambda runtimes](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html) |
| Python のハンドラー、初期化、型ヒント | [Python handler](https://docs.aws.amazon.com/lambda/latest/dg/python-handler.html) |
| Python の context | [Python context](https://docs.aws.amazon.com/lambda/latest/dg/python-context.html) |
| Python のログ (`logging`、`print`) | [Python logging](https://docs.aws.amazon.com/lambda/latest/dg/python-logging.html) |
| Java のハンドラー、初期化、record の入力 | [Java handler](https://docs.aws.amazon.com/lambda/latest/dg/java-handler.html) |
| Java の context | [Java context](https://docs.aws.amazon.com/lambda/latest/dg/java-context.html) |
| SnapStart、コールドスタートの要因 | [Lambda SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html) |
| 実行環境の環境変数 (`AWS_DEFAULT_REGION`) | [Lambda environment variables](https://docs.aws.amazon.com/lambda/latest/dg/configuration-envvars.html) |
| レイヤー | [Lambda layers](https://docs.aws.amazon.com/lambda/latest/dg/chapter-layers.html) |
| 主な制限 | [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) |
| Powertools for AWS Lambda (Python) | [Powertools for AWS Lambda (Python)](https://docs.aws.amazon.com/powertools/python/latest/) |

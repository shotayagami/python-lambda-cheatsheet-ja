# Java 経験者のための Python / AWS Lambda チートシート

このリポジトリは、Java で開発してきたエンジニアが Python で AWS Lambda の関数を書くときに、Java の書き方から Python の書き方を引くための対応表です。
各文書は Java と Python の書き方を表とコードで並べており、Python のコードはすべて CI で実行して動作を確かめています。

## 対象読者

Java (Java 8〜21) で業務システムを書いてきて、これから Python で Lambda の関数を書く人を想定しています。
Python は初めてか、少し触った程度の知識で読むことができるように書いています。
API Gateway・DynamoDB・SAM といった Lambda の詳しい使い方は扱わず、[関連リポジトリ](#関連リポジトリ)に譲ります。

## 前提とするバージョン

- Python のコードは 3.12・3.13・3.14 のどれでも動く書き方にそろえています。
- Java の例は Java 21 の書き方を基準にしており、Java 8 に無い機能には各文書で最初に使う所に「(Java NN 以降)」を添えています。
- Lambda では、サポート中の Python ランタイムのうち python3.12・python3.13・python3.14 を対象にしています ([Lambda runtimes](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html))。

Java 8 に無い機能ごとの、使うことができる最小のバージョンと Java 8 での書き方は次のとおりです。

| 機能 | 必要なバージョン | Java 8 での書き方 |
|---|---|---|
| `List.of`・`Map.of`・`Set.of` | Java 9 以降 | `Collections.unmodifiableList(Arrays.asList(1, 2))` など |
| jshell | Java 9 以降 | 無し (クラスを書いてコンパイルする) |
| `var` (try-with-resources の中の `var` を含む) | Java 10 以降 | `int n = 10;` のように型を書く |
| `String.strip()` | Java 11 以降 | `trim()` (全角空白は除かない) |
| `Files.readString`・`Path.of` | Java 11 以降 | `new String(Files.readAllBytes(path), StandardCharsets.UTF_8)`・`Paths.get` |
| switch 式 (アロー形式・複数ラベル) | Java 14 以降 | `break` を書く switch 文 |
| テキストブロック・`String.formatted` | Java 15 以降 | 文字列の連結・`String.format` |
| record | Java 16 以降 | final フィールド、コンストラクター、`equals`・`hashCode`・`toString` を書いた class |
| `Stream.toList()` | Java 16 以降 | `collect(Collectors.toList())` |

## 文書の一覧

| 文書 | 扱う内容 |
|---|---|
| [01. 基本文法](docs/01-basics.md) | 実行の仕方とインデント、変数と動的型付け、数値と文字列、演算子、制御構文、関数 |
| [02. コレクションと内包表記](docs/02-collections.md) | `list` (リスト)・`dict` (辞書)・`set` (集合)・`tuple` (タプル) と Java のコレクション、内包表記と Stream API、`collections` |
| [03. クラスとオブジェクト指向](docs/03-classes.md) | class と `self`、継承、ABC と Protocol、`@dataclass` と record、Enum |
| [04. 例外と型ヒント](docs/04-exceptions-and-types.md) | `try`/`except`、`with` と try-with-resources、型ヒントと型検査器 |
| [05. プロジェクト構成と開発ツール](docs/05-project-and-tools.md) | モジュールとパッケージ、uv と `pyproject.toml`、pytest、ruff、標準ライブラリの対応 |
| [06. AWS Lambda](docs/06-lambda.md) | ハンドラー、event と context、boto3、Powertools for AWS Lambda、デプロイとローカルテスト |
| [07. Java の癖で踏む落とし穴](docs/07-pitfalls.md) | 可変のデフォルト引数、`==` と `is`、整数の割り算、スコープ、クロージャ |

初めて Python を書く人には 01 から順に読むことを勧めます。
すぐに Lambda の関数を書く必要がある人は、01、06、07 の順に読むと、ハンドラーの書き方と Java の癖で誤りやすい点を先に押さえることができます。

## 30 秒早見表

| やりたいこと | Java | Python |
|---|---|---|
| 変数を宣言する | `var n = 10;` | `n = 10` |
| 値が無いことを表す | `null` | `None` |
| 真偽値と論理演算 | `true` `false` `&&` `\|\|` `!` | `True` `False` `and` `or` `not` |
| 条件で値を選ぶ | `n > 5 ? "big" : "small"` | `"big" if n > 5 else "small"` |
| 決まった回数を繰り返す | `for (var i = 0; i < n; i++)` | `for i in range(n):` |
| 文字列に値を埋め込む | `"%s=%d".formatted(k, v)` | `f"{k}={v}"` |
| 値が等しいか / 同じオブジェクトか | `a.equals(b)` / `a == b` | `a == b` / `a is b` |
| リスト | `List.of(1, 2)`、`new ArrayList<>()` | `[1, 2]` (`list`) |
| マップ | `Map.of("a", 1)`、`new HashMap<>()` | `{"a": 1}` (`dict`) |
| 不変のデータの入れ物 | `record Point(int x, int y) {}` | `@dataclass(frozen=True)` を付けた class |
| 例外を受ける | `catch (IOException e)` | `except OSError as e:` |
| Lambda のハンドラー | `handleRequest(I input, Context context)` | `def lambda_handler(event, context):` |

表の一部をコードにすると、次のようになります。

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    x: int
    y: int


def lambda_handler(event, context):
    name = event.get("name", "world")
    return {"statusCode": 200, "body": f"Hello, {name}"}


n = 10
value = None
assert value is None and n > 5
assert ("big" if n > 5 else "small") == "big"

total = 0
for i in range(n):
    total += i
assert total == 45

k, v = "a", 1
assert f"{k}={v}" == "a=1"
assert Point(1, 2) == Point(1, 2)  # equals と同じく値で比べる

try:
    open("missing.txt")
except OSError as e:
    assert isinstance(e, FileNotFoundError)

assert lambda_handler({"name": "Java"}, None)["body"] == "Hello, Java"
```

`==` と `is` の違い ([等価と同一の比較](docs/07-pitfalls.md#等価と同一の比較)) や整数の割り算 ([整数どうしの割り算](docs/07-pitfalls.md#整数どうしの割り算)) のように、Java と同じ記号でも意味が変わる書き方は、07 の各節で説明しています。

## サンプルの確かめ方

文書の中の Python のコードブロックは、1 つずつ単独で実行でき、値は `print` ではなく `assert` で示しています。
手元で確かめるときは、[uv](https://docs.astral.sh/uv/) を導入したうえで、リポジトリのルートで次のコマンドを実行します。

```bash
uv sync
uv run python scripts/check_snippets.py README.md docs/*.md
```

`def test_` を含むブロックは pytest で実行され、どのブロックも AWS には接続しませんが、boto3 のクライアントを作るブロックは、検査スクリプトが環境変数で設定する `AWS_DEFAULT_REGION` とダミーの資格情報を前提にしています。
GitHub Actions は main への push と pull request のたびに、上のコマンドと同じ検査を Python 3.12・3.13・3.14 のそれぞれで実行します。

## 関連リポジトリ

[aws-lambda-tutorial](https://github.com/shotayagami/aws-lambda-tutorial) は Python を知っている人向けの Lambda の速習ガイドで、API Gateway・DynamoDB・SAM・SQS・Cognito を扱います。
このリポジトリで Python の書き方に慣れてから、そちらで Lambda と周辺のサービスの使い方を学ぶ順を勧めます。

## ライセンス

このリポジトリの文書とコードは [CC0 1.0](LICENSE) で公開しており、許諾を取らずに複製・改変・再配布することができます。

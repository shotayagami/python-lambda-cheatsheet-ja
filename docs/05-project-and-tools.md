# プロジェクト構成と開発ツール

このページでは、Java のビルドツール、テストフレームワーク、ログや日時のライブラリに当たる Python のツールを、対応表とコードで示します。
Java で手が覚えている作業の多くは、次の表の右の列のツールでほぼ同じ手順のまま行うことができます。

| 用途 | Java | Python |
|---|---|---|
| ビルドと依存関係の管理 | Maven / Gradle | uv |
| ビルドの設定ファイル | `pom.xml` / `build.gradle` | `pyproject.toml` |
| 依存関係のバージョンの固定 | Gradle のロックファイル | `uv.lock` |
| ライブラリの公開先 | Maven Central | PyPI |
| ライブラリを置く場所 | `~/.m2` とクラスパス | プロジェクトごとの仮想環境 (`.venv`) |
| JDK の切り替え | SDKMAN! など | `uv python install` / `uv python pin` |
| テスト | JUnit 5 | pytest |
| モック | Mockito | pytest の `monkeypatch`、`unittest.mock` |
| 静的検査 | Checkstyle / SpotBugs / PMD | `ruff check` |
| 整形 | google-java-format / Spotless | `ruff format` |
| 型の検査 | `javac` | mypy などの型検査器 ([例外と型ヒント](04-exceptions-and-types.md)) |
| ログ | SLF4J + Logback | `logging` |

## モジュールとパッケージと import

Python では 1 つの `.py` ファイルがモジュール (module) になり、モジュールを入れたディレクトリがパッケージ (package) になります。
Java はクラスを単位に import しますが、Python はモジュールを単位に取り込み、その中の関数・クラス・変数を使います。

| Java | Python |
|---|---|
| `package com.example.orders;` をファイルの先頭で宣言する | 宣言は無い。ディレクトリの位置でパッケージ名が決まる |
| 1 ファイルに public クラスが 1 つ | 1 ファイルに関数・クラス・変数をいくつでも置ける |
| `import com.example.orders.Order;` | `from orders.models import Order` |
| `import com.example.orders.*;` | `from orders.models import *` (PEP 8 は避けるよう勧めている) |
| `import static java.lang.Math.sqrt;` | `from math import sqrt` |
| クラスパス | `sys.path` (import の検索パス) |

```text
orders/                 ← パッケージ (com.example.orders に当たる)
├── __init__.py
├── models.py           ← モジュール orders.models
└── services/
    ├── __init__.py
    └── payment.py      ← モジュール orders.services.payment
```

import の書き方は次の 4 つが基本です。

```python
import json                           # モジュールを取り込み、json.loads のように修飾して使う
import urllib.parse                   # パッケージ (urllib) の中のモジュール
from pathlib import Path              # 名前を指定して取り込む (import java.nio.file.Path; に近い)
from datetime import datetime as dt   # 別名を付ける

assert json.loads("[1, 2]") == [1, 2]
assert urllib.parse.quote("a b") == "a%20b"
assert Path("/tmp") / "a.txt" == Path("/tmp/a.txt")
assert dt(2026, 12, 12).year == 2026
```

同じパッケージの中のモジュールは、`from .models import Order` のように `.` で始まる相対 import でも参照できます。
モジュールの先頭に書いたコードは最初の import のときに一度だけ実行され、2 回目からは `sys.modules` に残った同じモジュールのオブジェクトが返ります。

```python
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    pkg = Path(tmp, "orders")
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "models.py").write_text("LOADED = []\nLOADED.append('models')\n")
    sys.path.insert(0, tmp)

    import orders.models
    import orders.models as again   # 2 回目はモジュールを実行し直さない

    assert again is orders.models
    assert again.LOADED == ["models"]
    assert "orders.models" in sys.modules
```

Lambda のハンドラーの外に書く初期化コードも、ハンドラーを書いたファイル (モジュール) の先頭のコードとして、最初の import のときに一度だけ実行されます ([AWS Lambda](06-lambda.md))。

## `__init__.py` と src レイアウト

`__init__.py` はディレクトリを通常のパッケージにするファイルで、そのパッケージを初めて import したときに実行されます。
中身は空でかまいません。
`__init__.py` が無いディレクトリも名前空間パッケージ (PEP 420) として import できますが、これは複数のディレクトリに分かれた 1 つのパッケージをまとめるための仕組みです。
自分のプロジェクトのパッケージには `__init__.py` を置いてください。
プロジェクト全体は、パッケージを `src/` の下に置く src レイアウトにすると、Maven の `src/main/java` と `src/test/java` に近い形になります。

```text
orders/                      ← プロジェクトのルート
├── pyproject.toml           ← pom.xml / build.gradle に当たる
├── uv.lock                  ← 依存関係のバージョンを固定したファイル (コミットする)
├── .python-version          ← 使う Python のバージョン
├── .venv/                   ← 仮想環境 (コミットしない)
├── src/
│   └── orders/              ← src/main/java/com/example/orders に当たる
│       ├── __init__.py
│       └── pricing.py
└── tests/                   ← src/test/java に当たる
    └── test_pricing.py
```

src レイアウトでは、作業ディレクトリにある開発中のパッケージを誤って import せず、インストールしたパッケージでテストが動きます。
`uv init --package` で作ったプロジェクトでは、`uv run` が自分のパッケージも仮想環境にインストールするので、`tests/` のテストから `import orders` と書くことができます。

## Maven / Gradle と uv + pyproject.toml

uv は依存関係の管理、仮想環境の作成、Python 本体のインストール、テストやスクリプトの実行を 1 つのコマンドで担います。

| やりたいこと | Maven / Gradle | uv |
|---|---|---|
| プロジェクトを作る | `mvn archetype:generate` / `gradle init` | `uv init --package orders` |
| 依存関係を足す | `<dependency>` / `implementation(...)` | `uv add requests` |
| テスト用の依存関係を足す | `<scope>test</scope>` / `testImplementation(...)` | `uv add --dev pytest` |
| 依存関係を外す | 設定ファイルから消す | `uv remove requests` |
| ロックファイルどおりに入れる | (ビルドのたびに解決する) | `uv sync --locked` |
| テストを実行する | `mvn test` / `gradle test` | `uv run pytest` |
| プログラムを実行する | `mvn exec:java` / `gradle run` | `uv run orders` (`[project.scripts]` のコマンド) |
| 依存関係の木を見る | `mvn dependency:tree` / `gradle dependencies` | `uv tree` |
| 配布物を作る | `mvn package` / `gradle build` | `uv build` (wheel と sdist) |
| JDK を切り替える | SDKMAN! / toolchains | `uv python install 3.13` / `uv python pin 3.13` |

```bash
uv init --package orders     # src レイアウトのプロジェクトを作る
cd orders
uv add requests              # dependencies に追加し、uv.lock と .venv を更新する
uv add --dev pytest ruff     # 開発用の依存関係 (dependency-groups の dev) に追加する
uv run pytest                # .venv の pytest でテストを実行する
```

`uv add` は `pyproject.toml` に依存関係を書き、解決したバージョンを `uv.lock` に記録します。
`uv.lock` はリポジトリにコミットし、ほかの開発者や CI は `uv sync --locked` で、`uv.lock` を書き換えずに同じバージョンの依存関係をそろえます。

```toml
# バージョンの数字は 2026-12 時点に uv が書き込んだ例で、実行した時点のものに変わる
[project]
name = "orders"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = [
    "requests>=2.34.2",      # uv add を実行した時点のバージョンが下限として入る
]

[project.scripts]
orders = "orders:main"       # uv run orders で src/orders/__init__.py の main() を呼ぶ

[build-system]
requires = ["uv_build>=0.13.13,<0.14.0"]
build-backend = "uv_build"

[dependency-groups]
dev = [
    "pytest>=9.2.0",
    "ruff>=0.17.7",
]
```

Lambda に載せるデプロイパッケージの作り方は、[AWS Lambda](06-lambda.md) で扱います。

## 仮想環境

Java では Maven が `~/.m2` に置いた jar をクラスパスに並べて実行しますが、Python ではプロジェクトごとの仮想環境 (`.venv` ディレクトリ) にライブラリをインストールして使います。
`uv run` は実行の前に `.venv` を作るか `uv.lock` に合わせて更新するので、仮想環境を有効にする手順 (`activate`) は要りません。

```bash
uv run python -V              # .venv の Python で実行する
uv run pytest -q
source .venv/bin/activate     # 有効にしてから python や pytest を直接実行することもできる
deactivate
```

`.venv` は `uv sync` でいつでも作り直すことができるので、リポジトリにはコミットしません。

## JUnit と pytest

pytest は `test_*.py` または `*_test.py` という名前のファイルから、`test_` で始まる関数を探してテストとして実行します。
テストクラスもアノテーションも要らず、比較は Python の `assert` 文で書きます。

| JUnit 5 | pytest |
|---|---|
| `FooTest.java` | `test_foo.py` |
| `@Test void addsTax()` | `def test_adds_tax():` |
| `assertEquals(expected, actual)` | `assert actual == expected` |
| `assertTrue(cond)` | `assert cond` |
| `assertThrows(X.class, () -> ...)` | `with pytest.raises(X):` |
| `@BeforeEach` / `@AfterEach` | フィクスチャ (`fixture`。`@pytest.fixture` を付けた関数) の `yield` の前と後 |
| `@ParameterizedTest` + `@CsvSource` | `@pytest.mark.parametrize` |
| `@TempDir` | `tmp_path` フィクスチャ |
| `@Disabled` | `@pytest.mark.skip` |
| Mockito、環境変数の差し替え | `monkeypatch` フィクスチャ、`unittest.mock` |

`assert` が失敗すると pytest は比較した両辺の値を表示するので、`assertEquals` のように期待値と実際の値を分けて渡す必要はありません。

```python
import pytest


def divide(a: int, b: int) -> float:
    return a / b


def test_divide():
    assert divide(6, 3) == 2.0


def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):   # assertThrows
        divide(1, 0)
```

フィクスチャ (fixture) は、テスト関数が引数名で受け取る準備の関数で、`yield` の前が準備、後が後始末になります。

```python
import pytest


@pytest.fixture
def cart():
    items = ["apple"]          # @BeforeEach に当たる準備
    yield items
    items.clear()              # @AfterEach に当たる後始末


def test_add(cart):
    cart.append("banana")
    assert cart == ["apple", "banana"]


def test_fresh(cart):
    assert cart == ["apple"]   # テストごとに新しく作られる
```

`@pytest.mark.parametrize` は、引数名と値の組の一覧を受け取り、同じテストを組ごとに実行します。

```python
import pytest


@pytest.mark.parametrize(
    ("price", "expected"),
    [(1000, 1100), (0, 0), (999, 1099)],
)
def test_with_tax(price, expected):
    assert round(price * 1.1) == expected
```

`monkeypatch` は、環境変数や関数をテストの間だけ差し替え、テストが終わると元に戻します。

```python
import os
import time


def table_name() -> str:
    return os.environ["TABLE_NAME"]


def elapsed(start: float) -> float:
    return time.time() - start


def test_table_name(monkeypatch):
    monkeypatch.setenv("TABLE_NAME", "orders-test")
    assert table_name() == "orders-test"


def test_elapsed(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: 100.0)
    assert elapsed(40.0) == 60.0


def test_write(tmp_path):      # @TempDir に当たる一時ディレクトリ
    path = tmp_path / "out.txt"
    path.write_text("ok", encoding="utf-8")
    assert path.read_text(encoding="utf-8") == "ok"
```

テストは `uv run pytest` で実行し、`mvn test -Dtest=...` のような絞り込みは次のように書きます。

```bash
uv run pytest                                          # test_*.py を探してすべて実行する
uv run pytest tests/test_pricing.py::test_with_tax     # 1 つのテストだけ実行する
uv run pytest -k tax -q                                # 名前に tax を含むテストだけを簡潔な表示で実行する
```

## ruff (lint と format)

ruff は Checkstyle や SpotBugs のような静的検査 (lint) と、google-java-format のような整形 (format) を 1 つのツールで行います。

```bash
uv add --dev ruff
uv run ruff check .            # lint。違反があれば終了コード 1
uv run ruff check --fix .      # 自動で直せる違反 (未使用の import など) を直す
uv run ruff format .           # 整形する
uv run ruff format --check .   # 整形が要るファイルがあれば終了コード 1 (CI 向け)
```

検査するルールと行の長さは、`checkstyle.xml` のような別のファイルではなく、`pyproject.toml` の `[tool.ruff]` に書きます。

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
# E と F: pycodestyle と Pyflakes、I: import の並び、UP: 新しい書き方への置き換え、B: バグになりやすい書き方
select = ["E", "F", "I", "UP", "B"]
```

型ヒントどおりに値が使われているかは ruff では検査しないので、mypy などの型検査器を使います ([例外と型ヒント](04-exceptions-and-types.md))。

## 標準ライブラリの対応表

Java では SLF4J や Jackson を依存関係に足しますが、Python ではログ・日時・ファイル・JSON の処理を、追加のインストールなしで標準ライブラリから使用できます。

| 用途 | Java | Python |
|---|---|---|
| ログ | SLF4J + Logback | `logging` |
| 日時 | `java.time` (`Instant`、`LocalDate`、`ZonedDateTime`、`Duration`) | `datetime` (`datetime`、`date`、`timedelta`)、`zoneinfo` |
| ファイルとパス | `java.nio.file` (`Path`、`Files`) | `pathlib` (`Path`) |
| JSON | Jackson (`ObjectMapper`) | `json` |
| 環境変数 | `System.getenv("X")` (無ければ `null`) | `os.environ.get("X")` (無ければ `None`)、`os.environ["X"]` (無ければ `KeyError`) |
| UUID | `UUID.randomUUID()` | `uuid.uuid4()` |
| 十進数の計算 | `BigDecimal` | `decimal.Decimal` |
| 正規表現 | `java.util.regex` | `re` |

### logging と SLF4J

ロガーはモジュールごとに `logging.getLogger(__name__)` で作り、SLF4J の `{}` の代わりに `%s` を書いて値を引数で渡します。

```java
private static final Logger log = LoggerFactory.getLogger(Pricing.class);

int parseAmount(String text) {
    log.debug("parseAmount text={}", text);
    try {
        return Integer.parseInt(text);
    } catch (NumberFormatException e) {
        log.error("invalid amount: {}", text, e);
        return 0;
    }
}
```

```python
import logging

logger = logging.getLogger(__name__)


def parse_amount(text: str) -> int:
    logger.debug("parse_amount text=%s", text)
    try:
        return int(text)
    except ValueError:
        logger.exception("invalid amount: %s", text)   # ERROR レベルでスタックトレースも出す
        return 0


def test_parse_amount_logs(caplog):   # caplog はログを捕まえるフィクスチャ
    caplog.set_level(logging.DEBUG)
    assert parse_amount("12x") == 0
    assert "invalid amount: 12x" in caplog.text
    assert caplog.records[-1].levelname == "ERROR"
```

値を f-string で埋め込まずに引数で渡すと、SLF4J と同じく、出力しないレベルのログでは文字列を組み立てずに済みます。
コマンドラインで動かすプログラムでは、出力の形式とレベルを `logback.xml` の代わりに、プログラムの開始時に `logging.basicConfig(level=logging.INFO)` のように設定します。
Lambda の関数で Powertools for AWS Lambda の Logger を使う方法は、[AWS Lambda](06-lambda.md) で扱います。

### datetime と java.time

`Instant` と `ZonedDateTime` はタイムゾーン付きの `datetime`、`LocalDate` は `date`、`Duration` は `timedelta`、`ZoneId` は `zoneinfo.ZoneInfo` に当てはめます。

```python
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

now = datetime.now(UTC)                                    # Instant.now()
assert now.tzinfo == UTC

tokyo = datetime(2026, 12, 12, 9, 0, tzinfo=ZoneInfo("Asia/Tokyo"))   # ZonedDateTime.of(...)
assert tokyo.astimezone(UTC).hour == 0                     # withZoneSameInstant(ZoneOffset.UTC)
assert tokyo.isoformat() == "2026-12-12T09:00:00+09:00"
assert tokyo.strftime("%Y/%m/%d %H:%M") == "2026/12/12 09:00"         # DateTimeFormatter

d = date.fromisoformat("2026-12-12")                      # LocalDate.parse(...)
assert d + timedelta(days=20) == date(2027, 1, 1)         # plusDays(20)

naive = datetime(2026, 12, 12, 9, 0)                       # LocalDateTime に当たる
assert naive.tzinfo is None
assert naive != tokyo                                      # == は例外を出さず常に False
try:
    naive < tokyo
except TypeError:
    pass                                                   # タイムゾーンの有無が違うと大小を比較できない
else:
    raise AssertionError
```

タイムゾーンを持たない `datetime` (`LocalDateTime` に当たる) と持つ `datetime` は、大小を比べると `TypeError` になり、`==` で比べると例外は出ずに常に `False` になります。
時刻は `datetime.now(UTC)` のようにタイムゾーン付きで作ってください。
古い記事に出てくる `datetime.utcnow()` は、Python 3.12 で非推奨になりました。

### pathlib と java.nio.file

Java の `Path` と `Files` に分かれている機能は、`pathlib.Path` のメソッドにまとまっていて、パスの連結には `/` 演算子を使います。

```python
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    out = base / "reports" / "2026" / "summary.txt"           # base.resolve("reports")...
    out.parent.mkdir(parents=True, exist_ok=True)            # Files.createDirectories
    out.write_text("total=3\n", encoding="utf-8")            # Files.writeString (Java 11 以降)
    assert out.exists()                                      # Files.exists
    assert out.read_text(encoding="utf-8") == "total=3\n"    # Files.readString (Java 11 以降)
    assert out.name == "summary.txt"                         # getFileName()
    assert out.suffix == ".txt"
    assert [p.name for p in base.rglob("*.txt")] == ["summary.txt"]   # Files.walk + フィルター
```

`read_text` と `write_text` は、`encoding` を省くと Python 3.14 までは実行環境のロケールの文字コード、3.15 からは UTF-8 を使うので、`encoding="utf-8"` を明示してください。

### json と Jackson

`json.dumps` は `dict` (辞書) や `list` (リスト) を JSON の文字列に、`json.loads` は JSON の文字列を `dict` や `list` に変換します。
Jackson のようにクラスへ直接変換する機能は無いので、`@dataclass` のクラス ([クラスとオブジェクト指向](03-classes.md)) は `dataclasses.asdict` で `dict` にしてから書き出します。
読み込んだ `dict` からはコンストラクターでクラスを組み立て直します。

```java
// record は Java 16 以降、var は Java 10 以降
record Order(String orderId, int amount) {}

var mapper = new ObjectMapper();
String text = mapper.writeValueAsString(new Order("A-1", 1100));
Order order = mapper.readValue(text, Order.class);   // クラスへ直接変換する
```

```python
import json
from dataclasses import asdict, dataclass
from datetime import date


@dataclass
class Order:
    order_id: str
    amount: int
    ordered_on: date


text = json.dumps({"id": "A-1", "items": [1, 2]})       # writeValueAsString
assert text == '{"id": "A-1", "items": [1, 2]}'
assert json.loads(text)["items"] == [1, 2]              # readValue(text, Map.class)

order = Order("A-1", 1100, date(2026, 12, 12))
try:
    json.dumps(asdict(order))
except TypeError:
    pass                                                # date はそのままでは変換できない
else:
    raise AssertionError
s = json.dumps(asdict(order), default=str)              # 変換できない値は str() で文字列にする
assert s == '{"order_id": "A-1", "amount": 1100, "ordered_on": "2026-12-12"}'

data = json.loads(s)
restored = Order(**{**data, "ordered_on": date.fromisoformat(data["ordered_on"])})
assert restored == order
```

`date` や `decimal.Decimal` はそのままでは書き出せず `TypeError` になるので、`default=str` のように変換の関数を渡します。

## 参考

- uv: [Structure and files](https://docs.astral.sh/uv/concepts/projects/layout/)
- [Ruff](https://docs.astral.sh/ruff/)
- pytest: [How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)、[How to parametrize fixtures and test functions](https://docs.pytest.org/en/stable/how-to/parametrize.html)、[How to monkeypatch/mock modules and environments](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)
- Python: [チュートリアル 6. モジュール](https://docs.python.org/ja/3/tutorial/modules.html)、[PEP 420 – Implicit Namespace Packages](https://peps.python.org/pep-0420/)
- Python Packaging User Guide: [src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)
- Python 標準ライブラリ: [logging](https://docs.python.org/ja/3/library/logging.html)、[datetime](https://docs.python.org/ja/3/library/datetime.html)、[zoneinfo](https://docs.python.org/ja/3/library/zoneinfo.html)、[pathlib](https://docs.python.org/ja/3/library/pathlib.html)、[json](https://docs.python.org/ja/3/library/json.html)

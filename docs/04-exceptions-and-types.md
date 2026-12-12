# 例外と型ヒント

この文書は Java の例外処理と型宣言を Python でどう書くかを、表とコードで対応させたものです。
Python のコードはどれもブロック単体で Python 3.12〜3.14 のどれでも動き、値は `assert` で示しています。

## 早見表

| やりたいこと | Java | Python | 節 |
| --- | --- | --- | --- |
| 例外を受ける | `try { ... } catch (IOException e) { ... }` | `try:` と `except OSError as e:` | [try と except](#try-と-except) |
| 例外が出なかったときだけ実行する | (無い) | `else:` | [try と except](#try-と-except) |
| 必ず実行する | `finally { ... }` | `finally:` | [try と except](#try-と-except) |
| 複数の例外をまとめて受ける | `catch (A \| B e)` | `except (A, B) as e:` | [例外クラスの対応](#例外クラスの対応) |
| 例外を投げる | `throw new IllegalArgumentException("...");` | `raise ValueError("...")` | [raise と例外の連鎖](#raise-と例外の連鎖) |
| 原因の例外をつなぐ | `new AppException("...", cause)` | `raise AppError("...") from cause` | [raise と例外の連鎖](#raise-と例外の連鎖) |
| 受けた例外を投げ直す | `throw e;` | `raise` | [raise と例外の連鎖](#raise-と例外の連鎖) |
| 出る例外を宣言する | `throws IOException` | (無い。docstring に書く) | [検査例外が無い](#検査例外が無い) |
| 独自例外を作る | `class AppException extends RuntimeException` | `class AppError(Exception):` | [独自例外](#独自例外) |
| リソースを確実に閉じる | `try (var r = ...) { ... }` (Java 10 以降) | `with open(...) as f:` | [with 文](#with-文) |
| 変数に型を書く | `int count = 0;` | `count: int = 0` | [基本の書き方](#基本の書き方) |
| null を取りうる型 | null を取りうる `String` | `str \| None` | [基本の書き方](#基本の書き方) |
| コレクションの型 | `List<Integer>`、`Map<String, Integer>` | `list[int]` (リスト)、`dict[str, int]` (辞書) | [基本の書き方](#基本の書き方) |
| 戻り値が無い | `void` | `-> None` | [基本の書き方](#基本の書き方) |
| ジェネリックなメソッド | `<T> T first(List<T> items)` | `def first[T](items: list[T]) -> T:` | [ジェネリクス](#ジェネリクス) |
| 関数を受け取る | `Function<Integer, Integer>` | `Callable[[int], int]` | [Callable と TypedDict](#callable-と-typeddict) |
| 型の誤りを見つける | javac がコンパイル時に検査する | mypy などの型検査器を別に実行する | [型検査器](#型検査器) |

## 例外

### try と except

Java の `catch (型 変数)` は、Python では `except 型 as 変数:` と書き、`finally` はそのまま使います。

```java
static Integer parse(String text) {
    try {
        Integer n = Integer.parseInt(text);
        log.add("ok");
        return n;
    } catch (NumberFormatException e) {
        log.add("catch: " + e.getMessage());
        return null;
    } finally {
        log.add("finally");
    }
}
```

```python
log = []


def parse(text: str) -> int | None:
    try:
        n = int(text)
    except ValueError as e:
        log.append(f"except: {e}")
        return None
    else:
        log.append("else")  # 例外が出なかったときだけ通る
        return n
    finally:
        log.append("finally")  # 必ず通る


assert parse("42") == 42
assert parse("abc") is None
assert log == [
    "else",
    "finally",
    "except: invalid literal for int() with base 10: 'abc'",
    "finally",
]
```

`try` の中には例外を出しうる行だけを置き、続きの処理を `else` に書くことができます。

### 例外クラスの対応

Java でよく見る例外は、Python では次の組み込み例外として出ます。

| Java | Python | 出る場面の例 |
| --- | --- | --- |
| `NumberFormatException` | `ValueError` | `int("abc")` |
| `IllegalArgumentException` | `ValueError` (値が不正) または `TypeError` (型が不正) | 引数の検査 |
| `NullPointerException` | `AttributeError` または `TypeError` | `None.upper()`、`None + 1` |
| コンパイルエラーになる型の不一致 | `TypeError` | `"a" + 1` |
| `IndexOutOfBoundsException` | `IndexError` | `[][0]` |
| `Map.get` が `null` を返す場面 | `KeyError` | `{}["key"]` (`dict.get("key")` なら `None` を返す) |
| `NoSuchElementException` | `StopIteration` | `next(iter([]))` |
| `ArithmeticException` (ゼロ除算) | `ZeroDivisionError` | `1 / 0` |
| `IOException` | `OSError` | ファイルやネットワークの操作 |
| `NoSuchFileException`、`FileNotFoundException` | `FileNotFoundError` (`OSError` のサブクラス) | `open("missing.txt")` |
| `UnsupportedOperationException` (未実装) | `NotImplementedError` | サブクラスで実装するメソッド |
| `Throwable` | `BaseException` | すべての例外の親クラス |

複数の例外を同じ処理で受けるときは、`except` の後ろに例外クラスを `tuple` (タプル) で並べます。

```python
def to_int(data: dict[str, str], key: str) -> int:
    try:
        return int(data[key])
    except (KeyError, ValueError):  # Java の catch (A | B e)
        return 0


assert to_int({"a": "1"}, "a") == 1
assert to_int({}, "a") == 0  # KeyError
assert to_int({"a": "x"}, "a") == 0  # ValueError
```

`except Exception` は、Ctrl+C で出る `KeyboardInterrupt` と、`sys.exit()` で出る `SystemExit` を受けません。
この 2 つは `Exception` ではなく `BaseException` を直接継承しており、Java の `Error` が `catch (Exception e)` に入らないのと同じ形です。
型を書かない `except:` はこれらまで受けてしまうので、すべての例外を受けたいときも `except Exception:` と書きます。

```python
try:
    raise KeyboardInterrupt  # Ctrl+C で出る例外
except Exception:
    caught = "Exception"
except BaseException:
    caught = "BaseException"
assert caught == "BaseException"
```

### raise と例外の連鎖

Java の `throw new 例外(...)` は、Python では `new` を付けずに `raise 例外(...)` と書きます。
原因の例外はコンストラクターに渡す代わりに `raise ... from 原因` でつなぎ、受けた例外をそのまま投げ直すときは `raise` だけを書きます。

```python
class ConfigError(Exception):
    """設定の誤りを表す独自例外です。"""


def load_port(env: dict[str, str]) -> int:
    try:
        return int(env["PORT"])
    except (KeyError, ValueError) as e:
        raise ConfigError("PORT が正しく設定されていません") from e


try:
    load_port({"PORT": "abc"})
except ConfigError as e:
    assert str(e) == "PORT が正しく設定されていません"
    assert isinstance(e.__cause__, ValueError)  # Java の getCause()


def divide(a: int, b: int) -> float:
    try:
        return a / b
    except ZeroDivisionError:
        # ここでログを書き、同じ例外をそのまま投げ直す (Java の throw e;)
        raise


try:
    divide(1, 0)
except ZeroDivisionError as e:
    assert str(e) == "division by zero"
```

### 検査例外が無い

Python には検査例外が無く、関数に `throws` を書く構文も、例外を受けずに呼ぶとコンパイルエラーになる仕組みもありません。

```java
static String readConfig(Path path) throws IOException {
    return Files.readString(path); // Files.readString は Java 11 以降
}
```

出る例外は docstring (関数の先頭に書く説明の文字列) の `Raises:` の欄に書いて呼び出し側に伝えます。

```python
from pathlib import Path


def read_config(path: str) -> str:
    """設定ファイルを読みます。

    Raises:
        FileNotFoundError: ファイルが無いとき
    """
    with open(path, encoding="utf-8") as f:
        return f.read()


Path("app.toml").write_text("port = 8080\n", encoding="utf-8")
assert read_config("app.toml") == "port = 8080\n"  # try で囲まなくても呼べる

try:
    read_config("missing.toml")
except FileNotFoundError:
    caught = True
assert caught
```

受け忘れを検査する仕組みが無いので、呼び出す側は docstring を読み、受ける例外を自分で選んで `except` に書きます。

### 独自例外

独自例外は `Exception` を継承したクラスで作り、検査例外が無いので `RuntimeException` に当たる親クラスを選ぶ必要はありません。
機能ごとに親の例外を 1 つ作って継承させると、呼び出す側は親クラスでまとめて受けられます (クラスの書き方は [クラスとオブジェクト指向](03-classes.md) を参照してください)。

```python
class OrderError(Exception):
    """注文まわりの例外の親クラスです。"""


class OrderNotFoundError(OrderError):
    def __init__(self, order_id: str) -> None:
        super().__init__(f"注文が見つかりません: {order_id}")
        self.order_id = order_id


try:
    raise OrderNotFoundError("A-1")
except OrderError as e:  # 親クラスで受けられる
    assert e.order_id == "A-1"
    assert str(e) == "注文が見つかりません: A-1"
```

### with 文

try-with-resources に当たるのは `with` 文で、ブロックを出るときに、例外が出たときも含めてリソースが閉じられます。

```java
// var は Java 10 以降、Path.of は Java 11 以降 (Java 8 では BufferedReader と Paths.get で書く)
try (var reader = Files.newBufferedReader(Path.of("a.txt"))) {
    String first = reader.readLine();
}
```

```python
from pathlib import Path

Path("a.txt").write_text("hello\n", encoding="utf-8")

with open("a.txt", encoding="utf-8") as f:  # ブロックを出ると閉じる
    first = f.readline()
assert first == "hello\n"
assert f.closed

# 複数のリソースはカンマで並べる
with open("a.txt", encoding="utf-8") as src, open("b.txt", "w", encoding="utf-8") as dst:
    dst.write(src.read())
assert Path("b.txt").read_text(encoding="utf-8") == "hello\n"
```

`AutoCloseable` を実装する代わりに、`__enter__` と `__exit__` の 2 つのメソッドを持つクラスを書けば、そのクラスも `with` 文で使うことができます。

```python
class Connection:
    def __init__(self) -> None:
        self.closed = False

    def __enter__(self) -> "Connection":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.closed = True  # Java の close()
        return False  # False を返すと、ブロック内の例外はそのまま伝わる


with Connection() as conn:
    assert not conn.closed
assert conn.closed
```

### contextlib.contextmanager

`contextlib.contextmanager` を関数に付けると、クラスを書かずに `with` 文の対象を作ることができます。
`yield` の前に書いた処理は `with` ブロックに入るときに、`finally` の中に書いた処理はブロックを出るときに実行されます。

```python
import time
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def timer(results: list[float]) -> Iterator[None]:
    start = time.perf_counter()
    try:
        yield  # ここで with ブロックの中身が実行される
    finally:
        results.append(time.perf_counter() - start)


results: list[float] = []
with timer(results):
    sum(range(1000))
assert len(results) == 1
assert results[0] >= 0
```

## 型ヒント

### 基本の書き方

型ヒントは Java とは逆に名前の後ろへ `名前: 型` の形で書き、戻り値の型は `->` の後ろに書きます。

| Java | Python |
| --- | --- |
| `int`、`long`、`Integer` | `int` |
| `double`、`Double` | `float` |
| `boolean` | `bool` |
| `String` | `str` |
| `Object` | `object` (何でも受ける) または `Any` (型検査をしない) |
| null を取りうる `String` | `str \| None` |
| `List<Integer>` | `list[int]` |
| `Map<String, Integer>` | `dict[str, int]` |
| `Set<String>` | `set[str]` (集合) |
| 要素の数と型が決まった組 | `tuple[int, str]` |
| `void` | `None` |
| `var` (型推論) | 型ヒントを省く (型検査器が代入から推論する) |

```python
from typing import Any

count: int = 0
name: str | None = None  # null を取りうる String
ids: list[int] = [1, 2, 3]
prices: dict[str, int] = {"apple": 100}
tags: set[str] = set()
point: tuple[int, int] = (1, 2)
rows: list[dict[str, Any]] = []


def find_user(user_id: int) -> str | None:
    return None if user_id < 0 else f"user{user_id}"


def notify(message: str) -> None:  # 戻り値が無い (void)
    pass


assert find_user(1) == "user1"
assert find_user(-1) is None
```

既存のコードに出てくる `List[int]`、`Dict[str, Any]`、`Optional[str]` は、`typing` モジュールを使う古い書き方です。
それぞれ `list[int]`、`dict[str, Any]`、`str | None` と同じ意味です。
`str | None` の値は使う前に `if name is None:` で確かめます (`if not name:` との違いは [偽として扱われる値](07-pitfalls.md#偽として扱われる値) を参照してください)。

### ジェネリクス

Python 3.12 以降は、型引数を関数名やクラス名の直後に `[T]` と書き、上限 (Java の `extends`) は `[T: 型]` と書きます。

```python
from collections.abc import Sized


def first[T](items: list[T]) -> T:  # Java の <T> T first(List<T> items)
    return items[0]


def longest[S: Sized](items: list[S]) -> S:  # Java の <S extends Sized>
    return max(items, key=len)


class Box[T]:  # Java の class Box<T>
    def __init__(self, value: T) -> None:
        self.value = value

    def get(self) -> T:
        return self.value


type UserId = int  # 型エイリアス

assert first([1, 2]) == 1
assert longest(["a", "abc", "ab"]) == "abc"
assert Box("a").get() == "a"
```

この構文は Python 3.11 では構文エラーになるので、Lambda の `python3.11` ランタイムで動かすコードでは、`TypeVar` で型引数を定義します。

```python
from typing import TypeVar

T = TypeVar("T")


def first(items: list[T]) -> T:
    return items[0]


assert first(["a", "b"]) == "a"
```

### Callable と TypedDict

Java の関数型インターフェースは `collections.abc` モジュールの `Callable[[引数の型, ...], 戻り値の型]` で表します。

| Java | Python |
| --- | --- |
| `Function<A, R>` | `Callable[[A], R]` |
| `BiFunction<A, B, R>` | `Callable[[A, B], R]` |
| `Supplier<R>` | `Callable[[], R]` |
| `Consumer<A>` | `Callable[[A], None]` |
| `Predicate<A>` | `Callable[[A], bool]` |

```python
from collections.abc import Callable


def apply(f: Callable[[int], int], x: int) -> int:  # Java の Function<Integer, Integer>
    return f(x)


assert apply(lambda n: n * 2, 3) == 6
```

Lambda のハンドラーが受け取る `event` のように、キーと値の型が決まった `dict` には、`TypedDict` で型を付けられます。

```python
from typing import NotRequired, TypedDict


class OrderEvent(TypedDict):
    order_id: str
    quantity: int
    note: NotRequired[str]  # 無くてもよいキー


event: OrderEvent = {"order_id": "A-1", "quantity": 2}
assert event["quantity"] == 2
assert type(event) is dict  # 実行時はただの dict
```

`context` の型 (`LambdaContext`) や、API Gateway などのイベントの型は [AWS Lambda](06-lambda.md) で扱います。

### 型ヒントは実行時に検査されない

型ヒントは注釈として残るだけで、型ヒントに反する値を渡しても、Python は例外を出さずにそのまま実行します。
実行時に型を確かめたいときは、`isinstance` で自分で検査します。

```python
def add(a: int, b: int) -> int:
    return a + b


assert add(1, 2) == 3
assert add("a", "b") == "ab"  # 型ヒントに反しても、実行時の誤りにはならない


def set_quantity(q: int) -> int:
    if not isinstance(q, int):  # 実行時に確かめたいときは自分で書く
        raise TypeError(f"int が必要です: {type(q).__name__}")
    return q


try:
    set_quantity("3")
except TypeError as e:
    assert str(e) == "int が必要です: str"
```

### 型検査器

javac が行っていた型の検査は、mypy や pyright などの型検査器を別に実行して行います。

```bash
uv add --dev mypy
uv run mypy app.py
```

次の `app.py` は実行すると動きますが、mypy で検査すると、実行する前に引数の型の誤りが報告されます。

```python
def add(a: int, b: int) -> int:
    return a + b


add("a", "b")
```

```text
app.py:5: error: Argument 1 to "add" has incompatible type "str"; expected "int"  [arg-type]
app.py:5: error: Argument 2 to "add" has incompatible type "str"; expected "int"  [arg-type]
Found 2 errors in 1 file (checked 1 source file)
```

mypy は型の誤りを見つけると終了コード 1 で終わるので、CI で実行すれば、型の誤りのあるコードをデプロイの前に止めることができます。

## 参考

- [8. エラーと例外 (Python チュートリアル)](https://docs.python.org/ja/3/tutorial/errors.html)
- [組み込み例外](https://docs.python.org/ja/3/library/exceptions.html)
- [8. 複合文 (with 文)](https://docs.python.org/ja/3/reference/compound_stmts.html)、[contextlib](https://docs.python.org/ja/3/library/contextlib.html)
- [typing (型ヒントのサポート)](https://docs.python.org/ja/3/library/typing.html)、[PEP 695 – Type Parameter Syntax](https://peps.python.org/pep-0695/)
- [mypy documentation](https://mypy.readthedocs.io/en/stable/)
- [Google Python Style Guide (docstring の Raises)](https://google.github.io/styleguide/pyguide.html)
- [Lambda runtimes (AWS Lambda Developer Guide)](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html)

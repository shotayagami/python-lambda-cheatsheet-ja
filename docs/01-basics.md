# 基本文法

この文書は Java で書いていた基本の構文を Python ではどう書くかを、見出しごとに対応表とコードで示します。
Python のコードはブロックごとに単体で実行でき、式の値は `assert 7 // 2 == 3` のように `assert` 文で示します。
`assert` は条件が偽のときに `AssertionError` を送出するので、コードが最後まで動けば、値は示したとおりです。

## 実行の仕方とインデント

Python はブロックを波括弧 `{}` ではなく、行末の `:` と字下げ (インデント) で表します。
字下げの幅はスタイルガイドの [PEP 8](https://peps.python.org/pep-0008/) が勧めるスペース 4 つにそろえます。

| Java | Python |
|---|---|
| `if (x > 5) { ... }` | `if x > 5:` と次の行からの字下げ |
| 文末の `;` | 不要 |
| `// コメント` | `# コメント` |
| `/** Javadoc */` | `"""docstring"""` (関数やクラスの先頭に書く文字列) |
| 空のブロック `{}` | `pass` |
| `javac Main.java` → `java Main` | `python main.py` (コンパイルの手順は無い) |
| `jshell` (Java 9 以降) | `python` (対話モード) |

```java
int x = 10;
String message = "";
if (x > 5) {
    message = "big";
}
```

```python
x = 10
message = ""
if x > 5:
    message = "big"
assert message == "big"
```

```bash
python hello.py   # ファイルを実行する
python            # 対話モード (REPL) を起動する。終えるときは exit()
```

字下げにタブとスペースを混ぜると、混ぜ方によっては `TabError` になります (詳しくは落とし穴の[インデントとタブ](07-pitfalls.md#インデントとタブ))。

## `main` メソッドと `if __name__ == "__main__":`

Python はファイルを先頭の行から順に実行するので、`public static void main` に当たるエントリーポイントのメソッドもクラスも要りません。
ただし、ほかのファイルから `import` したときには動かしたくない処理は、次のように `if __name__ == "__main__":` の下に書きます。

```python
def main() -> None:
    print("start")


if __name__ == "__main__":
    main()
```

`__name__` は、`python ファイル名` で直接実行したときは `"__main__"` に、`import` されたときはモジュール名になります。
Lambda では、ランタイムが[ハンドラー設定](https://docs.aws.amazon.com/lambda/latest/dg/python-handler.html) (`ファイル名.関数名`) で指定した関数を呼び出すので、`if __name__ == "__main__":` の下に書いた処理はエントリーポイントになりません (詳しくは [AWS Lambda](06-lambda.md))。

## 変数と動的型付け

変数は代入した時点で作られ、型の宣言は要りません。
Java の `var` (Java 10 以降) はコンパイル時に型が決まりますが、Python では型を持つのは値のほうで、同じ変数に別の型の値を入れ直すこともできます。
ただし、型の違う値どうしは暗黙に変換されないので、Java なら `"11"` になる `"1" + 1` は `TypeError` になります。

```python
count = 10        # var count = 10; に当たる
count = "ten"     # 別の型の値を入れ直せる
assert isinstance(count, str)   # instanceof に当たる

try:
    "1" + 1
    raised = False
except TypeError:
    raised = True
assert raised
```

型を明示したいときは `count: int = 10` のように型ヒントを書くことができますが、実行時には検査されません (詳しくは[例外と型ヒント](04-exceptions-and-types.md))。

## 数値・bool・None

Java の基本型と `null` は Python では次の型と値に当たります。

| Java | Python | 補足 |
|---|---|---|
| `int` / `long` / `BigInteger` | `int` (整数) | メモリの許す限り桁あふれしない |
| `double` | `float` (浮動小数点数) | 通常は `double` と同じ倍精度 |
| `BigDecimal` | `decimal.Decimal` | 金額の計算に使う |
| `boolean` (`true` / `false`) | `bool` (真偽値、`True` / `False`) | 先頭は大文字 |
| `null` | `None` | 比較は `is None` |
| `char` | なし | 長さ 1 の `str` (文字列) で表す |
| `Integer.parseInt("42")` | `int("42")` | |
| `String.valueOf(42)` | `str(42)` | |

```python
from decimal import Decimal

assert 2**64 == 18446744073709551616   # long なら桁あふれする値
assert 0.1 + 0.2 != 0.3                 # double と同じ誤差がある
assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
assert int("42") == 42
assert str(42) == "42"
assert isinstance(True, int)            # bool は int の一種

result = None
assert result is None
```

## 演算子

`+` `-` `*` `<` などは Java と同じなので、次の表には書き方の異なる演算子だけを並べます。

| Java | Python | 補足 |
|---|---|---|
| `7 / 2` (int どうしで結果は `3`) | `7 // 2` | `7 / 2` は `3.5` になる |
| `Math.pow(2, 10)` | `2 ** 10` | |
| `&&` / `\|\|` / `!` | `and` / `or` / `not` | |
| `c ? a : b` | `a if c else b` | 条件が真ん中に来る |
| `i++` / `i--` | `i += 1` / `i -= 1` | `++` と `--` は無い |
| `a.equals(b)` | `a == b` | 値の比較 |
| `a == b` (参照の比較) | `a is b` | 同じオブジェクトかの比較。`None` などのシングルトンに使う |
| `0 <= x && x < 10` | `0 <= x < 10` | 比較を連ねられる |
| `x instanceof String` | `isinstance(x, str)` | |

```python
assert 7 / 2 == 3.5
assert 7 // 2 == 3
assert 7 % 2 == 1
assert 2**10 == 1024

x = 5
assert 0 <= x < 10
assert (x > 0 and not x == 3) is True
label = "odd" if x % 2 == 1 else "even"
assert label == "odd"

assert (None or "default") == "default"   # or は左が偽なら右の値を返す
assert (0 and 1) == 0                     # and は左が偽なら左の値を返す
```

`/` と `//` の使い分け、負数の `//` と `%`、`==` と `is` の違いは、Java の癖で誤りやすい点です (詳しくは落とし穴の[整数どうしの割り算](07-pitfalls.md#整数どうしの割り算)、[負の数の割り算と剰余](07-pitfalls.md#負の数の割り算と剰余)、[等価と同一の比較](07-pitfalls.md#等価と同一の比較))。

## 文字列

文字列は `str` 型で、`"abc"` と `'abc'` のどちらの引用符で書いても同じ値になります。

| Java | Python |
|---|---|
| `"Hi " + name` / `String.format("%s", name)` | `f"Hi {name}"` (f-string) |
| `s.length()` | `len(s)` |
| `s.charAt(0)` | `s[0]` |
| `s.charAt(s.length() - 1)` | `s[-1]` |
| `s.substring(1, 4)` | `s[1:4]` (スライス) |
| `String.join(",", list)` | `",".join(list)` |
| `s.split(",")` | `s.split(",")` |
| `s.strip()` (Java 11 以降。Java 8 は `s.trim()`) | `s.strip()` |
| `s.contains("x")` | `"x" in s` |
| `s.startsWith("x")` | `s.startswith("x")` |
| `s.toUpperCase()` | `s.upper()` |
| テキストブロック `"""` (Java 15 以降) | `"""` で囲んだ複数行の文字列 |
| `StringBuilder` | 部分を `list` (リスト) に集めて `"".join()` |

```python
name = "Duke"
age = 30
assert f"{name} is {age}" == "Duke is 30"
assert f"{3.14159:.2f}" == "3.14"      # String.format("%.2f", ...) に当たる
assert f"{age=}" == "age=30"           # 式と値を一緒に出す (デバッグ用)

s = "Python"
assert s[0] == "P"
assert s[-1] == "n"        # 負の添字は末尾から数える
assert s[1:4] == "yth"     # 終わりの位置は含まない
assert s[:2] == "Py"       # 省略すると先頭から
assert s[::-1] == "nohtyP" # 3 つ目は増分。-1 で逆順
assert len(s) == 6

try:
    s[0] = "J"             # str は不変なので書き換えられない
    raised = False
except TypeError:
    raised = True
assert raised

assert ",".join(["a", "b", "c"]) == "a,b,c"
assert "a,b,c".split(",") == ["a", "b", "c"]
assert "  hi  ".strip() == "hi"
assert "th" in s
assert s.upper() == "PYTHON"
```

ループの中で `+=` を重ねて長い文字列を作るときの注意は、落とし穴の[文字列の連結](07-pitfalls.md#文字列の連結)にまとめています。

## 制御構文

Python の `for` は拡張 for 文 (`for (String s : list)`) と同じく要素を順に取り出します。
添字で回す `for (int i = 0; ...)` の形はありません。
数を数えるときは `range`、添字と要素を同時に取るときは `enumerate`、複数の並びを同時に回すときは `zip` を使います。

```python
score = 75
if score >= 80:
    grade = "A"
elif score >= 60:          # else if ではなく elif
    grade = "B"
else:
    grade = "C"
assert grade == "B"

total = 0
for i in range(5):         # for (int i = 0; i < 5; i++)
    total += i
assert total == 10
assert list(range(1, 10, 3)) == [1, 4, 7]   # range(開始, 終了 (含まない), 増分)

names = ["a", "b", "c"]
scores = [90, 80, 70]
pairs = []
for i, name in enumerate(names):            # 添字と要素を同時に取る
    pairs.append(f"{i}:{name}")
assert pairs == ["0:a", "1:b", "2:c"]

joined = []
for name, value in zip(names, scores):      # 2 つの並びを同時に回す
    joined.append(f"{name}={value}")
assert joined == ["a=90", "b=80", "c=70"]

n = 10
steps = 0
while n != 1:              # do-while は無い
    n = n // 2 if n % 2 == 0 else 3 * n + 1
    steps += 1
assert steps == 6
```

`for` と `while` には `else` を付けられ、その中身は `break` で抜けずにループを終えたときだけ実行されます。

```python
def find_negative(nums: list[int]) -> int | None:
    for n in nums:
        if n < 0:
            found = n
            break
    else:                  # break しなかったときだけ実行される
        found = None
    return found


assert find_negative([3, -1, 2]) == -1
assert find_negative([3, 1]) is None
```

`switch` に当たるのは Python 3.10 で入った `match` 文で、値のほかに `dict` (辞書) の形でも分岐できます。
`match` は値を返す式ではないので、Java の `switch` 式 (Java 14 以降) のように結果を変数に代入するときは、各 `case` の中で `return` か代入をします。

```java
static String describe(int status) {
    return switch (status) {
        case 200 -> "OK";
        case 404 -> "Not Found";
        case 500, 502, 503 -> "Server Error";
        default -> "Other";
    };
}
```

```python
def describe(status: int) -> str:
    match status:
        case 200:
            return "OK"
        case 404:
            return "Not Found"
        case 500 | 502 | 503:      # 複数の値は | でつなぐ
            return "Server Error"
        case _:                    # default に当たる
            return "Other"


assert describe(404) == "Not Found"
assert describe(503) == "Server Error"
assert describe(418) == "Other"


def route(event: dict) -> str:
    match event:
        case {"httpMethod": "GET", "path": path}:   # キーの値を変数 path に取り出す
            return f"get {path}"
        case {"httpMethod": "POST"}:
            return "post"
        case _:
            return "unknown"


assert route({"httpMethod": "GET", "path": "/items"}) == "get /items"
assert route({"httpMethod": "DELETE"}) == "unknown"
```

## 関数

関数は `def` で定義し、クラスに属さない関数をファイルに直接書くことができるので、`static` メソッドを集めたユーティリティクラスは要りません。
Python にはオーバーロードが無く、引数の数や渡し方の違いは、デフォルト引数とキーワード引数で扱います (型で処理を分ける書き方は[クラスとオブジェクト指向「オーバーロードの代わり」](03-classes.md#オーバーロードの代わり)、同じ名前の関数を並べたときの動きは落とし穴の[同じ名前の関数の再定義](07-pitfalls.md#同じ名前の関数の再定義))。

```python
def greet(name: str, greeting: str = "Hello") -> str:   # greeting は省略できる
    return f"{greeting}, {name}"


assert greet("Duke") == "Hello, Duke"
assert greet("Duke", "Hi") == "Hi, Duke"
assert greet(greeting="Hey", name="Duke") == "Hey, Duke"   # キーワード引数は順不同


def connect(host: str, *, timeout: int = 10) -> str:   # * より後ろはキーワードでしか渡せない
    return f"{host}:{timeout}"


assert connect("db", timeout=5) == "db:5"
try:
    connect("db", 5)
    raised = False
except TypeError:
    raised = True
assert raised


def min_max(nums: list[int]) -> tuple[int, int]:
    return min(nums), max(nums)    # 複数の値を tuple (タプル) で返す


low, high = min_max([3, 1, 2])     # 受け取る側で分解する
assert (low, high) == (1, 3)
```

デフォルト引数に `[]` や `{}` のような変更できる値を書くと、その値が呼び出しの間で共有されます (詳しくは落とし穴の[可変のデフォルト引数](07-pitfalls.md#可変のデフォルト引数))。
可変長引数は、Java の `int... args` に当たる `*args` が位置引数を `tuple` (タプル) で、`**kwargs` がキーワード引数を `dict` で受け取ります。

```python
def total(*args: int) -> int:                 # args は tuple
    return sum(args)


def collect(**kwargs: str) -> dict[str, str]:  # kwargs は dict
    return kwargs


assert total(1, 2, 3) == 6
assert collect(a="1", b="2") == {"a": "1", "b": "2"}

nums = [1, 2, 3]
assert total(*nums) == 6                  # * で list を展開して渡す
options = {"a": "x"}
assert collect(**options) == {"a": "x"}   # ** で dict を展開して渡す
```

ラムダ式は Java の `x -> x * 2` を `lambda x: x * 2` と書き、本体は式 1 つに限られるので、複数の文が要る処理は `def` で関数にします。
メソッド参照 (`String::length`) のような専用の記法は無く、`len` や `str.lower` のような関数やメソッドを名前のまま引数に渡します。

```python
words = ["banana", "kiwi", "apple"]
assert sorted(words, key=lambda w: len(w)) == ["kiwi", "apple", "banana"]
assert sorted(words, key=len) == ["kiwi", "apple", "banana"]       # 関数をそのまま渡す
assert sorted(["b", "A", "c"], key=str.lower) == ["A", "b", "c"]   # メソッドも渡せる
```

## 次に読む

`ArrayList` や `HashMap`、Stream API に当たる書き方は、[コレクションと内包表記](02-collections.md)で扱います。

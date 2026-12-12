# Java の癖で踏む落とし穴

このページは Java の感覚のまま Python を書いたときに、結果が Java と違ったり、Java では起きない例外になったりする箇所を 12 個集めたものです。
まず早見表で心当たりのある行を探し、リンク先の節で誤りのコードと直したコードを見比べてください。
各節のコードはそのまま実行でき、値は `assert` で示しています。
文法の全体は [基本文法](01-basics.md) などの各文書に、Lambda 固有の注意は [AWS Lambda](06-lambda.md) に譲ります。

## 早見表

| 落とし穴 | Java の感覚 | Python の実際 | 直し方 |
|---|---|---|---|
| [可変のデフォルト引数](#可変のデフォルト引数) | 呼び出しごとに新しいリスト | 定義時に作った 1 個を共有 | デフォルト引数を `None` にして中で作る |
| [等価と同一の比較](#等価と同一の比較) | `==` は参照、`equals` は値 | `==` は値、`is` は参照 | 値は `==`、`None` などのシングルトンは `is` |
| [整数どうしの割り算](#整数どうしの割り算) | `7 / 2` は `3` | `7 / 2` は `3.5` | 整数の商は `//` |
| [負の数の割り算と剰余](#負の数の割り算と剰余) | `-7 / 2` は `-3`、`-7 % 2` は `-1` | `-7 // 2` は `-4`、`-7 % 2` は `1` | `Math.floorDiv`・`Math.floorMod` と同じ結果と考える |
| [偽として扱われる値](#偽として扱われる値) | `if` には `boolean` だけ | `0`・`""`・`[]`・`None` も偽 | `None` の判定は `is None` |
| [引数の渡し方](#引数の渡し方) | 引数への代入は呼び出し元に影響しない | リストの `+=` は呼び出し元も変える | `xs + [...]` で新しいリストを作る |
| [ループの中で作るクロージャ](#ループの中で作るクロージャ) | ラムダ式は値を捕捉 | 呼び出した時点の変数の値を読む | デフォルト引数で値を固定 |
| [ブロックスコープが無いこと](#ブロックスコープが無いこと) | 変数はブロックの中だけ | 関数の中ならブロックの外でも参照できる | すべての分岐で代入してから使う |
| [入れ子のリストの初期化](#入れ子のリストの初期化) | `new int[3][3]` は行ごとに別 | `[[0] * 3] * 3` は同じ行を共有 | `[[0] * 3 for _ in range(3)]` |
| [同じ名前の関数の再定義](#同じ名前の関数の再定義) | 引数の違いでオーバーロード | 後の定義が上書き | デフォルト引数か `singledispatch` |
| [文字列の連結](#文字列の連結) | ループでは `StringBuilder` | `+=` の速さは保証されない | リストに集めて `str.join()` |
| [インデントとタブ](#インデントとタブ) | インデントは見た目だけ | インデントが文法、混ぜ方によっては `TabError` | 空白 4 つにそろえる |

## 可変のデフォルト引数

デフォルト引数の値は関数を定義したときに 1 回だけ作られ、呼び出しのたびには作り直されません。
そのため、`[]` や `{}` をデフォルト引数にすると、前の呼び出しで追加した要素が次の呼び出しに残ります。

```python
def add_item(item, items=[]):
    items.append(item)
    return items

assert add_item("a") == ["a"]
assert add_item("b") == ["a", "b"]  # 前の呼び出しの "a" が残っている
```

デフォルト引数を `None` にして、関数の中で新しいリストを作ります。

```python
def add_item(item, items=None):
    if items is None:
        items = []
    items.append(item)
    return items

assert add_item("a") == ["a"]
assert add_item("b") == ["b"]
```

Lambda では実行環境が再利用されるため、デフォルト引数のリストに残った要素も、ハンドラー (Lambda が呼び出す関数) の外で定義した変数と同様に、同じ実行環境での次の呼び出しに持ち越されます ([AWS Lambda](06-lambda.md))。

## 等価と同一の比較

Python の `==` は Java の `equals` に、`is` は Java の `==` に当たります。
`int` (整数) や `str` (文字列) は同じ値でも同じオブジェクトになるとは限らないため、値の比較に `is` を使ってはいけません。
`None` などのシングルトン (Enum のメンバーを含む) との比較には、PEP 8 に従って `is` を使います。

```python
a = [1, 2, 3]
b = [1, 2, 3]
assert a == b        # 中身が等しい (Java の equals)
assert a is not b    # 別のオブジェクト (Java の !=)

x = None
assert x is None     # None との比較は is
```

## 整数どうしの割り算

Python の `/` は整数どうしでも `float` (浮動小数点数) を返し、Java の整数の割り算に当たるのは `//` です。
割り切れる場合も `float` になるので、リストの添字に使うと `TypeError` になります。

```python
assert 7 / 2 == 3.5
assert 7 // 2 == 3
assert isinstance(6 / 3, float)   # 割り切れても float

items = ["a", "b", "c"]
try:
    items[6 / 3]
except TypeError:
    pass
else:
    raise AssertionError("TypeError になるはず")
assert items[6 // 3] == "c"
```

## 負の数の割り算と剰余

`//` は小さいほうへ丸める (床関数) ため、負の数では Java の `/` と結果が違い、`%` の符号もそれに合わせて変わります。

```python
assert -7 // 2 == -4    # Java の -7 / 2 は -3
assert -7 % 2 == 1      # Java の -7 % 2 は -1
assert (-7 // 2) * 2 + (-7 % 2) == -7   # a == (a // b) * b + a % b は常に成り立つ
```

Python の `//` と `%` は Java の `Math.floorDiv` と `Math.floorMod` と同じ結果になります。

```java
int q = -7 / 2;                 // -3 (0 の方向へ切り捨て)
int r = -7 % 2;                 // -1
int fq = Math.floorDiv(-7, 2);  // -4 (Python の -7 // 2)
int fr = Math.floorMod(-7, 2);  // 1  (Python の -7 % 2)
```

Java の `/` と `%` のように 0 の方向へ切り捨てる商と剰余が必要なときは、符号を外して商を求めてから付け直します。

```python
def java_div(a: int, b: int) -> int:
    # int(a / b) は float を経由するので、大きな整数では誤差が出る
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q

def java_rem(a: int, b: int) -> int:
    return a - b * java_div(a, b)

assert java_div(-7, 2) == -3 and java_rem(-7, 2) == -1
assert java_div(7, -2) == -3 and java_rem(7, -2) == 1
assert java_div(-(10**17 + 1), 1) == -(10**17 + 1)
```

## 偽として扱われる値

Python の `if` は `bool` (真偽値) 以外の値も受け取り、`0`、空文字列、空の `list` (リスト) や `dict` (辞書)、`None` をすべて偽として扱います。
空かどうかは `if not items:` で調べることができますが、`None` かどうかを同じ書き方で調べると、`0` や空文字列も `None` と同じ扱いになります。

```python
assert not 0 and not 0.0 and not "" and not [] and not {} and not set() and not None
assert [0] and " "    # 要素や文字が 1 つでもあれば真

def retry_count(max_retries=None):
    if not max_retries:          # 0 も None と同じ扱いになる
        return 3
    return max_retries

assert retry_count(0) == 3       # 0 回を指定したのに既定値の 3 になる

def retry_count_fixed(max_retries=None):
    if max_retries is None:
        return 3
    return max_retries

assert retry_count_fixed(0) == 0
```

## 引数の渡し方

Python の引数は Java と同じく参照の値渡しで、関数の中で引数に別のオブジェクトを代入しても、呼び出し元の変数は変わりません。
ただし、`list` の `+=` は新しいリストを作らずに元のリストへ要素を追加するので、引数に使うと呼び出し元のリストも変わります。

```python
def add_rebind(xs):
    xs = xs + [4]    # 新しいリストを作って xs に代入する

def add_inplace(xs):
    xs += [4]        # 渡されたリストそのものに追加する

a = [1, 2, 3]
add_rebind(a)
assert a == [1, 2, 3]
add_inplace(a)
assert a == [1, 2, 3, 4]   # 呼び出し元のリストが変わった
```

呼び出し元を変えたくないときは、`xs + [4]` で新しいリストを作って `return` で返します。

## ループの中で作るクロージャ

ループの中で作ったラムダ式や関数は、作った時点のループ変数の値ではなく、呼び出した時点の変数の値を読みます。
Java のラムダ式が捕捉するのは実質的に final な変数の値ですが、Python のラムダ式は変数そのものを参照します。

```python
funcs = [lambda: i for i in range(3)]
assert [f() for f in funcs] == [2, 2, 2]   # すべて最後の値になる
```

作った時点の値を使うには、デフォルト引数に値を渡して固定します。

```python
funcs = [lambda i=i: i for i in range(3)]  # 作った時点の i をデフォルト引数に固定する
assert [f() for f in funcs] == [0, 1, 2]
```

## ブロックスコープが無いこと

Python でスコープを作るのは関数・クラス・モジュールと内包表記で、`if` や `for` などのブロックはスコープを作りません。
そのため、ループ変数はループの後も残り、関数の中で片方の分岐だけで代入した変数は、もう片方を通ると `UnboundLocalError` になります。

```python
for i in range(3):
    last = i
assert i == 2 and last == 2    # ループの外でも使える

def label(flag):
    if flag:
        message = "on"
    return message             # flag が偽だと message は代入されていない

assert label(True) == "on"
try:
    label(False)
except UnboundLocalError:
    pass
else:
    raise AssertionError("UnboundLocalError になるはず")
```

分岐の片方だけで代入する書き方は Java ではコンパイルエラーになりますが、Python は実行するまで報告しないので、すべての分岐で代入してから使います。
また、関数の中で代入した名前はその関数のローカル変数になるため、モジュールの変数を関数の中で書き換えるには `global` 宣言が要ります。

```python
count = 0

def increment_wrong():
    count += 1          # 代入があるので count はローカル変数になる

def increment():
    global count
    count += 1

try:
    increment_wrong()
except UnboundLocalError:
    pass
else:
    raise AssertionError("UnboundLocalError になるはず")
increment()
assert count == 1
```

## 入れ子のリストの初期化

`[[0] * 3] * 3` は 1 つの行のリストを 3 回参照するだけなので、1 か所を書き換えると全部の行が変わります。
Java の `new int[3][3]` のように行ごとに別のリストを作るには、内包表記を使います。

```python
grid = [[0] * 3] * 3
grid[0][0] = 1
assert grid == [[1, 0, 0], [1, 0, 0], [1, 0, 0]]   # 3 行とも変わる

grid = [[0] * 3 for _ in range(3)]
grid[0][0] = 1
assert grid == [[1, 0, 0], [0, 0, 0], [0, 0, 0]]
```

## 同じ名前の関数の再定義

Python にはメソッドや関数のオーバーロードが無く、同じ名前で 2 回定義すると、後の定義が前の定義を黙って上書きします。

```python
def area(r):
    return 3 * r * r

def area(w, h):          # 前の area を上書きする
    return w * h

assert area(2, 3) == 6
try:
    area(2)
except TypeError:
    pass
else:
    raise AssertionError("TypeError になるはず")
```

引数の数の違いはデフォルト引数で、型の違いは `functools.singledispatch` で、1 つの名前にまとめます ([クラスとオブジェクト指向](03-classes.md))。

```python
from functools import singledispatch

def area(w, h=None):     # 引数の数の違いはデフォルト引数で受ける
    return w * w if h is None else w * h

assert area(2) == 4 and area(2, 3) == 6

@singledispatch
def describe(value):
    return "その他"

@describe.register
def _(value: int):
    return "整数"

@describe.register
def _(value: str):
    return "文字列"

assert describe(1) == "整数"
assert describe("a") == "文字列"
assert describe(1.5) == "その他"
```

## 文字列の連結

Java でループの中の連結に `StringBuilder` を使うのと同じく、Python でも多くの文字列はリストに集めて、最後に `str.join()` でつなぎます。
`s += t` の連結を速くしているのは CPython の実装の最適化で、PEP 8 はこの最適化に頼らないよう勧めています。

```python
parts = []
for n in range(3):
    parts.append(f"item{n}")
assert ",".join(parts) == "item0,item1,item2"

# ジェネレーター式を渡せば 1 行で書ける
assert ",".join(f"item{n}" for n in range(3)) == "item0,item1,item2"
```

## インデントとタブ

Python ではインデントがブロックの範囲を決めるため、深さがずれると `IndentationError` に、タブと空白の混ぜ方によっては `TabError` になります。
PEP 8 に従ってインデントは空白 4 つにそろえ、エディターはタブを空白に置き換える設定にしておきます。

```python
mixed = "if True:\n\tx = 1\n        y = 2\n"   # x の行はタブ、y の行は空白 8 つ
try:
    compile(mixed, "<example>", "exec")
except TabError:
    pass
else:
    raise AssertionError("TabError になるはず")

shifted = "if True:\n    x = 1\n  y = 2\n"     # 字下げの深さが合わない
try:
    compile(shifted, "<example>", "exec")
except IndentationError:
    pass
else:
    raise AssertionError("IndentationError になるはず")
```

## 参考

- 可変のデフォルト引数: [Programming FAQ「Why are default values shared between objects?」](https://docs.python.org/3/faq/programming.html#why-are-default-values-shared-between-objects)
- 等価と同一の比較: [Programming FAQ「When can I rely on identity tests with the is operator?」](https://docs.python.org/3/faq/programming.html#when-can-i-rely-on-identity-tests-with-the-is-operator)
- 負の数の割り算と剰余: [Programming FAQ「Why does -22 // 10 return -3?」](https://docs.python.org/3/faq/programming.html#why-does-22-10-return-3)
- 偽として扱われる値: [組み込み型「Truth Value Testing」](https://docs.python.org/3/library/stdtypes.html#truth-value-testing)
- 引数の渡し方: [Programming FAQ「How do I write a function with output parameters (call by reference)?」](https://docs.python.org/3/faq/programming.html#how-do-i-write-a-function-with-output-parameters-call-by-reference)
- ループの中で作るクロージャ: [Programming FAQ「Why do lambdas defined in a loop with different values all return the same result?」](https://docs.python.org/3/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result)
- ブロックスコープが無いこと: [Programming FAQ「Why am I getting an UnboundLocalError when the variable has a value?」](https://docs.python.org/3/faq/programming.html#why-am-i-getting-an-unboundlocalerror-when-the-variable-has-a-value)
- 入れ子のリストの初期化: [Programming FAQ「How do I create a multidimensional list?」](https://docs.python.org/3/faq/programming.html#how-do-i-create-a-multidimensional-list)
- 同じ名前の関数の再定義: [functools.singledispatch](https://docs.python.org/3/library/functools.html#functools.singledispatch)
- 文字列の連結: [Programming FAQ「What is the most efficient way to concatenate many strings together?」](https://docs.python.org/3/faq/programming.html#what-is-the-most-efficient-way-to-concatenate-many-strings-together)
- `None` などのシングルトンとの比較と文字列の連結: [PEP 8「Programming Recommendations」](https://peps.python.org/pep-0008/#programming-recommendations)
- インデントとタブ: [PEP 8「Tabs or Spaces?」](https://peps.python.org/pep-0008/#tabs-or-spaces)

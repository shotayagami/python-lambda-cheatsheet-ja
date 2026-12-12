# コレクションと内包表記

この文書では、Java のコレクション API と Stream API で書いていた処理を Python でどう書くかを、Java のメソッド名や型から引ける対応表とコード例で示します。

## 4 つの組み込みコレクション

Python には Java の `List`・`Map`・`Set` に当たる型が組み込みで用意されていて、import せずに使用できます。

| Python | 和名 | Java で近いもの | 変更 | 順序 | 書き方 |
|---|---|---|---|---|---|
| `list` | リスト | `ArrayList<E>` | 可 | 挿入順 | `[1, 2, 3]` |
| `tuple` | タプル | `List.of(...)` (Java 9 以降)、record (Java 16 以降) | 不可 | 位置で決まる | `(1, "a")` |
| `dict` | 辞書 | `LinkedHashMap<K, V>` | 可 | 挿入順 | `{"a": 1}` |
| `set` | 集合 | `HashSet<E>` | 可 | なし | `{1, 2, 3}` |

```java
// var は Java 10 以降、List.of・Map.of・Set.of は Java 9 以降
var xs = new ArrayList<>(List.of(1, 2, 3));
var pair = List.of(1, "a");
var d = new LinkedHashMap<String, Integer>(Map.of("a", 1));
var s = new HashSet<>(Set.of(1, 2, 3));
```

```python
xs = [1, 2, 3]
pair = (1, "a")
d = {"a": 1}
s = {1, 2, 3}

assert type(xs) is list and type(pair) is tuple
assert type(d) is dict and type(s) is set
assert type({}) is dict  # 空の {} は dict。空の set は set() と書く
assert set() == set()
```

1 つの `list` に型の違う要素を入れてもエラーにはならず、要素の型は `list[int]` のような型ヒントで示します (詳しくは [例外と型ヒント](04-exceptions-and-types.md))。

## `list`

| Java (`List<E> xs`) | Python (`list`) |
|---|---|
| `xs.add(x)` | `xs.append(x)` |
| `xs.add(i, x)` | `xs.insert(i, x)` |
| `xs.addAll(ys)` | `xs.extend(ys)` |
| `xs.get(i)` | `xs[i]` |
| `xs.get(xs.size() - 1)` | `xs[-1]` |
| `xs.set(i, x)` | `xs[i] = x` |
| `xs.remove(i)` (位置) | `xs.pop(i)` または `del xs[i]` |
| `xs.remove(x)` (値) | `xs.remove(x)` |
| `xs.size()` | `len(xs)` |
| `xs.isEmpty()` | `not xs` |
| `xs.contains(x)` | `x in xs` |
| `xs.indexOf(x)` | `xs.index(x)` (無いと `ValueError`) |
| `xs.subList(a, b)` | `xs[a:b]` (コピーを返す) |
| `new ArrayList<>(xs)` | `xs.copy()` または `list(xs)` |
| `Collections.reverse(xs)` | `xs.reverse()` |
| `xs.clear()` | `xs.clear()` |

```python
xs = [10, 20, 30]
xs.append(40)
xs.insert(0, 5)
assert xs == [5, 10, 20, 30, 40]

assert xs[-1] == 40      # 負の添字は末尾から数える
assert xs[1:3] == [10, 20]
assert xs[3:100] == [30, 40]  # スライスは範囲外でも例外にならない

assert xs.pop() == 40    # 引数なしの pop は末尾を取り出す
xs.remove(5)             # 値で消す
assert xs == [10, 20, 30]
assert len(xs) == 3 and 20 in xs

try:
    xs[10]
except IndexError:
    pass  # Java の IndexOutOfBoundsException に当たる
else:
    raise AssertionError("IndexError が出るはずです")
```

`xs.isEmpty()` の代わりに `not xs` と書くことができるのは、空のコレクションが偽として扱われるためです (詳しくは [偽として扱われる値](07-pitfalls.md#偽として扱われる値))。

## `tuple`

`tuple` は変更できない並びで、複数の値をまとめて返すときや、`dict` のキーにするときに使います。

```python
def min_max(values):
    return min(values), max(values)  # 括弧を省いても tuple になる

lo, hi = min_max([3, 1, 4])  # 分割代入で受け取る
assert (lo, hi) == (1, 4)

a, b = 1, 2
a, b = b, a  # 一時変数なしの入れ替え
assert (a, b) == (2, 1)

single = (1,)  # 要素が 1 つのときは末尾のカンマが要る
assert type(single) is tuple and type((1)) is int

point = (3, 4)
try:
    point[0] = 0
except TypeError:
    pass
else:
    raise AssertionError("tuple は変更できないはずです")
```

名前の付いた項目を持つ不変の型が必要なときは、Java の record に当たる `@dataclass(frozen=True)` を使います (詳しくは [クラスとオブジェクト指向](03-classes.md))。

## `dict`

| Java (`Map<K, V> m`) | Python (`dict`) |
|---|---|
| `m.put(k, v)` | `m[k] = v` |
| `m.get(k)` | `m[k]` (無いと `KeyError`) または `m.get(k)` (無いと `None`) |
| `m.getOrDefault(k, x)` | `m.get(k, x)` |
| `m.containsKey(k)` | `k in m` |
| `m.containsValue(v)` | `v in m.values()` |
| `m.remove(k)` | `m.pop(k)` または `del m[k]` (無いと `KeyError`)、`m.pop(k, None)` (無いと `None`) |
| `m.putIfAbsent(k, v)` | `m.setdefault(k, v)` |
| `m.putAll(other)` | `m.update(other)` |
| `m.keySet()` | `m.keys()` |
| `m.values()` | `m.values()` |
| `m.entrySet()` | `m.items()` |
| `m.size()` | `len(m)` |

```python
stock = {"apple": 3, "banana": 0}
stock["cherry"] = 7

assert stock["apple"] == 3
assert stock.get("durian") is None
assert stock.get("durian", 0) == 0
assert "banana" in stock          # in はキーを調べる

try:
    stock["durian"]
except KeyError:
    pass
else:
    raise AssertionError("KeyError が出るはずです")

pairs = []
for name, count in stock.items():  # entrySet() の拡張 for に当たる
    pairs.append(f"{name}={count}")
assert pairs == ["apple=3", "banana=0", "cherry=7"]

merged = stock | {"apple": 10}  # 新しい dict を作り、右側の値で上書きする
assert merged["apple"] == 10 and stock["apple"] == 3
```

キーにできるのは `str`・`int`・`tuple` のようなハッシュ可能な値だけで、`list` をキーにすると `TypeError` になります。
繰り返しの途中で `dict` に要素を足したり消したりすると、Java の `ConcurrentModificationException` と同じように `RuntimeError` になります。

```python
d = {"a": 1, "b": 2}
try:
    for key in d:
        d["c"] = 3
except RuntimeError:
    pass
else:
    raise AssertionError("RuntimeError が出るはずです")

for key in list(d):  # キーの一覧を先にコピーすれば変更できる
    if d[key] == 1:
        del d[key]
assert d == {"b": 2, "c": 3}
```

## `set`

Java の `addAll` や `retainAll` で書いていた集合演算は、`|`・`&`・`-` の演算子で書くことができます。

| Java (`Set<E> s`) | Python (`set`) |
|---|---|
| `s.add(x)` | `s.add(x)` |
| `s.remove(x)` | `s.discard(x)` (無くても例外なし) または `s.remove(x)` (無いと `KeyError`) |
| `s.contains(x)` | `x in s` |
| `s.addAll(t)` | `s \|= t` |
| `s.retainAll(t)` | `s &= t` |
| `s.removeAll(t)` | `s -= t` |
| `s.containsAll(t)` | `t <= s` |

```python
a = {1, 2, 3}
b = {2, 3, 4}

assert a | b == {1, 2, 3, 4}  # 和集合
assert a & b == {2, 3}        # 積集合
assert a - b == {1}           # 差集合
assert a ^ b == {1, 4}        # どちらか一方だけにある要素
assert {2, 3} <= a            # 部分集合

a.discard(99)  # 無い要素を discard しても例外にならない
```

## 内包表記と Stream API

Stream API の `map` と `filter` を連ねる処理は、Python では内包表記 (comprehension) で書きます。

| Java (Stream API) | Python |
|---|---|
| `xs.stream().map(f).toList()` (Java 16 以降。Java 15 以前は `.collect(Collectors.toList())`) | `[f(x) for x in xs]` |
| `xs.stream().filter(p).toList()` | `[x for x in xs if p(x)]` |
| `.filter(p).map(f).toList()` | `[f(x) for x in xs if p(x)]` |
| `.collect(Collectors.toSet())` | `{f(x) for x in xs}` |
| `.collect(Collectors.toMap(k, v))` | `{k(x): v(x) for x in xs}` |
| `.flatMap(x -> x.stream())` | `[y for x in xs for y in x]` |
| `IntStream.range(0, n).map(f)` | `[f(i) for i in range(n)]` |
| `.distinct().toList()` | `list(dict.fromkeys(xs))` (順序を保つ) |
| `.limit(n).toList()` | `xs[:n]` |
| `.findFirst().orElse(null)` | `next((x for x in xs if p(x)), None)` |
| `.anyMatch(p)` / `.allMatch(p)` / `.noneMatch(p)` | `any(...)` / `all(...)` / `not any(...)` |
| `.count()` | `len(xs)` または `sum(1 for x in xs if p(x))` |
| `.collect(Collectors.joining(","))` | `",".join(strs)` |
| `.reduce(0, Integer::sum)` | `sum(xs)` (一般には `functools.reduce`) |

```java
var words = List.of("apple", "banana", "cherry", "kiwi");
var lengths = words.stream()
        .filter(w -> w.length() > 4)
        .collect(Collectors.toMap(w -> w, String::length));
```

```python
words = ["apple", "banana", "cherry", "kiwi"]

lengths = {w: len(w) for w in words if len(w) > 4}
assert lengths == {"apple": 5, "banana": 6, "cherry": 6}

upper = [w.upper() for w in words]
assert upper[0] == "APPLE"

initials = {w[0] for w in words}
assert initials == {"a", "b", "c", "k"}

matrix = [[1, 2], [3, 4]]
flat = [n for row in matrix for n in row]  # for は左から外側の順に読む
assert flat == [1, 2, 3, 4]

first_long = next((w for w in words if len(w) > 5), None)
assert first_long == "banana"
assert next((w for w in words if len(w) > 10), None) is None

assert ",".join(words) == "apple,banana,cherry,kiwi"
```

内包表記の角括弧を丸括弧に変えると、ジェネレーター式になります。
ジェネレーター式は Stream と同じく要素を必要になったときに 1 つずつ計算しますが、Stream と違い、2 回目に走査しても例外にならず、空として扱われます。

```python
nums = [1, 2, 3, 4]
squares = (n * n for n in nums)  # まだ計算していない
assert sum(squares) == 30
assert sum(squares) == 0         # 使い終わったジェネレーターは空になる

assert sum(n * n for n in nums) == 30  # 関数の唯一の引数なら括弧を省ける
```

組み込み関数の `map` と `filter` もありますが、どちらもイテレーターを返すので、リストが必要なときは `list(map(f, xs))` のように `list` で包みます。

## `sorted` と `key`

Python の並べ替えでは `Comparator` を渡す代わりに、要素から比べる値を取り出す関数を `key` に渡します。

| Java | Python |
|---|---|
| `xs.sort(null)` | `xs.sort()` (その場で並べ替える) |
| `xs.stream().sorted().toList()` | `sorted(xs)` (新しいリストを返す) |
| `Comparator.comparing(Person::name)` | `key=lambda p: p.name` |
| `.thenComparing(Person::age)` | `key=lambda p: (p.name, p.age)` |
| `.reversed()` | `reverse=True` |
| 自作の `Comparator` (2 つを比べる関数) | `key=functools.cmp_to_key(cmp)` |

```python
from operator import itemgetter

people = [
    {"name": "Sato", "age": 30},
    {"name": "Ito", "age": 25},
    {"name": "Kato", "age": 30},
]

by_age = sorted(people, key=lambda p: p["age"])
assert [p["name"] for p in by_age] == ["Ito", "Sato", "Kato"]  # 同じ値は元の順を保つ

by_age_desc_name = sorted(people, key=lambda p: (-p["age"], p["name"]))
assert [p["name"] for p in by_age_desc_name] == ["Kato", "Sato", "Ito"]

assert sorted(people, key=itemgetter("name"))[0]["name"] == "Ito"

nums = [3, 1, 2]
assert sorted(nums, reverse=True) == [3, 2, 1]
assert nums == [3, 1, 2]  # sorted は元のリストを変えない
nums.sort()
assert nums == [1, 2, 3]
```

数値のキーは符号を反転すると、そのキーだけを降順にできます。
Python の並べ替えは Java の `List.sort` と同じく安定で、キーが等しい要素は元の順に並びます。

## `min`・`max`・`sum`・`any`・`all`

Stream の終端操作で書いていた最大・最小・合計・条件の判定は、組み込み関数で書くことができます。

| Java | Python |
|---|---|
| `Collections.max(xs)` | `max(xs)` |
| `Collections.max(xs, Comparator.comparing(f))` | `max(xs, key=f)` |
| `xs.stream().max(...)` が空なら `Optional.empty()` | `max(xs, default=None)` |
| `xs.stream().mapToInt(i -> i).sum()` | `sum(xs)` |
| `.anyMatch(p)` | `any(p(x) for x in xs)` |
| `.allMatch(p)` | `all(p(x) for x in xs)` |

```python
words = ["pear", "fig", "banana"]

assert max(words, key=len) == "banana"
assert min(words, key=len) == "fig"
assert sum(len(w) for w in words) == 13
assert any(w.startswith("f") for w in words)
assert all(len(w) >= 3 for w in words)

assert max([], default=None) is None
assert sum([]) == 0
try:
    max([])
except ValueError:
    pass  # 空のときに default を渡さないと ValueError になる
else:
    raise AssertionError("ValueError が出るはずです")
```

`max` と `min` は空のコレクションを渡すと `ValueError` になるので、空になりうるときは `default=` で代わりの値を渡します。

## `collections` モジュール

標準ライブラリの `collections` モジュールにはキーごとの集計やキューを短く書くための型があります。

| Python | Java で近い書き方 | 用途 |
|---|---|---|
| `defaultdict(list)` | `m.computeIfAbsent(k, x -> new ArrayList<>()).add(v)` | キーごとにまとめる |
| `Counter` | `Collectors.groupingBy(f, Collectors.counting())` | 数える |
| `deque` | `ArrayDeque<E>` | 両端からの出し入れ |

```python
from collections import Counter, defaultdict, deque

orders = [("tokyo", "A1"), ("osaka", "B2"), ("tokyo", "C3")]

by_city = defaultdict(list)
for city, order_id in orders:
    by_city[city].append(order_id)  # 無いキーには list() の結果が入る
assert by_city == {"tokyo": ["A1", "C3"], "osaka": ["B2"]}

counts = Counter(city for city, _ in orders)
assert counts["tokyo"] == 2
assert counts["nagoya"] == 0  # 無いキーは 0
assert counts.most_common(1) == [("tokyo", 2)]

q = deque([1, 2, 3])
q.append(4)       # offerLast
q.appendleft(0)   # offerFirst
assert q.popleft() == 0  # pollFirst
assert q.pop() == 4      # pollLast

recent = deque(maxlen=2)  # 上限を超えると反対側から捨てる
for n in [1, 2, 3]:
    recent.append(n)
assert list(recent) == [2, 3]
```

`list` の先頭への挿入と削除は、要素の数に比例して時間がかかるので、キューには `deque` を使います。

## `itertools` の代表

`itertools` モジュールは Stream の中間操作に当たる部品をイテレーターとして提供します。

| Python | 動き | Java で近い書き方 |
|---|---|---|
| `chain(a, b)` | つなげる | `Stream.concat(a, b)` |
| `islice(it, n)` | 先頭から n 個 | `.limit(n)` |
| `groupby(xs, key)` | 隣り合う同じキーをまとめる | なし (`groupingBy` と違い、先に並べ替えが要る) |
| `product(a, b)` | 直積 | 二重の for |
| `combinations(xs, r)` | r 個の組み合わせ | なし |
| `permutations(xs, r)` | r 個の順列 | なし |
| `accumulate(xs)` | 累積和 | なし |
| `pairwise(xs)` | 隣り合う 2 つの組 | なし |
| `batched(xs, n)` | n 個ずつに区切る (3.12 以降) | なし |

```python
from itertools import (
    accumulate, batched, chain, combinations, groupby, islice, pairwise, permutations, product,
)

assert list(chain([1, 2], [3])) == [1, 2, 3]
assert list(islice(range(100), 3)) == [0, 1, 2]
assert list(product("ab", [1, 2])) == [("a", 1), ("a", 2), ("b", 1), ("b", 2)]
assert list(combinations("abc", 2)) == [("a", "b"), ("a", "c"), ("b", "c")]
assert len(list(permutations("abc", 2))) == 6
assert list(accumulate([1, 2, 3])) == [1, 3, 6]
assert list(pairwise([1, 2, 3])) == [(1, 2), (2, 3)]
assert list(batched(range(5), 2)) == [(0, 1), (2, 3), (4,)]

words = ["apple", "avocado", "banana", "apricot"]
grouped = {k: list(g) for k, g in groupby(sorted(words), key=lambda w: w[0])}
assert grouped == {"a": ["apple", "apricot", "avocado"], "b": ["banana"]}
```

`groupby` は隣り合う要素だけをまとめるので、並べ替えずに渡すと、同じキーの要素が別のグループに分かれます。

## 不変コレクション

Java の `List.of` や `Collections.unmodifiableMap` に当たる不変のコレクションは、Python では専用の型で表します。

| Java | Python |
|---|---|
| `List.of(...)` | `tuple` |
| `Set.of(...)` | `frozenset` (変更できない集合) |
| `Collections.unmodifiableMap(m)` | `types.MappingProxyType(m)` (読み取り専用のビュー) |

```python
from types import MappingProxyType

codes = frozenset({"JP", "US"})
assert "JP" in codes
assert {codes: "ok"}[codes] == "ok"  # frozenset はハッシュ可能なので dict のキーにできる

settings = {"region": "ap-northeast-1"}
view = MappingProxyType(settings)
try:
    view["region"] = "us-east-1"
except TypeError:
    pass
else:
    raise AssertionError("書き込めないはずです")

settings["region"] = "us-east-1"
assert view["region"] == "us-east-1"  # 元の dict の変更はビューに映る

nested = ([1], [2])
nested[0].append(9)  # tuple の中の list は変更できる
assert nested == ([1, 9], [2])
```

Java の `List.of` と同じく、不変になるのはコレクションそのものだけで、中に入れた可変の要素は変更できます。
`[[0] * 3] * 3` のように内側のリストを共有してしまう書き方は、[入れ子のリストの初期化](07-pitfalls.md#入れ子のリストの初期化) で扱います。

## 参考

- [データ構造 (Python チュートリアル)](https://docs.python.org/ja/3/tutorial/datastructures.html)
- [組み込み型](https://docs.python.org/ja/3/library/stdtypes.html)
- [ソート HOW TO](https://docs.python.org/ja/3/howto/sorting.html)
- [collections](https://docs.python.org/ja/3/library/collections.html)
- [itertools](https://docs.python.org/ja/3/library/itertools.html)

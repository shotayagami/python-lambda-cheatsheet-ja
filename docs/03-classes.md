# クラスとオブジェクト指向

この文書では、Java のクラスまわりの機能を Python でどう書くかを、表とコードで対応させて示します。
Python のクラスにはアクセス修飾子もオーバーロードも無く、命名規約・`@property`・`@dataclass`・デフォルト引数で同じことを書きます。
型ヒントの詳しい書き方は [例外と型ヒント](04-exceptions-and-types.md) に、Java の癖で踏みやすい誤りは [Java の癖で踏む落とし穴](07-pitfalls.md) にまとめています。
次の早見表で対応を確かめ、詳しい書き方は同じ順に並ぶ各節のコードで確認してください。

## 早見表

| Java | Python |
|---|---|
| コンストラクター | `def __init__(self, ...)` |
| `this` | `self` (メソッドの第 1 引数に明示する) |
| `static` フィールド | クラス変数 (クラスの本体に書いた変数) |
| `public` / `protected` / `private` | 命名規約 (`name` / `_name` / `__name`) |
| getter / setter | 属性をそのまま公開し、必要になったら `@property` |
| `static` メソッド | `@staticmethod`、`@classmethod`、モジュールの関数 |
| `extends`、`super(...)` | `class Dog(Animal):`、`super().__init__(...)` |
| `interface`、抽象クラス | `abc.ABC`、`typing.Protocol` |
| `record` (Java 16 以降) | `@dataclass(frozen=True)` |
| `enum` | `enum.Enum`、`enum.StrEnum` |
| `equals` / `hashCode` / `toString` | `__eq__` / `__hash__` / `__str__`、`__repr__` |
| オーバーロード | 無い (デフォルト引数、キーワード引数) |

## クラスの定義とコンストラクター

コンストラクターは `__init__` という名前のメソッドで書き、`this` に当たる `self` をすべてのメソッドの第 1 引数に明示します。

```java
public class Account {
    private final String owner;
    private int balance;

    public Account(String owner, int balance) {
        this.owner = owner;
        this.balance = balance;
    }

    public void deposit(int amount) {
        this.balance += amount;
    }

    public int getBalance() {
        return balance;
    }
}

// var a = new Account("alice", 100);  // var は Java 10 以降
```

```python
class Account:
    def __init__(self, owner: str, balance: int = 0) -> None:
        self.owner = owner
        self.balance = balance

    def deposit(self, amount: int) -> None:
        self.balance += amount


a = Account("alice", 100)  # new は書かない
a.deposit(50)
assert a.balance == 150  # getter を通さず属性を読む
```

Java のようなフィールドの宣言は無く、`__init__` の中で `self.owner = owner` と代入した時点でインスタンス変数ができます。

## インスタンス変数とクラス変数

クラスの本体に直接書いた変数はクラス変数になり、Java の `static` フィールドに当たります。

```python
class Counter:
    count = 0  # クラス変数

    def __init__(self, name: str) -> None:
        self.name = name  # インスタンス変数
        Counter.count += 1


x = Counter("x")
y = Counter("y")
assert Counter.count == 2
assert x.count == 2  # インスタンスからも読める

x.count = 100  # x に同名のインスタンス変数ができるだけで、クラス変数は変わらない
assert Counter.count == 2
assert y.count == 2
```

クラス変数を書き換えるときは、インスタンスからではなく `Counter.count` のようにクラスから代入してください。

## アクセス修飾子の代わりの命名規約

Python には `public`・`protected`・`private` が無く、名前の先頭に付ける下線で公開の範囲を示します。

| Java | Python | 意味 |
|---|---|---|
| `public` | `name` | 公開 |
| `protected`、パッケージプライベート | `_name` | 内部用という印 (外からもアクセスできる) |
| `private` | `__name` | 名前が `_クラス名__name` に変わる (変わった名前でアクセスできる) |

```python
class User:
    def __init__(self) -> None:
        self.name = "alice"
        self._cache: dict[str, str] = {}
        self.__password = "secret"


u = User()
assert u._cache == {}  # 慣例では外から触らないが、アクセスはできる
assert not hasattr(u, "__password")  # この名前では見えない
assert u._User__password == "secret"  # 名前が変わっているだけで、隠されてはいない
```

PEP 8 は公開しない属性には `_` を 1 つ付け、`__` はサブクラスとの名前の衝突を避けたいときだけ使うとしています。

## getter と setter の代わりの `@property`

Python では getter と setter を最初から用意せず、属性をそのまま公開しておきます。
後から値の検査や計算が必要になったら `@property` に置き換えることができ、呼び出し側の `t.celsius` という書き方は変わりません。

```python
class Temperature:
    def __init__(self, celsius: float) -> None:
        self.celsius = celsius  # 下の setter を通る

    @property
    def celsius(self) -> float:
        return self._celsius

    @celsius.setter
    def celsius(self, value: float) -> None:
        if value < -273.15:
            raise ValueError("below absolute zero")
        self._celsius = value

    @property
    def fahrenheit(self) -> float:  # setter が無いので読み取り専用
        return self._celsius * 9 / 5 + 32


t = Temperature(25)
t.celsius = 30  # setCelsius(30) ではなく代入で書く
assert t.fahrenheit == 86

try:
    t.celsius = -300
except ValueError:
    pass
else:
    raise AssertionError("ValueError が出るはず")

try:
    t.fahrenheit = 0
except AttributeError:
    pass
else:
    raise AssertionError("AttributeError が出るはず")
```

## `@staticmethod` と `@classmethod`

`@staticmethod` は `self` を受け取らないメソッドで、`@classmethod` はクラス自身を `cls` として受け取るメソッドです。

```python
class Person:
    def __init__(self, name: str, age: int) -> None:
        self.name = name
        self.age = age

    @staticmethod
    def is_adult(age: int) -> bool:  # self も cls も受け取らない
        return age >= 18

    @classmethod
    def parse(cls, text: str) -> "Person":  # cls は呼び出したクラス自身
        name, age = text.split(",")
        return cls(name, int(age))


class Employee(Person):
    pass


assert Person.is_adult(20)
assert type(Person.parse("alice,30")) is Person
assert type(Employee.parse("bob,40")) is Employee  # サブクラスから呼ぶと cls はサブクラスになる
```

`@classmethod` はサブクラスから呼ぶとそのサブクラスのインスタンスを作ることができるため、ファクトリーメソッドに向いています。
インスタンスに関係しない処理はユーティリティクラスの static メソッドにせず、モジュールの関数として書くことができます。

## 継承と `super()`

親クラスは `extends` の代わりにクラス名の後の括弧に書き、親のコンストラクターは `super().__init__(...)` で呼びます。

```java
class Animal {
    protected final String name;

    Animal(String name) {
        this.name = name;
    }

    String speak() {
        return "...";
    }
}

class Dog extends Animal {
    private final String breed;

    Dog(String name, String breed) {
        super(name);
        this.breed = breed;
    }

    @Override
    String speak() {
        return name + ": Woof";
    }
}
```

```python
from typing import override  # Python 3.12 以降


class Animal:
    def __init__(self, name: str) -> None:
        self.name = name

    def speak(self) -> str:
        return "..."


class Dog(Animal):  # extends Animal の代わりに括弧で親クラスを書く
    def __init__(self, name: str, breed: str) -> None:
        super().__init__(name)
        self.breed = breed

    @override  # @Override に当たる印
    def speak(self) -> str:
        return f"{self.name}: Woof"


d = Dog("pochi", "shiba")
assert d.speak() == "pochi: Woof"
assert isinstance(d, Animal)  # instanceof に当たる
assert issubclass(Dog, Animal)
```

子で `__init__` を定義すると親の `__init__` は自動では呼ばれないため、`super().__init__(...)` を書き忘れないでください。
Python のメソッドはすべて上書きできます。
`typing.override` (Python 3.12 以降) と `typing.final` は型検査器が検査に使うデコレーターで、実行時に上書きや継承を止めることはありません。

## interface の代わりの ABC と Protocol

Java の `interface` と抽象クラスの代わりには、目的に応じて `abc.ABC` か `typing.Protocol` を使います。

| 目的 | Python | 実装漏れや型の不一致が分かる時点 |
|---|---|---|
| 実装クラスに継承させ、メソッドの実装を強制する | `abc.ABC` と `@abstractmethod` | インスタンスを作るとき (`TypeError`) |
| 継承させずに、必要なメソッドを持つ型として受け取る | `typing.Protocol` | mypy などの型検査器で検査するとき |

```python
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self) -> float: ...

    def describe(self) -> str:  # 実装を持つメソッドも置ける
        return f"area={self.area()}"


class Square(Shape):
    def __init__(self, side: float) -> None:
        self.side = side

    def area(self) -> float:
        return self.side**2


assert Square(3).describe() == "area=9"

try:
    Shape()  # 抽象メソッドが残るクラスはインスタンスにできない
except TypeError:
    pass
else:
    raise AssertionError("TypeError が出るはず")
```

```python
from typing import Protocol


class Greeter(Protocol):
    def greet(self, name: str) -> str: ...


class English:  # Greeter を継承していない
    def greet(self, name: str) -> str:
        return f"Hello, {name}"


def welcome(g: Greeter) -> str:
    return g.greet("alice")


assert welcome(English()) == "Hello, alice"  # greet を持っていれば Greeter として渡せる
```

Protocol は継承関係ではなく、必要なメソッドを持つかどうかで型が合うかを決めます。

## record の代わりの `@dataclass`

`@dataclass` を付けたクラスでは、型ヒント付きで並べたフィールドから `__init__`・`__eq__`・`__repr__` が作られます。
`frozen=True` を付けると、record と同じく不変になります。
Java 15 以前のコードで record に当たるのは、`final` フィールドと `equals`・`hashCode`・`toString` を手で書いたクラスです。

```java
record Point(int x, int y) {
    Point {
        if (x < 0) throw new IllegalArgumentException("x must be >= 0");
    }
}

// var p = new Point(1, 2);
// p.x();                     // 1
// p.equals(new Point(1, 2)); // true
// p.toString();              // "Point[x=1, y=2]"
```

```python
from dataclasses import FrozenInstanceError, dataclass, replace


@dataclass(frozen=True)
class Point:
    x: int
    y: int


p = Point(1, 2)
assert p.x == 1  # p.x() ではなく属性で読む
assert p == Point(1, 2)  # __eq__ が作られる
assert len({p, Point(1, 2)}) == 1  # frozen=True なら __hash__ も作られる
assert repr(p) == "Point(x=1, y=2)"  # __repr__ も作られる
assert replace(p, x=10) == Point(10, 2)  # 一部だけ変えた新しいインスタンスを作る

try:
    p.x = 10
except FrozenInstanceError:
    pass
else:
    raise AssertionError("FrozenInstanceError が出るはず")
```

| record | `@dataclass` |
|---|---|
| `record Point(int x, int y)` | `@dataclass(frozen=True)` の下に `x: int` と `y: int` |
| アクセサー `p.x()` | 属性 `p.x` |
| `equals`・`toString` | `__eq__`・`__repr__` (自動で作られる) |
| `hashCode` | `__hash__` (既定では `frozen=True` のときだけ作られる) |
| コンパクトコンストラクター | `__post_init__` |
| 一部を変えたコピー | `dataclasses.replace(p, x=10)` |
| (record には無い) 変更できるデータクラス | `frozen` を付けない `@dataclass` |

```python
from dataclasses import dataclass, field


@dataclass
class Order:
    order_id: str
    items: list[str] = field(default_factory=list)
    quantity: int = 1

    def __post_init__(self) -> None:  # record のコンパクトコンストラクターに当たる
        if self.quantity < 1:
            raise ValueError("quantity must be at least 1")


o = Order("A-1")
o.items.append("apple")
o.quantity = 3  # frozen でなければ変更できる
assert o == Order("A-1", ["apple"], 3)
assert Order("A-2").items == []  # インスタンスごとに新しい list ができる

try:
    Order("A-3", quantity=0)
except ValueError:
    pass
else:
    raise AssertionError("ValueError が出るはず")
```

`list` (リスト) などの可変の既定値は、`items: list[str] = []` と書くとクラスの定義で `ValueError` になるため、`field(default_factory=list)` で渡します。

## 列挙型の `Enum`

列挙型は `enum.Enum` を継承して書き、各メンバーの値は Java のコンストラクター引数の代わりに `=` の右辺に書きます。

```java
enum Status {
    ACTIVE("active"),
    INACTIVE("inactive");

    private final String value;

    Status(String value) {
        this.value = value;
    }

    String value() {
        return value;
    }
}

// Status.valueOf("ACTIVE"); Status.values();
```

```python
from enum import Enum


class Status(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"

    def label(self) -> str:  # メソッドも定義できる
        return self.value.upper()


assert Status.ACTIVE.name == "ACTIVE"  # name() に当たる
assert Status.ACTIVE.value == "active"
assert Status["INACTIVE"] is Status.INACTIVE  # valueOf("INACTIVE") に当たる
assert Status("active") is Status.ACTIVE  # 値から引く
assert list(Status) == [Status.ACTIVE, Status.INACTIVE]  # values() に当たる
assert Status.ACTIVE.label() == "ACTIVE"
assert Status.ACTIVE != "active"  # 値そのものとは等しくならない
```

`str` (文字列) を継承した `StrEnum` (Python 3.11 以降) を使うと、メンバーが文字列と等しくなり、`json.dumps` でもそのまま文字列として書き出せます。

```python
import json
from enum import StrEnum


class Color(StrEnum):
    RED = "red"
    BLUE = "blue"


assert Color.RED == "red"  # str の派生なので文字列と等しい
assert json.dumps({"color": Color.RED}) == '{"color": "red"}'
```

## equals・hashCode・toString の代わりの特殊メソッド

`==` や `str()` などの組み込みの操作は、`__eq__` のように名前の前後に下線が 2 つ付く特殊メソッドを呼び出します。

| Java | Python | 呼ばれる場面 |
|---|---|---|
| `equals(Object)` | `__eq__(self, other)` | `a == b` |
| `hashCode()` | `__hash__(self)` | `hash(a)`、`dict` (辞書) のキー、`set` (集合) の要素 |
| `toString()` | `__str__(self)` | `str(a)`、`print(a)`、f-string |
| (無い) | `__repr__(self)` | `repr(a)`、コレクションの中の表示、対話モードでの表示 |
| `compareTo` | `__lt__` など | `a < b`、`sorted` |

```python
class Money:
    def __init__(self, amount: int, currency: str) -> None:
        self.amount = amount
        self.currency = currency

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return (self.amount, self.currency) == (other.amount, other.currency)

    def __hash__(self) -> int:
        return hash((self.amount, self.currency))

    def __str__(self) -> str:
        return f"{self.amount} {self.currency}"

    def __repr__(self) -> str:
        return f"Money({self.amount!r}, {self.currency!r})"


a = Money(100, "JPY")
assert a == Money(100, "JPY")  # __eq__ が呼ばれる
assert a is not Money(100, "JPY")  # is は同じオブジェクトかを比べる
assert len({a, Money(100, "JPY")}) == 1
assert str(a) == "100 JPY"
assert f"{a}" == "100 JPY"
assert repr([a]) == "[Money(100, 'JPY')]"  # コレクションの中は __repr__ で表示される
```

値を比べて表示するだけのクラスなら、これらのメソッドを手で書かずに `@dataclass` に作らせると簡単です。
`__eq__` だけを定義すると `__hash__` が `None` になり、そのインスタンスは `set` の要素や `dict` のキーに使用できなくなります。

```python
class Item:
    def __init__(self, sku: str) -> None:
        self.sku = sku

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Item) and self.sku == other.sku


assert Item.__hash__ is None  # __eq__ だけを定義すると __hash__ は None になる

try:
    {Item("a")}
except TypeError:
    pass
else:
    raise AssertionError("TypeError が出るはず")
```

Java の `==` (参照の比較) に当たるのは `is` で、使い分けの注意は [等価と同一の比較](07-pitfalls.md#等価と同一の比較) にまとめています。

## オーバーロードの代わり

Python には引数の違う同名のメソッドを並べるオーバーロードが無く、同じ名前で 2 回定義すると後の定義だけが残ります (詳しくは [同じ名前の関数の再定義](07-pitfalls.md#同じ名前の関数の再定義))。
代わりに、やりたいことに応じて次の書き方を使います。

| やりたいこと | Python の書き方 |
|---|---|
| 引数の数を変えたい | デフォルト引数、キーワード引数 |
| 引数の型で処理を分けたい | `isinstance` や `match` での分岐、`functools.singledispatchmethod` |
| 型検査器に複数のシグネチャを伝えたい | `typing.overload` (実行時の動作は変わらない) |

```python
class Greeting:
    def greet(self, name: str, greeting: str = "Hello") -> str:
        return f"{greeting}, {name}"


g = Greeting()
assert g.greet("alice") == "Hello, alice"
assert g.greet("alice", "Hi") == "Hi, alice"
assert g.greet("alice", greeting="Hi") == "Hi, alice"  # キーワード引数でも渡せる
```

デフォルト引数とキーワード引数の書き方は [基本文法](01-basics.md#関数) の「関数」の節で扱います。

## 参考

- [Python チュートリアル「クラス」](https://docs.python.org/ja/3/tutorial/classes.html)
- [dataclasses](https://docs.python.org/ja/3/library/dataclasses.html)
- [enum](https://docs.python.org/ja/3/library/enum.html)
- [abc](https://docs.python.org/ja/3/library/abc.html)
- [typing](https://docs.python.org/ja/3/library/typing.html) (`Protocol`、`override`、`final`、`overload`)
- [データモデル](https://docs.python.org/ja/3/reference/datamodel.html) (特殊メソッドの一覧)
- [PEP 8](https://peps.python.org/pep-0008/) (命名規約)

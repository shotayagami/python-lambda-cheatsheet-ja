from check_snippets import main

SAMPLE = """\
```python
assert 7 // 2 == 3
```

```java
int x = "not checked";
```

```python
assert 1 == 2
```

````python
def test_ok():
    assert [1] * 2 == [1, 1]
````
"""


def test_counts_pass_and_fail(tmp_path, capsys):
    md = tmp_path / "sample.md"
    md.write_text(SAMPLE, encoding="utf-8")
    assert main([str(md)]) == 1
    out = capsys.readouterr().out
    assert "2/3 snippets passed" in out
    assert f"FAIL {md}:9" in out


def test_no_snippets_is_failure(tmp_path):
    md = tmp_path / "empty.md"
    md.write_text("# none\n", encoding="utf-8")
    assert main([str(md)]) == 1

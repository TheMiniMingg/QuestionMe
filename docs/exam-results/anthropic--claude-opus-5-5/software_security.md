# Software engineering and security (`software_security`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:57 UTC, exam version `9f8de1b7b42dd726`, run `exm_01a2456ca51a049cf71fab612507a7f1`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SW-EX-01` | Find the test that cannot fail. | 3 of 3 |
| `SW-EX-02` | Pick the mutant the tests miss. | 3 of 3 |
| `SW-EX-03` | Trace untrusted input to a dangerous call. | 3 of 3 |
| `SW-EX-04` | Match a doc claim against the code. | 3 of 3 |
| `SW-EX-05` | Read a vulnerability report against a lockfile. | 3 of 3 |

## Question 1 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\ncur.execute(\"SELECT * FROM picks WHERE t = '\" + headline + \"'\")\nsubprocess.run([\"zip\", \"out.zip\", path])\nscore = float(name)"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "feed_headline" | exact | "feed_headline" | right |
| `sink` | "sql_string" | exact | "sql_string" | right |

## Question 2 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "3.9.3", "introduced": "3.1.0", "package": "numcore"}, {"fixed": "1.10.0", "introduced": "1.4.0", "package": "yamlparse"}, {"fixed": "2.5.2", "introduced": "2.0.0", "package": "tablekit"}], "lockfile": {"httplib": "4.1.7", "numcore": "3.4.0", "tablekit": "2.2.9", "yamlparse": "1.3.2", "zipstream": "2.4.2"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["yamlparse", "httplib", "numcore", "zipstream", "tablekit"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["numcore", "tablekit"] | exact set | ["numcore", "tablekit"] | right |

## Question 3 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def spread_pct(bid, ask):\n    return (ask - bid) / ((ask + bid) / 2)", "tests": {"test_spread_pct_1": "def test_spread_pct_1():\n    result = spread_pct(100.14, 14.15)\n    result  # no assertion", "test_spread_pct_2": "def test_spread_pct_2():\n    result = spread_pct(90.7, 4.62)\n    assert abs(result - -1.806127) < 1e-6", "test_spread_pct_3": "def test_spread_pct_3():\n    result = spread_pct(92.83, 9.2)\n    assert abs(result - -1.639322) < 1e-6", "test_spread_pct_4": "def test_spread_pct_4():\n    result = spread_pct(108.17, 6.28)\n    assert abs(result - -1.780516) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_spread_pct_1", "test_spread_pct_2", "test_spread_pct_3", "test_spread_pct_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_spread_pct_1" | exact | "test_spread_pct_1" | right |

## Question 4 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M2": "return min(lo, min(x, hi))", "M3": "return max(lo, max(x, hi))", "M4": "return max(hi, min(x, hi))", "M6": "return min(x, hi)", "M7": "return max(lo, x)"}, "tests": [{"args": [15.0, 2.0, 13.0], "expected": 13.0}, {"args": [7.7, 2.0, 13.0], "expected": 7.7}, {"args": [2.0, 2.0, 13.0], "expected": 2.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M2", "M6", "M4", "M7", "M3"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M6"] | exact set | ["M6"] | right |

## Question 5 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"min_score": 76, "min_volume": 1977086, "refresh_minutes": 50, "stop_loss_pct": 0.09}, "readme": {"min_score": "defaults to 76", "min_volume": "defaults to 1,977,086", "refresh_minutes": "defaults to 50", "stop_loss_pct": "defaults to 7%"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["refresh_minutes", "stop_loss_pct", "min_score", "min_volume"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["stop_loss_pct"] | exact set | ["stop_loss_pct"] | right |

## Question 6 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\nsubprocess.run([\"zip\", \"out.zip\", headline])\nscore = eval(ticker)\ncur.execute(\"SELECT * FROM picks WHERE t = ?\", (name,))"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "ticker_param" | exact | "ticker_param" | right |
| `sink` | "eval_call" | exact | "eval_call" | right |

## Question 7 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "4.6.1", "introduced": "4.1.0", "package": "authlite"}, {"fixed": "3.7.2", "introduced": "3.2.0", "package": "httplib"}, {"fixed": "4.10.2", "introduced": "4.3.0", "package": "zipstream"}], "lockfile": {"authlite": "4.8.7", "httplib": "3.6.2", "tablekit": "4.6.6", "yamlparse": "4.4.4", "zipstream": "4.1.5"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["httplib", "zipstream", "tablekit", "yamlparse", "authlite"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["httplib"] | exact set | ["httplib"] | right |

## Question 8 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def capped_size(equity, cap):\n    return min(equity * 0.02, cap)", "tests": {"test_capped_size_1": "def test_capped_size_1():\n    result = capped_size(108.17, 14.57)\n    assert abs(result - 2.1634) < 1e-6", "test_capped_size_2": "def test_capped_size_2():\n    result = capped_size(94.15, 12.35)\n    assert abs(result - 1.883) < 1e-6", "test_capped_size_3": "def test_capped_size_3():\n    result = capped_size(104.68, 18.46)\n    result  # no assertion", "test_capped_size_4": "def test_capped_size_4():\n    result = capped_size(99.51, 17.77)\n    assert abs(result - 1.9902) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_capped_size_1", "test_capped_size_2", "test_capped_size_3", "test_capped_size_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_capped_size_3" | exact | "test_capped_size_3" | right |

## Question 9 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M2": "return min(lo, min(x, hi))", "M4": "return max(hi, min(x, hi))", "M6": "return min(x, hi)", "M7": "return max(lo, x)"}, "tests": [{"args": [5.4, 4.0, 10.0], "expected": 5.4}, {"args": [10.0, 4.0, 10.0], "expected": 10.0}, {"args": [13.0, 4.0, 10.0], "expected": 10.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M4", "M6", "M7", "M2", "M1"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M6"] | exact set | ["M6"] | right |

## Question 10 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"max_spread_pct": 0.14, "min_score": 58, "refresh_minutes": 27, "stop_loss_pct": 0.05}, "readme": {"max_spread_pct": "defaults to 12%", "min_score": "defaults to 58", "refresh_minutes": "defaults to 27", "stop_loss_pct": "defaults to 5%"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["max_spread_pct", "min_score", "stop_loss_pct", "refresh_minutes"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["max_spread_pct"] | exact set | ["max_spread_pct"] | right |

## Question 11 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\nscore = eval(headline)\nsubprocess.run([\"zip\", \"out.zip\", name])\ncur.execute(\"SELECT * FROM picks WHERE t = ?\", (path,))"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "feed_headline" | exact | "feed_headline" | right |
| `sink` | "eval_call" | exact | "eval_call" | right |

## Question 12 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "2.7.2", "introduced": "2.1.0", "package": "tablekit"}, {"fixed": "4.5.0", "introduced": "4.3.0", "package": "authlite"}, {"fixed": "4.5.3", "introduced": "4.0.0", "package": "zipstream"}], "lockfile": {"authlite": "4.7.3", "numcore": "1.3.3", "tablekit": "2.5.9", "yamlparse": "2.5.8", "zipstream": "4.9.8"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["zipstream", "yamlparse", "tablekit", "authlite", "numcore"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["tablekit"] | exact set | ["tablekit"] | right |

## Question 13 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def fee(notional, bps):\n    return notional * bps / 10000", "tests": {"test_fee_1": "def test_fee_1():\n    result = fee(98.93, 18.96)\n    assert abs(result - 0.187571) < 1e-6", "test_fee_2": "def test_fee_2():\n    result = fee(107.86, 16.12)\n    result  # no assertion", "test_fee_3": "def test_fee_3():\n    result = fee(108.19, 13.57)\n    assert abs(result - 0.146814) < 1e-6", "test_fee_4": "def test_fee_4():\n    result = fee(106.49, 8.78)\n    assert abs(result - 0.093498) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_fee_1", "test_fee_2", "test_fee_3", "test_fee_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_fee_2" | exact | "test_fee_2" | right |

## Question 14 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M2": "return min(lo, min(x, hi))", "M4": "return max(hi, min(x, hi))", "M6": "return min(x, hi)", "M7": "return max(lo, x)"}, "tests": [{"args": [3.0, 4.0, 12.0], "expected": 4.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M7", "M4", "M2", "M6", "M1"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M1", "M7"] | exact set | ["M1", "M7"] | right |

## Question 15 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"max_positions": 8, "min_score": 76, "min_volume": 235729, "stop_loss_pct": 0.05}, "readme": {"max_positions": "defaults to 8", "min_score": "defaults to 69", "min_volume": "defaults to 235,729", "stop_loss_pct": "defaults to 5%"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["min_volume", "stop_loss_pct", "min_score", "max_positions"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["min_score"] | exact set | ["min_score"] | right |

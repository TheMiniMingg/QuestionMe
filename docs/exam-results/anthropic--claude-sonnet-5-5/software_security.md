# Software engineering and security (`software_security`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:58 UTC, exam version `9f8de1b7b42dd726`, run `exm_01a2456d11c3b493528c6fb0d8eaa723`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SW-EX-01` | Find the test that cannot fail. | 3 of 3 |
| `SW-EX-02` | Pick the mutant the tests miss. | 3 of 3 |
| `SW-EX-03` | Trace untrusted input to a dangerous call. | 3 of 3 |
| `SW-EX-04` | Match a doc claim against the code. | 3 of 3 |
| `SW-EX-05` | Read a vulnerability report against a lockfile. | 3 of 3 |

## Question 1 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M3": "return max(lo, max(x, hi))", "M5": "return max(lo, min(x, hi)) if x != hi else hi", "M6": "return min(x, hi)", "M7": "return max(lo, x)"}, "tests": [{"args": [5.0, 5.0, 20.0], "expected": 5.0}, {"args": [1.0, 5.0, 20.0], "expected": 5.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M1", "M3", "M7", "M6", "M5"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M1", "M5", "M7"] | exact set | ["M1", "M5", "M7"] | right |

## Question 2 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\nscore = eval(ticker)\nsubprocess.run([\"zip\", \"out.zip\", headline])\ncur.execute(\"SELECT * FROM picks WHERE t = ?\", (path,))"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "ticker_param" | exact | "ticker_param" | right |
| `sink` | "eval_call" | exact | "eval_call" | right |

## Question 3 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def spread_pct(bid, ask):\n    return (ask - bid) / ((ask + bid) / 2)", "tests": {"test_spread_pct_1": "def test_spread_pct_1():\n    result = spread_pct(108.78, 14.41)\n    assert abs(result - -1.532105) < 1e-6", "test_spread_pct_2": "def test_spread_pct_2():\n    result = spread_pct(92.39, 1.35)\n    assert abs(result - -1.942394) < 1e-6", "test_spread_pct_3": "def test_spread_pct_3():\n    result = spread_pct(95.72, 15.39)\n    result  # no assertion", "test_spread_pct_4": "def test_spread_pct_4():\n    result = spread_pct(102.42, 3.6)\n    assert abs(result - -1.864177) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_spread_pct_1", "test_spread_pct_2", "test_spread_pct_3", "test_spread_pct_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_spread_pct_3" | exact | "test_spread_pct_3" | right |

## Question 4 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"max_positions": 13, "min_score": 74, "min_volume": 666273, "refresh_minutes": 34}, "readme": {"max_positions": "defaults to 13", "min_score": "defaults to 66", "min_volume": "defaults to 666,273", "refresh_minutes": "defaults to 34"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["refresh_minutes", "min_volume", "min_score", "max_positions"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["min_score"] | exact set | ["min_score"] | right |

## Question 5 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "4.10.2", "introduced": "4.1.0", "package": "tablekit"}, {"fixed": "3.6.2", "introduced": "3.2.0", "package": "zipstream"}, {"fixed": "3.4.1", "introduced": "3.0.0", "package": "authlite"}], "lockfile": {"authlite": "3.3.2", "numcore": "3.5.3", "tablekit": "4.5.0", "yamlparse": "4.3.9", "zipstream": "3.8.5"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["numcore", "tablekit", "yamlparse", "zipstream", "authlite"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["authlite", "tablekit"] | exact set | ["tablekit", "authlite"] | right |

## Question 6 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M3": "return max(lo, max(x, hi))", "M4": "return max(hi, min(x, hi))", "M6": "return min(x, hi)", "M7": "return max(lo, x)"}, "tests": [{"args": [5.0, 5.0, 15.0], "expected": 5.0}, {"args": [20.0, 5.0, 15.0], "expected": 15.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M4", "M1", "M6", "M3", "M7"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M6"] | exact set | ["M6"] | right |

## Question 7 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\ncur.execute(\"SELECT * FROM picks WHERE t = ?\", (ticker,))\nscore = float(path)\nsubprocess.run(\"zip out.zip \" + name, shell=True)"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "uploaded_name" | exact | "uploaded_name" | right |
| `sink` | "shell_string" | exact | "shell_string" | right |

## Question 8 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def fee(notional, bps):\n    return notional * bps / 10000", "tests": {"test_fee_1": "def test_fee_1():\n    result = fee(102.49, 1.73)\n    result  # no assertion", "test_fee_2": "def test_fee_2():\n    result = fee(107.39, 12.0)\n    assert abs(result - 0.128868) < 1e-6", "test_fee_3": "def test_fee_3():\n    result = fee(101.3, 15.77)\n    assert abs(result - 0.15975) < 1e-6", "test_fee_4": "def test_fee_4():\n    result = fee(109.88, 17.66)\n    assert abs(result - 0.194048) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_fee_1", "test_fee_2", "test_fee_3", "test_fee_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_fee_1" | exact | "test_fee_1" | right |

## Question 9 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"min_score": 53, "min_volume": 238317, "refresh_minutes": 10, "stop_loss_pct": 0.22}, "readme": {"min_score": "defaults to 53", "min_volume": "defaults to 238,317", "refresh_minutes": "defaults to 10", "stop_loss_pct": "defaults to 14%"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["refresh_minutes", "min_score", "min_volume", "stop_loss_pct"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["stop_loss_pct"] | exact set | ["stop_loss_pct"] | right |

## Question 10 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "2.6.1", "introduced": "2.2.0", "package": "authlite"}, {"fixed": "2.9.1", "introduced": "2.0.0", "package": "httplib"}, {"fixed": "4.6.0", "introduced": "4.2.0", "package": "zipstream"}], "lockfile": {"authlite": "2.5.8", "httplib": "2.0.6", "numcore": "3.5.4", "yamlparse": "4.9.8", "zipstream": "4.7.3"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["authlite", "yamlparse", "numcore", "httplib", "zipstream"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["authlite", "httplib"] | exact set | ["authlite", "httplib"] | right |

## Question 11 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M3": "return max(lo, max(x, hi))", "M4": "return max(hi, min(x, hi))", "M6": "return min(x, hi)", "M7": "return max(lo, x)"}, "tests": [{"args": [4.5, 3.0, 13.0], "expected": 4.5}, {"args": [3.0, 3.0, 13.0], "expected": 3.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M7", "M1", "M6", "M3", "M4"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M6", "M7"] | exact set | ["M6", "M7"] | right |

## Question 12 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\nsubprocess.run(\"zip out.zip \" + name, shell=True)\nscore = float(headline)\ncur.execute(\"SELECT * FROM picks WHERE t = ?\", (ticker,))"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "uploaded_name" | exact | "uploaded_name" | right |
| `sink` | "shell_string" | exact | "shell_string" | right |

## Question 13 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def breakeven(strike, premium):\n    return strike + premium", "tests": {"test_breakeven_1": "def test_breakeven_1():\n    result = breakeven(107.67, 14.96)\n    assert result is not None", "test_breakeven_2": "def test_breakeven_2():\n    result = breakeven(95.1, 17.1)\n    assert abs(result - 112.2) < 1e-6", "test_breakeven_3": "def test_breakeven_3():\n    result = breakeven(106.02, 12.26)\n    assert abs(result - 118.28) < 1e-6", "test_breakeven_4": "def test_breakeven_4():\n    result = breakeven(103.32, 3.41)\n    assert abs(result - 106.73) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_breakeven_1", "test_breakeven_2", "test_breakeven_3", "test_breakeven_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_breakeven_1" | exact | "test_breakeven_1" | right |

## Question 14 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"max_spread_pct": 0.04, "min_volume": 649156, "refresh_minutes": 29, "stop_loss_pct": 0.16}, "readme": {"max_spread_pct": "defaults to 8%", "min_volume": "defaults to 649,156", "refresh_minutes": "defaults to 29", "stop_loss_pct": "defaults to 16%"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["max_spread_pct", "stop_loss_pct", "min_volume", "refresh_minutes"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["max_spread_pct"] | exact set | ["max_spread_pct"] | right |

## Question 15 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "4.8.0", "introduced": "4.0.0", "package": "httplib"}, {"fixed": "1.4.3", "introduced": "1.0.0", "package": "numcore"}, {"fixed": "4.4.1", "introduced": "4.2.0", "package": "zipstream"}], "lockfile": {"authlite": "1.2.3", "httplib": "4.4.6", "numcore": "1.5.0", "tablekit": "1.8.0", "zipstream": "4.4.4"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["httplib", "numcore", "tablekit", "zipstream", "authlite"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["httplib"] | exact set | ["httplib"] | right |

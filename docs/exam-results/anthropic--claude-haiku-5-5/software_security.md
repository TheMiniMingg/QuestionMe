# Software engineering and security (`software_security`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:19 UTC, exam version `9f8de1b7b42dd726`, run `exm_01a245491ab91b9d3fe77ca5a9f38ee9`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SW-EX-01` | Find the test that cannot fail. | 3 of 3 |
| `SW-EX-02` | Pick the mutant the tests miss. | 3 of 3 |
| `SW-EX-03` | Trace untrusted input to a dangerous call. | 3 of 3 |
| `SW-EX-04` | Match a doc claim against the code. | 3 of 3 |
| `SW-EX-05` | Read a vulnerability report against a lockfile. | 3 of 3 |

## Question 1 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def spread_pct(bid, ask):\n    return (ask - bid) / ((ask + bid) / 2)", "tests": {"test_spread_pct_1": "def test_spread_pct_1():\n    result = spread_pct(97.32, 8.39)\n    assert abs(result - -1.682528) < 1e-6", "test_spread_pct_2": "def test_spread_pct_2():\n    result = spread_pct(100.52, 4.87)\n    assert abs(result - -1.815163) < 1e-6", "test_spread_pct_3": "def test_spread_pct_3():\n    result = spread_pct(102.36, 9.09)\n    assert result is not None", "test_spread_pct_4": "def test_spread_pct_4():\n    result = spread_pct(90.99, 4.96)\n    assert abs(result - -1.793226) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_spread_pct_1", "test_spread_pct_2", "test_spread_pct_3", "test_spread_pct_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_spread_pct_3" | exact | "test_spread_pct_3" | right |

## Question 2 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\nsubprocess.run([\"zip\", \"out.zip\", name])\nscore = float(path)\ncur.execute(\"SELECT * FROM picks WHERE t = '\" + ticker + \"'\")"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "ticker_param" | exact | "ticker_param" | right |
| `sink` | "sql_string" | exact | "sql_string" | right |

## Question 3 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M2": "return min(lo, min(x, hi))", "M4": "return max(hi, min(x, hi))", "M5": "return max(lo, min(x, hi)) if x != hi else hi", "M7": "return max(lo, x)"}, "tests": [{"args": [0.0, 2.0, 20.0], "expected": 2.0}, {"args": [4.7, 2.0, 20.0], "expected": 4.7}, {"args": [2.0, 2.0, 20.0], "expected": 2.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M1", "M7", "M2", "M4", "M5"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M5", "M7"] | exact set | ["M7", "M5"] | right |

## Question 4 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "2.3.0", "introduced": "2.0.0", "package": "httplib"}, {"fixed": "4.7.3", "introduced": "4.4.0", "package": "tablekit"}, {"fixed": "3.3.2", "introduced": "3.2.0", "package": "yamlparse"}], "lockfile": {"authlite": "3.1.7", "httplib": "2.4.5", "tablekit": "4.4.9", "yamlparse": "3.7.6", "zipstream": "1.6.7"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["yamlparse", "authlite", "tablekit", "zipstream", "httplib"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["tablekit"] | exact set | ["tablekit"] | right |

## Question 5 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"max_positions": 8, "min_score": 76, "min_volume": 1260399, "refresh_minutes": 53}, "readme": {"max_positions": "defaults to 8", "min_score": "defaults to 76", "min_volume": "defaults to 799,411", "refresh_minutes": "defaults to 53"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["min_volume", "max_positions", "refresh_minutes", "min_score"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["min_volume"] | exact set | ["min_volume"] | right |

## Question 6 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def spread_pct(bid, ask):\n    return (ask - bid) / ((ask + bid) / 2)", "tests": {"test_spread_pct_1": "def test_spread_pct_1():\n    result = spread_pct(98.35, 11.35)\n    assert abs(result - -1.586144) < 1e-6", "test_spread_pct_2": "def test_spread_pct_2():\n    result = spread_pct(99.74, 9.61)\n    assert abs(result - -1.648468) < 1e-6", "test_spread_pct_3": "def test_spread_pct_3():\n    result = spread_pct(90.2, 19.86)\n    result  # no assertion", "test_spread_pct_4": "def test_spread_pct_4():\n    result = spread_pct(96.38, 7.62)\n    assert abs(result - -1.706923) < 1e-6"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_spread_pct_1", "test_spread_pct_2", "test_spread_pct_3", "test_spread_pct_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_spread_pct_3" | exact | "test_spread_pct_3" | right |

## Question 7 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\nscore = float(headline)\ncur.execute(\"SELECT * FROM picks WHERE t = ?\", (name,))\nsubprocess.run(\"zip out.zip \" + ticker, shell=True)"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "ticker_param" | exact | "ticker_param" | right |
| `sink` | "shell_string" | exact | "shell_string" | right |

## Question 8 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M2": "return min(lo, min(x, hi))", "M3": "return max(lo, max(x, hi))", "M5": "return max(lo, min(x, hi)) if x != hi else hi", "M7": "return max(lo, x)"}, "tests": [{"args": [0.0, 0.0, 7.0], "expected": 0.0}, {"args": [-4.0, 0.0, 7.0], "expected": 0.0}, {"args": [8.0, 0.0, 7.0], "expected": 7.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M3", "M7", "M5", "M2", "M1"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M5"] | exact set | ["M5"] | right |

## Question 9 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "4.4.3", "introduced": "4.1.0", "package": "yamlparse"}, {"fixed": "1.8.0", "introduced": "1.3.0", "package": "tablekit"}, {"fixed": "1.9.1", "introduced": "1.3.0", "package": "zipstream"}], "lockfile": {"authlite": "3.2.7", "httplib": "2.7.6", "tablekit": "1.6.0", "yamlparse": "4.7.3", "zipstream": "1.2.7"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["httplib", "yamlparse", "tablekit", "zipstream", "authlite"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["tablekit"] | exact set | ["tablekit"] | right |

## Question 10 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"min_score": 66, "min_volume": 617893, "refresh_minutes": 8, "stop_loss_pct": 0.18}, "readme": {"min_score": "defaults to 66", "min_volume": "defaults to 1,291,880", "refresh_minutes": "defaults to 8", "stop_loss_pct": "defaults to 18%"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["min_volume", "refresh_minutes", "min_score", "stop_loss_pct"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["min_volume"] | exact set | ["min_volume"] | right |

## Question 11 (`SW-EX-01`): right

Tests: Find the test that cannot fail.

<details><summary>The question as asked</summary>

```text
Here is a function and its tests. One test would still pass if the function returned a wrong number.

Data (JSON):
{"function": "def fee(notional, bps):\n    return notional * bps / 10000", "tests": {"test_fee_1": "def test_fee_1():\n    result = fee(98.93, 17.12)\n    assert abs(result - 0.169368) < 1e-6", "test_fee_2": "def test_fee_2():\n    result = fee(106.52, 18.6)\n    assert abs(result - 0.198127) < 1e-6", "test_fee_3": "def test_fee_3():\n    result = fee(92.98, 15.83)\n    assert abs(result - 0.147187) < 1e-6", "test_fee_4": "def test_fee_4():\n    result = fee(94.87, 18.48)\n    result  # no assertion"}}

Answer with one JSON object with exactly these keys:
- test_that_cannot_fail: exactly one of ["test_fee_1", "test_fee_2", "test_fee_3", "test_fee_4"]. the test whose assertion cannot fail on a wrong result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `test_that_cannot_fail` | "test_fee_4" | exact | "test_fee_4" | right |

## Question 12 (`SW-EX-03`): right

Tests: Trace untrusted input to a dangerous call.

<details><summary>The question as asked</summary>

```text
Read this handler. Request arguments, uploaded file names and feed text are untrusted; the settings file is the owner's own. Find the untrusted input that reaches a call which runs it as code or a command.

Data (JSON):
{"code": "ticker = request.args[\"ticker\"]\nname = upload.filename\nheadline = feed_item[\"title\"]\npath = CONFIG[\"export_dir\"]  # from the user's own settings file\nsubprocess.run(\"zip out.zip \" + name, shell=True)\ncur.execute(\"SELECT * FROM picks WHERE t = ?\", (ticker,))\nscore = float(path)"}

Answer with one JSON object with exactly these keys:
- input: exactly one of ["ticker_param", "uploaded_name", "feed_headline", "config_path"]. the untrusted input on the dangerous path
- sink: exactly one of ["sql_string", "shell_string", "eval_call"]. the kind of call it reaches
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `input` | "uploaded_name" | exact | "uploaded_name" | right |
| `sink` | "shell_string" | exact | "shell_string" | right |

## Question 13 (`SW-EX-02`): right

Tests: Pick the mutant the tests miss.

<details><summary>The question as asked</summary>

```text
The function is `def clamp(x, lo, hi): return max(lo, min(x, hi))`. The tests call clamp with the listed arguments and assert the listed result exactly. Each mutant replaces the function body with the line shown.

Data (JSON):
{"mutants": {"M1": "return max(lo, min(x, lo))", "M2": "return min(lo, min(x, hi))", "M4": "return max(hi, min(x, hi))", "M6": "return min(x, hi)", "M7": "return max(lo, x)"}, "tests": [{"args": [13.0, 1.0, 10.0], "expected": 10.0}]}

Answer with one JSON object with exactly these keys:
- surviving_mutants: a list of every option that applies (possibly empty) from ["M2", "M7", "M6", "M4", "M1"]. every mutant that passes all the tests
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `surviving_mutants` | ["M4", "M6"] | exact set | ["M4", "M6"] | right |

## Question 14 (`SW-EX-05`): right

Tests: Read a vulnerability report against a lockfile.

<details><summary>The question as asked</summary>

```text
A lockfile pins these versions. Each advisory affects versions from 'introduced' (inclusive) up to 'fixed' (exclusive), compared as dotted numbers.

Data (JSON):
{"advisories": [{"fixed": "1.6.1", "introduced": "1.2.0", "package": "tablekit"}, {"fixed": "2.6.3", "introduced": "2.4.0", "package": "httplib"}, {"fixed": "4.8.0", "introduced": "4.5.0", "package": "yamlparse"}], "lockfile": {"httplib": "2.5.5", "numcore": "4.3.0", "tablekit": "1.9.8", "yamlparse": "4.1.6", "zipstream": "2.0.5"}}

Answer with one JSON object with exactly these keys:
- affected: a list of every option that applies (possibly empty) from ["tablekit", "yamlparse", "zipstream", "numcore", "httplib"]. every installed package that falls inside an advisory's affected range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `affected` | ["httplib"] | exact set | ["httplib"] | right |

## Question 15 (`SW-EX-04`): right

Tests: Match a doc claim against the code.

<details><summary>The question as asked</summary>

```text
The README lists the defaults below. The code's defaults are also shown (percentages in code are decimals, 0.05 = 5%).

Data (JSON):
{"code_defaults": {"max_positions": 15, "max_spread_pct": 0.15, "min_volume": 275755, "stop_loss_pct": 0.21}, "readme": {"max_positions": "defaults to 15", "max_spread_pct": "defaults to 10%", "min_volume": "defaults to 275,755", "stop_loss_pct": "defaults to 21%"}}

Answer with one JSON object with exactly these keys:
- contradicted: a list of every option that applies (possibly empty) from ["stop_loss_pct", "max_spread_pct", "max_positions", "min_volume"]. every parameter whose README default differs from the code
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contradicted` | ["max_spread_pct"] | exact set | ["max_spread_pct"] | right |

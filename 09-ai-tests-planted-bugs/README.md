# Planted bugs: do tests written from a spec catch them?

Sponsored by GMI Cloud.

This tutorial checks whether tests written from a short spec catch planted logic bugs. A text model reads a spec for each of three small functions and returns input and output pairs. Those pairs become pytest files. Each file runs first on a clean reference version of the function, then on three planted-bug versions. A bug counts as caught only when the reference passes the same file and the bug version fails it.

The model never sees the reference code, the bugs, or the test harness. Its reply is read as data and checked against a fixed shape. Nothing it returns is run.

This public copy runs offline. It replays saved replies, so every step can be read and run without a model call.

## What is real and what is not

- The series asked a GMI Cloud text model once for each of the three functions. That live step is not in this copy.
- The replies in `fixtures/replies/` are synthetic. They were written by hand from the spec and its examples, in the reply shape the code expects. They are not model output.
- The replies overlap heavily with the golden cases, so the replay shows the pipeline and the harness. It does not show how well a model finds bugs.
- The series' live results, and the offline re-score of those live replies, are not reproduced here.
- The three functions and their nine planted bugs are invented for this test. The bugs are listed in `candidates/planted.json`.

## The prompt

The model gets this system prompt:

```text
You write expected values for unit tests from a specification. Reply with one JSON object and nothing else: no code, no prose, no code fence. The object has one key, "cases", holding a list of 6 to 12 objects. Each object has two keys. "args" is the list of positional arguments, each a JSON value. "expected" is the value the function must return, as a JSON value, or the object {"raises": "ValueError"} when it must raise ValueError. Cover typical inputs, edge cases and the invalid inputs the specification names. Use only the specification below.
```

Its user message is the specification for one function. For `slugify`, it reads:

```text
Specification for slugify(text: str) -> str:
Write slugify(text: str) -> str. Steps, in order: change each uppercase ASCII letter A to Z into its lowercase letter, and leave every other character as it is. Then replace each run of one or more characters that is not a lowercase ASCII letter a to z or a digit 0 to 9 with a single hyphen. Then remove hyphens at the start and at the end. If nothing is left, return an empty string. Examples: 'Hello, World!' gives 'hello-world'. '  --A__b--  ' gives 'a-b'. '!!!' gives ''.
```

The other two specifications, for `merge_intervals` and `roman_numerals`, are in `plant_check/specs.py`.

## Reply check

A reply passes only if:

- It is one JSON object with exactly one key, `cases`, set to a list of 4 to 20 objects.
- Each case has exactly two keys, `args` (a list with one value) and `expected`.
- Each value fits its function. For `slugify`, the text is at most 60 characters and the expected string at most 80. For `merge_intervals`, the input is at most 12 integer pairs from -1000 to 1000, each with start at or before end. For `roman_numerals`, the number is an integer from -10000 to 10000, and the expected value is a Roman numeral or `{"raises": "ValueError"}`.
- Text uses printable characters. The stricter ASCII rule is also available, and `rescore --rule ascii` applies it.

A case that fails its check is rejected, and the reason is logged. A reply that is not valid, or leaves a function with fewer than four usable cases, stops the run. Nothing is retried.

## Tests written from the cases

Each function's accepted cases become one pytest file. Every value is written as a Python literal with `ascii()`, so no model text is run. The reference and each planted bug run in a fresh folder, with a 120-second limit per run.

## How a bug counts as caught

The reference must pass its file. A planted bug is caught when it fails at least one case in that file. A catch counts only when the reference passed the same file. If the reference fails, that function is not counted.

## Run it

Needs Python 3 with pytest installed. From the folder:

```powershell
.\demo.ps1
```

Or step by step:

```powershell
py -3 -m unittest discover -s tests -t . -v
py -3 -m plant_check golden --out out\golden
py -3 -m plant_check replay --out out
py -3 -m plant_check rescore --rule ascii --out out\rescore-ascii
```

## Clean run

From a fresh copy of this folder, `demo.ps1` gave:

- Tests: 31 run, OK. This step took about seven minutes on the laptop used, mostly pytest start-up time.
- Golden cases: reference passes 3 of 3; 9 of 9 planted bugs killed.
- Replay: 8 cases accepted for each function, none rejected; reference passes 3 of 3; 9 of 9 planted bugs killed.
- ASCII re-score of the same replies: the one non-ASCII slugify case is refused (7 of 8 accepted); 9 of 9 bugs still killed.

These numbers show that the harness and the checks work on these fixtures. They are not a model result.

## Tests

- Cases (13): reply shape, case shape for each function, boolean and integer rules, the raises form, extra keys, and the accepted and rejected split
- Generation (3): the test file parses, imports the target, has a raises block, and keeps quotes inside one literal
- Pipeline (4): a complete run, a backend error stops at once, a refused reply stops without a retry, and too few usable cases stops the run
- Golden kill (1): the reference passes and all nine planted bugs are killed
- Rescore (6): the saved reply holds the non-ASCII case, the printable rule accepts it, the ASCII rule refuses it, control and surrogate characters are refused, the generated literals are ASCII and pass the reference, and the printable re-score counts and kills
- Command line (4): replay writes tests and scores them, a missing reply stops the run, the ASCII rule rejects the one non-ASCII case, and a reply that is not JSON is refused

## Limits

- Three small functions, nine planted bugs, and eight cases per function. This is a small sample.
- The fixture replies overlap the golden cases. The replay shows the pipeline, not the model.
- The spec is short. A real test writer may find bugs this spec does not describe.
- A bug that survives would show a gap in the tests for these functions. It would not rank models.

## Folder layout

```text
plant_check/   case checks, specs and prompt, pipeline, test writer, runner, harness, re-score, offline backend, command line
candidates/    reference and planted-bug versions of three functions, planted.json
fixtures/      golden_cases.json (hand-written), replies/ (synthetic)
tests/         offline unit tests and a command line test
demo.ps1       tests, golden cases, replay and the ASCII re-score in one run
```

## Not included

The live client, the run records and live results from the series, the clip tool, and notes kept outside this repo are not in this copy.

Licensed under the MIT License. See the root `LICENSE`.

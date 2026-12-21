# Parallel Harness Starter

Two coding tasks pass their own checks. The customer downloads a CSV containing only a header. Can your harness catch it?

Run this example locally in Python 3.12+ with no API key, package install or network access. It uses deterministic stand-ins for two coding agents.

[Join the Parallel Software Factory waitlist for planned hosted cloud workspaces](https://parallelsoftwarefactory.com/?utm_source=github&utm_campaign=harness_starter)

[Download the 30-second illustrated workflow](https://github.com/deepmehta11/parallel-harness-starter/releases/download/v0.1.0/PSF-30s.mp4) · MP4, 6 MB. The video depicts the planned cloud workflow. The code below reproduces the CSV failure locally.

## Break the export

```sh
git clone https://github.com/deepmehta11/parallel-harness-starter.git
cd parallel-harness-starter
python3 harness.py --mismatch
```

```text
PASS  API returns order A17
PASS  Download exports A17 from its mock
BLOCKED  expected order A17 in the CSV, got []
```

Exit code **1** is intentional. The API sends `orders`. The download handler expects `rows`, and its mock makes the same mistake. A missing field turns into an empty list, so the export quietly loses every order.

## Fix the contract

```sh
python3 harness.py
```

```text
PASS  API returns order A17
PASS  Download exports A17 from its mock
PASS  Combined export contains order A17
```

Exit code **0** means the combined check passed. It sends the API’s actual JSON into the download handler, parses the CSV and compares the entire order, including a quoted comma in `Tea, green`.

## How the harness works

1. [The harness](harness.py) launches both builders concurrently in separate temporary directories. Each builder writes one file and runs a focused check.
2. The harness collects only [api.py](fixtures/api.py) from one workspace and [download.py](fixtures/download.py) from the other. Unexpected files or symlinks block assembly.
3. A fresh directory receives the two outputs. The harness owns the integration check outside both task directories. Neither worker supplies the expected result.
4. Temporary directories are removed after each run. No branch, commit or pull request is created.

## Use your own builders

Replace the body of `build()` in [harness.py](harness.py) with a call to a trusted local program. Keep the two roles and the output filenames for your first experiment. For example, if your program accepts a role and writes its result in the current directory, use this adapter.

```python
subprocess.run(
    ["/absolute/path/to/your-builder", role],
    cwd=workspace,
    env={"PATH": "/usr/bin:/bin"},
    check=True,
    timeout=120,
)
```

The `--mismatch` switch is for the bundled fixtures. For a different feature, change the output names, the per-task checks and the independent acceptance check together. Pick one known input that must survive the whole workflow.

**Security boundary.** Temporary directories separate files, but all processes run as your local user. Only run trusted code with this demo. For untrusted agent output, put each builder and the verifier in separate disposable sandboxes, keep credentials out of generated code and mount the acceptance check read-only.

## Test the harness

```sh
python3 -B -m unittest -v
```

[The tests](test_harness.py) cover concurrent execution, file ownership, the working export and the broken contract.

[Apache License 2.0](LICENSE) · [Private beta waitlist for hosted cloud workspaces](https://parallelsoftwarefactory.com/?utm_source=github&utm_campaign=harness_starter)

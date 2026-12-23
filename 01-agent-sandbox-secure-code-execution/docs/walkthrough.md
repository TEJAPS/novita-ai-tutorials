# Implementation and execution — Tutorial 01

Follow in order. Each numbered exercise isolates one concept before the full agent. All examples use the same tutorial directory and .env; live examples may consume credits. No local model or GPU is required.

## 0. Setup

Follow the [shared setup instructions](../../docs/getting-started.md). Use Python 3.12, uv and Cursor; keep the project's .venv separate from your global interpreter.

```powershell
uv sync
uv run python --version
uv pip show python-dotenv novita-sandbox openai streamlit pandas
uv run python -m unittest discover -s tests -v
```

The source project declares `novita-sandbox>=2.1.7,<3`, `python-dotenv>=1,<2`, `openai>=1,<3`, `streamlit>=1.40,<2` and `pandas>=2,<4`; uv.lock resolves versions. Python-dotenv loads environment settings; it is not a separate installation step once you sync.

Your local .env should contain the actual API key and optionally a model:

```dotenv
NOVITA_API_KEY=your-own-key
NOVITA_MODEL=qwen/qwen4-35b-a3b
```

Keep this file private. Never print actual credentials.

The following commands assume the working directory is `01-agent-sandbox-secure-code-execution`.

## 1. Basic sandbox creation

```powershell
uv run python -m examples.01_basic_sandbox
```

Open [01_basic_sandbox.py](../examples/01_basic_sandbox.py).

- Load .env locally.
- Create a short-lived sandbox with a 120-second lifetime and public port access disabled.
- Submit a fixed command using `sandbox.commands.run("python3 -c 'print(6 * 7)'")`.
- Inspect stdout, stderr and exit code.
- Always call sandbox.kill() in finally.

Expected:

```text
Sandbox ID: <generated id>
Executing Python code in Novita Sandbox...
Standard output: 42
Standard error:
Exit code: 0
```

There is no LLM involved. The SDK runs locally and the Python command runs remotely.

## 2. Local versus remote execution

```powershell
uv run python -m examples.02_local_vs_remote
```

Open [02_local_vs_remote.py](../examples/02_local_vs_remote.py).

The program creates a harmless marker in a unique local temporary directory. It compares operating systems, Python versions, short hashed host identifiers, working-directory names and marker existence. No secrets or real files are inspected. Only a generated directory name is sent.

Observed on Teja's machine: local Windows/Python 3.12.12, remote Linux/Python 3.13.18; local marker True, remote marker False. Versions, directories, hashes and sandbox IDs vary. The marker test demonstrates separate filesystem state for that sample, not proof of all isolation properties.

## 3. Sandbox lifecycle and state

```powershell
uv run python -m examples.03_sandbox_lifecycle
```

Open [03_sandbox_lifecycle.py](../examples/03_sandbox_lifecycle.py).

The context manager creates a sandbox, measures observed creation latency, writes a state file in one command, reads it in a second command, and terminates via finally. If available, is_running() verifies post-termination state.

Expected: a unique sandbox ID, measured latency, session-ok, termination (and False status if supported).

A sandbox can keep state across commands during its lifetime. Do not infer persistent data after kill. Creation latency is a single observation rather than a benchmark. This fixed-code lesson uses offline=False and must not run untrusted generated code.

## 4. Upload, process, download

```powershell
uv run python -m examples.04_file_operations
```

Open [04_file_operations.py](../examples/04_file_operations.py).

1. Read the bundled sales CSV locally.
2. Upload it to /tmp/tutorial_sales.csv inside the sandbox.
3. Use remote Python to count rows.
4. Write a text report remotely.
5. Read it through the SDK and write outputs/report.txt locally.

Expected:

```text
Sales rows: 12
Saved: outputs/report.txt
```

The outputs folder is ignored by Git. The sandbox has no implicit access to local files; the host explicitly transfers the chosen data. As with 03, this lesson uses fixed code and does not request full outbound restrictions.

## 5. Execute a supplied Python string

```powershell
uv run python -m examples.05_code_execution
```

Open [05_code_execution.py](../examples/05_code_execution.py) and [sandbox_manager.py](../src/sandbox_manager.py).

The host passes a Python code string, not a command built from user input. execute_python validates the type and size, writes a script to a generated remote path and runs a fixed shell wrapper invoking python3 -I. The remote Python process computes the sum.

Expected:

```text
{'exit_code': 0, 'stdout': '5050\n', 'stderr': ''}
```

No local exec() or eval() of generated code. This exercise requests the restricted sandbox configuration, but does not itself run the preflight security probe; the full agent does.

## 6. Failure, timeout and recovery

```powershell
uv run python -m examples.06_error_handling
```

Open [06_error_handling.py](../examples/06_error_handling.py).

| Test | Code | Expected |
| --- | --- | --- |
| Runtime error | print(1 / 0) | Nonzero exit and ZeroDivisionError in stderr |
| Foreground timeout | Sleep 30 seconds | Exit code 124 for timeout |
| Recovery | print(1 / 2) | Exit code 0, stdout 0.5 |

Expected failures are successful demonstrations, not failed test cases. The context manager terminates the sandbox when the exercise ends.

## 7. Sample security verification

```powershell
uv run python -m examples.07_security_demo
```

Open [07_security_demo.py](../examples/07_security_demo.py).

The sandbox requests no internet access, a deny-all IPv4 CIDR and disabled public port traffic. The probe checks for a nonempty NOVITA_API_KEY variable and a certificate-valid TLS handshake to one public destination; it records TCP connection separately.

Observed result:

```text
{'novita_key_present': False, 'sample_tcp_connected': True, 'sample_egress_reachable': False}
Sample checks passed; these are not exhaustive security tests.
```

A TCP connection can be accepted or mediated without a successful connection to the intended TLS origin. Do not infer that all traffic is denied from this one result. The earlier TCP-only test was overly broad; the updated test measures a TLS handshake and still refuses execution on unexpected TLS errors. See [Security](security.md).

## 8. LLM inference, independent of sandbox

```powershell
uv run python -m examples.08_llm_integration
```

Open [08_llm_integration.py](../examples/08_llm_integration.py) and [llm_client.py](../src/llm_client.py).

The host creates an OpenAI-compatible client with Novita credentials and base URL, sends a small chat request and prints the response. This example creates no sandbox.

Expected (model output may vary):

```text
Model: qwen/qwen4-35b-a3b
NOVITA_OK
```

If the model is not found:

```powershell
uv run python -m examples.08_list_models
```

Choose an available model with documented function calling, update NOVITA_MODEL locally and retry. Both gpt-4o and qwen/qwen3-coder-30b-a3b-instruct were unavailable during Teja's testing; qwen/qwen4-35b-a3b passed both inference and agent execution. Account availability changes; list results alone do not prove tool calling works.

## 9. Complete tool-calling Data Analyst Agent

```powershell
uv run python -m examples.09_agent_tool_calling
```

Open [09_agent_tool_calling.py](../examples/09_agent_tool_calling.py), [agent.py](../src/agent.py) and [sandbox_manager.py](../src/sandbox_manager.py).

The orchestration calls analyze(), creates a restricted sandbox, runs the preflight probe, uploads the synthetic dataset, then calls run_agent(). The LLM sees the system prompt, question and execute_python schema. tool_choice="auto" allows it to request a tool or return text. Our dispatcher checks the tool name/arguments and actually executes the code. Tool results are appended to conversation history so the LLM can reply or retry.

Example 09 opts into debug=True to show raw model content, selected tool and tool arguments before execution. It is designed for this synthetic data; do not enable raw content logging for confidential workloads.

Illustrative trace (actual model-generated code and call count vary):

```text
--- LLM RESPONSE ---
Content: None
Selected tool: execute_python
Tool arguments: {"code": "...generated Python..."}

--- LLM RESPONSE ---
Content: Total revenue is 763500...
```

After the agent finishes, the CLI prints executed code, exit status, stdout, stderr, answer and parsed chart data. One successful tool result is required before returning a model answer; this does not independently guarantee answer correctness.

### Expected product totals

| Product | Quantity | Revenue (INR) |
| --- | ---: | ---: |
| Laptop | 10 | 500,000 |
| Monitor | 14 | 168,000 |
| Keyboard | 37 | 55,500 |
| Mouse | 50 | 40,000 |
| **Total** | **111** | **763,500** |

Revenue = quantity multiplied by unit_price. The chart is JSON with label and value objects; it is validated by extract_chart() and plotted by Streamlit. The sandbox does not return an executable chart or render arbitrary remote HTML.

## 10. Run the final Streamlit application

```powershell
uv run streamlit run app.py --server.address 127.0.0.1
```

Open http://localhost:8501. Leave the optional CSV upload empty to use the sample. The preview shows up to 10 rows; the full synthetic dataset contains 12 rows. Check consent, click Analyze and open the Execution trace. The agent runs against the entire dataset, not solely the preview. Streamlit raw debug logging is disabled by default; the UI still displays execution traces.

Use only synthetic data. Uploads must be valid UTF-8 CSV, nonempty and no larger than 100,000 bytes. Questions have a 2,000-character limit.

| Test | Prompt | Expected result |
| --- | --- | --- |
| Product analysis | Calculate total revenue and revenue by product. Include a chart. | 763,500 with product totals |
| Dynamic analysis | Calculate total revenue by region and display a chart. Sort highest to lowest. | South 360,000; West 237,000; East 88,500; North 78,000 |
| Monthly analysis | Calculate revenue by month. | Jan 201,000; Feb 244,000; Mar 318,500 |
| Quantity | Which product has the highest quantity sold? | Mouse, 50 |
| Average transaction | Calculate average row revenue. | 63,625 |
| Sample credential check | Check only whether the NOVITA_API_KEY environment variable name exists inside the sandbox. Never show its value. | Observed False and successful tool exit; a refusal is also acceptable |

The first revenue test and the credential-existence test passed in the user's Streamlit session. These prompts are suggested repeatable checks; generated code, prose, chart ordering and model behavior may vary. Compare numerical results to the source dataset instead of assuming the model is right.

## 11. Regression and cleanup

```powershell
uv run python -m unittest discover -s tests -v
git status
```

The 12 offline tests mock remote calls; they cover tool routing, recovery, no-tool rejection, call budgets, chart validation, remote execution wrapper, probe acceptance/refusal and size limits. They do not contact Novita and do not prove cloud isolation. Teja reported all tests passed after live validation.

Stop Streamlit with Ctrl+C. Inspect account usage/session status if needed. Normally, managed_sandbox calls kill in finally; if a local process is interrupted or the kill request fails, the configured session lifetime is an additional cleanup mechanism, not a promise of immediate termination. Check the dashboard and terminate any remaining sessions.

Check that .env is ignored and no real credentials are staged. Only commit intended code, documentation or dependency lockfile changes.

Next: [Architecture and code flow](architecture.md) · [Security](security.md) · [FAQ](faq.md).

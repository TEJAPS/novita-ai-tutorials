# FAQs and troubleshooting

## Novita, AI infrastructure and model inference

### What is Novita AI? Is it a model developer, model host or sandbox provider?

Novita provides AI infrastructure services including managed model APIs, agent sandboxes and dedicated model-serving capacity. It offers access to models developed by other companies, including Qwen, DeepSeek, Kimi and GLM families. Not every model is available; catalog entries can be Novita-hosted or third-party offerings. Our verified model ID is qwen/qwen4-35b-a3b.

### Who made Qwen and who hosts it?

Alibaba develops Qwen. Our app accesses Qwen4 through Novita's hosted inference endpoint; no weights are downloaded locally. We do not claim knowledge of its physical server location or internal serving stack.

### What is AI infrastructure?

The hardware, runtime, serving, networking, storage, security, scaling and operations that enable AI workloads. Model hosting is one component; agent execution environments are another.

### What is inference? Is it just calling an API?

Inference is computation using an already-trained model to produce a prediction or generated output. An API request is a way to access remote inference. An Ollama model on a laptop also performs inference, without requiring a cloud model API. Training updates model weights; our tutorial performs inference, not training.

### Why use the OpenAI SDK rather than an OpenAI model?

The SDK implements the API interface. We supply Novita's base URL, key and model ID. OpenAI compatibility does not imply OpenAI's proprietary models are available or that every optional parameter works on every model.

### Why Qwen4?

It appeared in Teja's live list of available IDs and passed chat inference and function-calling tests. It is a tool-capable model suited to a small demo. Availability, behavior and prices may change. It is not asserted to be the best model across all tasks.

## Agents, tools and sandboxes

### What agent did we build?

A custom Python tool-calling Data Analyst Agent, with no LangChain, LangGraph, CrewAI or AutoGen dependency. The local system prompt, message history, tool registry, dispatcher, retry loop and limits are implemented in src/agent.py.

### Is every LLM application an agent?

There is no universal boundary, but our agent has an iterative action/observation loop: it can request an execution tool, observe results, correct failures and respond. A single prompt-to-text call is a simpler inference application.

### What is an agent sandbox? Must the agent itself run inside it?

An isolated runtime for agent actions or an entire agent workload. Our agent lives outside it and offloads Python execution. A different architecture could place all agent logic in a sandbox, with explicitly authorized model access.

### Where does the LLM decide which tool to call?

At the remote inference call in run_agent(): client.chat.completions.create(..., tools=TOOLS, tool_choice="auto"). It returns a structured tool request. The host reads message.tool_calls, validates the selected name and parses arguments. The LLM does not run the actual code.

### How many tools are exposed?

One: execute_python. Internally we use more SDK operations like files.write(), commands.run() and kill(). These are not independently registered tools. The model decides whether/when to request the one tool and what code to pass. Additional tools would require both a schema and a corresponding validated dispatcher.

### How does the model know the result?

The agent appends a tool message with tool_call_id and serialized exit_code/stdout/stderr. The next inference request includes that message. It can respond, repair code or request another execution, subject to the bounds.

### How do we see the tool selection?

Run example 09. It passes debug=True and prints content, selected tool and arguments before execution. Streamlit leaves debug mode off, but provides execution traces in its UI. Never log raw arguments from confidential workloads.

### Why not use local exec(), Docker or a VM?

Local exec() runs with the application's permissions. A container or VM can provide an execution boundary if properly configured and operated. Managed sandboxes reduce the need to provision hosts and implement lifecycle and execution APIs. None removes the need for explicit security policies, quotas and testing.

### Why Novita rather than E2B, Daytona, Modal or Vercel?

For this tutorial, Novita offers both hosted model access and a managed execution service, which reduces integration overhead and supports the isolation controls demonstrated. Other services are valid options:

| Provider | Example focus / capability |
| --- | --- |
| [E2B](https://docs.e2b.dev/) | Code interpreter, structured results, agent execution |
| [Daytona](https://www.daytona.io/docs/) | Isolated development environments and Git/process operations |
| [Modal](https://modal.com/docs/guide/sandboxes) | Programmable compute and isolated untrusted code |
| [Vercel Sandbox](https://vercel.com/docs/sandbox) | Managed isolated Linux environments and developer tooling |

Evaluate actual workloads: cold-start latency, end-to-end time, isolation design, egress, credentials, quotas, concurrency, persistence, regions, reliability, developer experience and total cost per task. We have not benchmarked these platforms and do not claim Novita is universally fastest, cheapest or most secure.

## Networking and security

### If outbound traffic is denied, who calls Qwen?

The local application directly calls Novita's model API. It also uses the authenticated sandbox SDK to transfer data, commands and results. The firewall setting applies to arbitrary sandbox workload traffic, not host internet access. No direct connection from generated Python to Qwen is required.

### What does deny_out=["0.0.0.0/0"] mean?

An IPv4 CIDR covering all IPv4 destinations, used here to request deny-all outbound policy with no explicit allowed exceptions. It is not deny-none. allow_public_traffic=False concerns access to exposed sandbox services, not outbound network policy. See [network guide](https://docs.novita.ai/guides/sandbox-internet-access).

### How could TCP connected be True while TLS reachable is False?

A TCP handshake can be mediated without reaching a valid TLS origin. The TLS probe tests a sampled public destination; it is not a comprehensive egress test. A passing result does not establish the blocking mechanism. The model app refuses unexpected TLS errors rather than falling back to unrestricted execution.

### Is the API key inside the sandbox?

We do not deliberately forward it as a sandbox env var. Example 07 checks for a nonempty key and the Streamlit demo checked name existence; both returned False. This verifies only the tested variable/process. Keep real keys on the host and out of uploaded files, prompts, logs and recordings.

### Does isolation prevent all information leaks?

No. The application explicitly reads execution results and includes them in external model requests. It also displays tool traces. This is a legitimate communication path and could leak sensitive data if misused. Use synthetic data for this tutorial.

### Is this enterprise-ready?

No. It is an independent teaching example. See [security details and production considerations](security.md). It is neither a provider audit nor a comprehensive attack-resistance claim.

## Setup and execution troubleshooting

### Cursor cannot find the interpreter

Run uv sync in the tutorial directory. Select .venv/Scripts/python.exe on Windows (or .venv/bin/python on Unix), not the global interpreter. Check with uv run python -c "import sys; print(sys.executable)". See [setup](../../docs/getting-started.md).

### I have Python 3.14 installed. Do I need to uninstall it?

No. uv manages the project's pinned Python 3.12 separately. Run uv python install 3.12, uv python pin 3.12 and uv sync. The sandbox's Python version can be different from the host.

### What is python-dotenv? Do I need to run it?

It is a library for reading .env into the current process environment. uv sync installs it; load_dotenv() loads the file. Edit the correct project .env, and ensure an old environment variable is not taking precedence. Never print or paste the key.

### API authentication/configuration failed

Check local .env location, account key status, usage quota and connectivity. Do not expose the key. Validate using the basic sandbox exercise and then the standalone LLM exercise; the two services are distinct. Review the current SDK access documentation; use the locked supported SDK.

### Example 07: RuntimeError: Sandbox security probe failed; refusing generated code

Do not disable the security gate. Pull current code, sync, run only example 07 to inspect its booleans, and check the documented network settings and SDK version. If any credential presence or reachable/inconclusive TLS result is reported, stop generated execution. Contact the provider if the verified configuration does not behave as documented.

### Example 08: 404 MODEL_NOT_FOUND

This happened for gpt-4o and the first replacement Qwen3 Coder in our development. The response means the API could not resolve the requested model for that request; it does not mean Python or Streamlit needs reinstalling.

```powershell
uv run python -m examples.08_list_models
```

Set NOVITA_MODEL to a current tool-capable model from the results, then retry Example 08 and 09. The verified model was qwen/qwen4-35b-a3b. The catalog can change.

### Example 09: no tool calls, empty answer or budget exhausted

Run Example 08 first, verify function calling support, inspect Example 09 debug output and use the bundled question and data. The code asks for execution again when a model answers without a successful tool execution; stops at configured budgets. Don't assume an empty answer signifies a sandbox failure. Do not remove call limits as a default workaround.

### A generated script fails

Inspect the execution trace, stdout, stderr and exit code. A nonzero exit may be a Python error or sandbox execution issue. The agent can request a repair within its budget. Example 06 demonstrates an intentional failure and timeout. Do not run generated code on your laptop to bypass an error.

### Streamlit Analyze is disabled

Provide a nonempty question and select the synthetic-data consent checkbox. If the preview fails, use the default sample CSV or a valid UTF-8 synthetic CSV within the byte limit. If inputs change after analysis, rerun. Inspect the terminal for setup issues without exposing credentials. The app's user-facing error deliberately omits raw infrastructure exception text.

### Why are my generated results different?

Tool-call counts, code, prose and ordering are model-dependent. Verify calculations independently using the synthetic CSV and expected outputs in the [walkthrough](walkthrough.md).

### How do I stop the application and avoid unnecessary cost?

Stop the local Streamlit server with Ctrl+C, check sandbox sessions and terminate unexpected leftovers. The program attempts cleanup using finally, with finite session lifetime as an additional safety mechanism. Inference tokens and sandbox runtime resources have separate billing; verify live pricing and account quotas before repeated runs.

### How do I run regression tests?

```powershell
uv run python -m unittest discover -s tests -v
```

There are 12 mock-based tests at the documented revision. Live validation is separate; mock tests cannot prove network isolation or actual LLM availability.

## References

- [Novita AI platform](https://novita.ai/)
- [Novita Model APIs](https://novita.ai/models)
- [Novita Qwen model page](https://novita.ai/models/model-detail/qwen-qwen4-35b-a3b)
- [Agent Sandbox](https://novita.ai/agent-sandbox)
- [SDK installation](https://docs.novita.ai/guides/sandbox-installation)
- [Sandbox creation](https://docs.novita.ai/guides/sandbox-create)
- [Sandbox network policies](https://docs.novita.ai/guides/sandbox-internet-access)
- [Access authentication update](https://docs.novita.ai/changelog/22-12-26)
- [uv documentation](https://docs.astral.sh/uv/)

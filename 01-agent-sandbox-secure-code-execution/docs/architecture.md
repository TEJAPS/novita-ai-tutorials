# Architecture and code flow

## 1. Novita's role

Novita AI is an AI infrastructure provider offering managed model APIs, sandbox execution and dedicated model serving. Its model catalog includes models from different developers and may include both Novita-hosted and third-party offerings. It does not host every model. Qwen is developed by Alibaba; our application consumes its Novita API endpoint. We implement the data analyst, tool definition and orchestration; Novita supplies the managed inference and execution infrastructure.

AI infrastructure encompasses hardware and runtime software, networking, storage, model serving, scheduling, scaling and security controls. Model hosting makes a model operational and accessible. Inference is running a trained model to compute output; sending an API request is how our program asks for inference, not itself the model computation.

```mermaid
flowchart TD
  APP[AI apps and agents] --> API[Model APIs and sandbox services]
  API --> R[Serving engines and execution runtimes]
  R --> M[Scheduling networking storage monitoring]
  M --> H[CPU GPU memory and storage]
```

This is a conceptual architecture, not a claim about Novita's proprietary internal stack. Training updates weights; inference normally uses already-trained weights. Local inference (e.g. Ollama), self-hosted inference and managed inference APIs are alternative deployment patterns.

## 2. Three execution environments

```mermaid
flowchart LR
  U[User] --> UI
  subgraph HOST[Local Windows laptop]
    UI[Streamlit app.py] --> A[Custom Python agent]
    K[Local .env and credentials] --> A
    A --> LC[OpenAI SDK client]
    A --> SC[Novita Sandbox SDK]
  end
  subgraph INFERENCE[Remote Novita inference]
    L[Qwen4 35B A3B]
  end
  subgraph SANDBOX[Remote short-lived Linux sandbox]
    P[Generated Python process]
    F[Synthetic CSV and temporary files]
    P --> F
  end
  LC <-->|HTTPS prompt and response| L
  SC <-->|Authenticated file and command channel| P
  P -.-> X[Public egress restricted]
```

The local agent calls both remote services independently. No direct Qwen-to-sandbox or sandbox-to-Qwen connection exists in our code. Python runs remotely, but the SDK clients, agent loop and Streamlit run on the laptop.

The key is loaded in the application host and used to authenticate the service requests. It is not deliberately passed into the generated execution environment. The restricted sandbox does not control the host's internet access; the authenticated management channel can return stdout even while generated code has outbound restrictions.

## 3. Agent outside vs inside sandbox

```mermaid
flowchart LR
  subgraph A[Our design - agent outside]
    A1[Local agent] <-->|Model API| A2[Remote LLM]
    A1 <-->|SDK| A3[Sandbox: code only]
  end
  subgraph B[Alternative - agent inside]
    B1[Host UI] --> B2[Sandbox: agent and tools]
    B2 <-->|Authorized model access| B3[Remote LLM]
  end
```

A sandbox can run an entire agent or just part of its actions. Our design is the first approach, giving the local app control of credentials, execution dispatch and message routing. If the entire agent ran inside a sandbox, it would need a deliberately authorized path to its model API or a host-side proxy.

## 4. End-to-end sequence

```mermaid
sequenceDiagram
  participant U as User
  participant A as Local Python Agent
  participant S as Novita Agent Sandbox
  participant L as Novita LLM API
  U->>A: Submit question and synthetic data
  A->>S: Create restricted sandbox
  A->>S: Run sample security check
  S-->>A: Credential and TLS diagnostics
  A->>S: Upload CSV if checks pass
  loop At most five model rounds and four tool calls
    A->>L: System prompt, messages and tool schema
    L-->>A: Text or structured tool call
    opt Tool requested within budget
      A->>A: Validate name and JSON arguments
      A->>S: Write script and run bounded Python
      S-->>A: Exit code, stdout, stderr
      A->>A: Record trace and parse chart JSON
      Note over A,L: Tool results supplied in next model request
    end
  end
  A->>S: Terminate in finally
  A-->>U: Answer, chart and execution trace
```

If the preflight fails, generated code is refused and the context manager attempts termination. The model never grants execution authority by itself: it requests a tool; the host decides whether to execute it.

## 5. Code-level mapping

| Source | What happens locally | What happens remotely |
| --- | --- | --- |
| src/config.py | load_config() loads .env and model ID | None |
| src/llm_client.py | make_client() constructs OpenAI SDK with base URL https://api.novita.ai/openai/v1 | API serves model inference |
| src/sandbox_manager.py | managed_sandbox(), upload_csv(), execute_python(), verify_sample_security() use the SDK | Sandbox creation, files, Python commands, TLS probe |
| src/agent.py | analyze(), run_agent(), extract_chart() drive orchestration and validation | Qwen inference and sandbox tool executions initiated by host |
| app.py | Accept data/question, preview, consent, show result | Calls the above services |

Source links: [agent.py](../src/agent.py) · [sandbox_manager.py](../src/sandbox_manager.py) · [llm_client.py](../src/llm_client.py) · [app.py](../app.py).

## 6. Where does the LLM decide which tool to use?

SYSTEM defines the role and task boundaries. TOOLS exposes only metadata: the execute_python name, description and JSON schema containing one required string field, code. The Python implementation stays on the application host.

```python
response = client.chat.completions.create(
    model=model, messages=messages, tools=TOOLS,
    tool_choice="auto", max_tokens=1500,
)
message = response.choices[0].message
calls = message.tool_calls or []
```

This remote inference request is the point at which Qwen decides whether to request an available tool or produce text. There is only one registered tool here; the decision is when/whether to call it and what arguments to generate. It is not choosing among multiple implemented tools.

Illustrative returned tool call, not a captured trace:

```json
{
  "role": "assistant",
  "content": null,
  "tool_calls": [{
    "id": "call_example",
    "type": "function",
    "function": {
      "name": "execute_python",
      "arguments": "{\"code\":\"print(42)\"}"
    }
  }]
}
```

The arguments property is a JSON-encoded string. Our local dispatcher parses it, refuses unknown tools and unexpected fields, and calls execute_python(sandbox, code). The LLM does not call Python or the SDK directly.

```python
if call.function.name != "execute_python":
    raise ValueError("Unknown tool.")
args = json.loads(call.function.arguments)
if not isinstance(args, dict) or set(args) != {"code"}:
    raise ValueError("Invalid tool arguments.")
code = args["code"]
result = execute_python(sandbox, code).as_dict()
```

The actual code additionally catches errors, tracks call budgets and collects traces.

```python
messages.append({
    "role": "tool",
    "tool_call_id": call.id,
    "content": json.dumps(result),
})
```

The next model request includes the assistant's tool-call message and its paired tool result. Qwen can then request repaired code or respond with an answer.

```mermaid
flowchart TD
  A[Start after preflight and CSV upload] --> B[Request LLM inference]
  B --> C{Tool calls returned?}
  C -->|Yes| D{Within call budget?}
  D -->|Yes| E[Validate and dispatch remotely]
  E --> F[Record execution and append tool result]
  F --> B
  D -->|No| H[Return budget exhausted]
  C -->|No| G{Any successful execution?}
  G -->|Yes| I[Return final LLM answer]
  G -->|No| J[Request execution before answering]
  J --> B
  B -.-> H
```

The dashed exit represents the maximum five inference rounds. The maximum four tool calls are separate. The loop records whether any earlier tool call succeeded; it does not independently validate every claim or guarantee that the latest proposed computation succeeded.

Adding more agent tools would require new tool schemas, application-side implementations and explicit dispatch validation, not just a new prompt.

## 7. Data flow and chart

The app sends selected synthetic CSV bytes to the sandbox, not the whole local filesystem. The system prompt includes the remote file path and task instructions. Generated code reads the CSV and outputs evidence. The host sends stdout/stderr-derived tool results to the LLM. Consequently, sandbox egress restrictions do not prevent data transfer through the host-mediated model result channel.

The agent asks for an optional single CHART_JSON line with a JSON list of label/value objects. extract_chart validates the list and numeric values and returns structured data; Streamlit renders the bar chart locally. No arbitrary remote HTML is rendered for the chart.

## 8. Tool-call debugging

Example 09 calls analyze(..., debug=True), forwarding the flag to run_agent. Immediately after the LLM responds, the code prints:

- LLM response content (may be None for a tool call).
- Selected tool name.
- JSON arguments (including generated Python).
- Subsequent CLI execution traces and final answer.

The final app uses debug=False by default. Raw debug output may include user content and must not be enabled for sensitive workloads.

## 9. Costs and responsibility

LLM model usage and sandbox compute usage are separate. Inspect current account rates, quotas and spend. The agent owns its orchestration, inputs and outputs, policy validation, error handling and lifecycle management; managed infrastructure does not remove application responsibility.

See [Novita's model catalog](https://novita.ai/models), [Agent Sandbox](https://novita.ai/agent-sandbox), [Qwen model page](https://novita.ai/models/model-detail/qwen-qwen4-35b-a3b) and [security scope](security.md).

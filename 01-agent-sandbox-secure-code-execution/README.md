# 01 — Building an AI Agent with Novita Agent Sandbox for Secure Code Execution

Build a custom Python Data Analyst Agent. It uses a Novita-hosted Qwen model to generate Python and a Novita Agent Sandbox to execute that code remotely against fictional sales data. Streamlit brings the application together.

**Validation:** Teja successfully ran examples 01–09, the Streamlit revenue and environment-variable checks, and reported all offline tests passed on 23 Dec 2026. This is a local educational demonstration, not a security certification or production-ready multi-tenant application.

## Learning path

| Document | Contents |
| --- | --- |
| [Step-by-step implementation and execution](docs/walkthrough.md) | Setup, all examples, expected outputs, UI and regression tests |
| [Architecture and code flow](docs/architecture.md) | Execution locations, diagrams, model inference, tool selection and data flow |
| [Security and limitations](docs/security.md) | Filesystem isolation, credentials, network policies, sample probes, resource limits |
| [FAQs and troubleshooting](docs/faq.md) | Novita's role, sandbox alternatives, LLM vs agent, setup and live errors |
| [Shared setup](../docs/getting-started.md) | Windows, Cursor, uv, Python 3.12 and .env |

## Quick start

Run inside this directory; see the shared setup guide for first-time installation and creating .env. Never overwrite an existing key.

```powershell
uv sync
uv run python -m unittest discover -s tests -v
uv run python -m examples.01_basic_sandbox
uv run python -m examples.02_local_vs_remote
uv run python -m examples.03_sandbox_lifecycle
uv run python -m examples.04_file_operations
uv run python -m examples.05_code_execution
uv run python -m examples.06_error_handling
uv run python -m examples.07_security_demo
uv run python -m examples.08_llm_integration
uv run python -m examples.09_agent_tool_calling
uv run streamlit run app.py --server.address 127.0.0.1
```

Open http://localhost:8501. Use the bundled synthetic CSV and check the consent box before clicking Analyze. The expected total revenue is INR 763,500.

If the default model is unavailable, list models using `uv run python -m examples.08_list_models` and update NOVITA_MODEL in .env to an available tool-capable model. Running live examples may incur usage charges.

## Architecture at a glance

```mermaid
flowchart TD
  U[User] --> A[Streamlit and Python agent on local machine]
  A <-->|HTTPS model API| L[Novita-hosted Qwen LLM]
  A <-->|Authenticated Sandbox SDK| S[Novita Agent Sandbox]
  S --> P[Generated Python and synthetic CSV]
  S -.-> N[Public egress restricted]
```

The laptop orchestrates; the LLM generates and interprets; the sandbox executes. Neither the LLM model nor the generated code runs on the laptop. Streamlit, the tool dispatcher and the SDK clients do run locally. The sandbox does not call the LLM directly.

## Code map

| File | Responsibility |
| --- | --- |
| app.py | Streamlit, local preview, consent, question, results and traces |
| src/config.py | Credentials and model selection |
| src/llm_client.py | OpenAI-compatible Novita inference client |
| src/sandbox_manager.py | Sandbox lifecycle, file transfer, sample security probe and bounded remote execution |
| src/agent.py | System prompt, tool schema, dispatch loop and chart extraction |
| examples/ | Independent numbered learning exercises |
| data/sales.csv | 12 synthetic sales records |
| tests/test_agent.py | 12 offline mock-based tests |
| pyproject.toml / uv.lock | Dependencies and resolved versions |

## Scope and security

Examples 01–04 execute fixed tutorial code and do not request full outbound restrictions; examples 05–07 and the final agent use the restricted configuration. Use only the fictional dataset or other synthetic data. Do not put secrets in a sandbox. The preflight probe checks one credential variable and one public TLS destination; it is not exhaustive. The model may receive tool results, so network egress restrictions are not a complete data-loss prevention solution. See [security and limitations](docs/security.md).

## Official resources

- [Novita AI](https://novita.ai/)
- [Agent Sandbox](https://novita.ai/agent-sandbox)
- [SDK installation](https://docs.novita.ai/guides/sandbox-installation)
- [Create Sandbox](https://docs.novita.ai/guides/sandbox-create)
- [Access authentication update](https://docs.novita.ai/changelog/22-12-26)
- [Sandbox internet access](https://docs.novita.ai/guides/sandbox-internet-access)
- [LLM API overview](https://docs.novita.ai/api-reference/api-reference-overview)
- [Qwen4 35B A3B model](https://novita.ai/models/model-detail/qwen-qwen4-35b-a3b)

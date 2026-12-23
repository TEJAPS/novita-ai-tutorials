# Security controls, observations and limitations

This is a teaching implementation using synthetic data. It is not a penetration test, compliance assessment or production security guarantee. Treat generated code, input CSV values and tool output as untrusted.

## 1. Threat model

Executing LLM-generated Python directly in the application process can expose accessible files, environment variables, network connections and system resources. We reduce the blast radius by executing code in an isolated short-lived remote environment and explicitly uploading only the selected dataset.

```mermaid
flowchart LR
  subgraph HOST[Application host]
    K[API key in local config]
    A[Tool dispatcher]
    K --> A
  end
  subgraph REMOTE[Restricted sandbox]
    P[Untrusted generated Python]
    F[Synthetic data]
    P --> F
  end
  A <-->|SDK file operations and results| P
  P -.-> N[Public network restricted]
  A <-->|Host-mediated tool results| L[Hosted LLM]
```

The host is a trusted orchestrator in this demo. The sandbox process is not trusted. The provider-managed boundary and host-mediated result path must both be considered.

### Direct local execution vs. remote sandbox execution

```mermaid
flowchart TB
  L[LLM-generated Python] --> A[Application host]
  L --> B[Application host]
  subgraph LOCAL[Direct local execution - without a separate boundary]
    A --> E[Execute code in host process]
    E --> F[Accessible local files and credentials]
    E --> G[Host network and resources]
  end
  subgraph REMOTE[Remote sandbox execution - our approach]
    B -->|Authenticated SDK| S[Isolated Novita sandbox]
    B -->|Explicit upload| C[Synthetic CSV copy]
    S --> P[Execute generated Python remotely]
    C --> P
    P --> R[Bounded output and execution status]
    P -.-> N[Public network restricted]
    R -->|SDK result| B
    K[Local API key] --> B
  end
  classDef risky fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d
  classDef isolated fill:#dcfce7,stroke:#15803d,color:#14532d
  class E,F,G risky
  class S,P,C,R,N isolated
```

In direct local execution, code inherits the process's permissions. In our approach, the application keeps its credential on the host and explicitly copies synthetic data into the remote environment. The sandbox is configured to restrict public network access, and the SDK returns results through the host. Isolation reduces exposure but does not guarantee complete protection; the result channel remains a possible data transfer path.

## 2. Configured restrictions

See [sandbox_manager.py](../src/sandbox_manager.py). The agent uses managed_sandbox(lifetime=300, offline=True); a simplified illustration of its creation options:

```python
sandbox = Sandbox.create(
    timeout=300,
    allow_internet_access=False,
    network={
        "allow_public_traffic": False,
        "deny_out": ["0.0.0.0/0"],
    },
)
```

| Option | Intended effect |
| --- | --- |
| timeout=300 | Session lifetime in seconds for the full agent |
| allow_internet_access=False | Request disabled sandbox internet access |
| deny_out=["0.0.0.0/0"] | Explicit deny of the IPv4 address range; no allowlist exceptions in this demo |
| allow_public_traffic=False | Disable unauthorized/anonymous access to exposed sandbox services; not the outbound firewall |
| SDK-authenticated management | Host can still write files, invoke commands and receive results |

The deny-all CIDR is IPv4, not a claim that every protocol/address family or possible transfer channel is blocked. The network policy applies inside the sandbox; laptop-to-LLM requests still work. The provider's [network documentation](https://docs.novita.ai/guides/sandbox-internet-access) explains allow/deny rules. Its [authentication update](https://docs.novita.ai/changelog/22-12-26) specifies SDK 2.1.7 or later and explains authenticated system-channel access. Do not downgrade or silently remove security options to work around errors.

Examples 01 and 02 set a 120-second timeout and public traffic restriction but not outbound restrictions. 03 and 04 use offline=False for fixed code. 05–07 request offline=True; 07 and the full agent run the sample preflight. Do not confuse the earlier fixed-code lessons with a hardened generated-code execution policy.

## 3. Sample tests and their meaning

| Observation | Interpretation | Not proven |
| --- | --- | --- |
| Local marker True; remote marker False | Local temporary marker not found at tested remote path | Every local or host resource is inaccessible |
| NOVITA_API_KEY not present/nonempty in tested process | The selected local credential is not observed inside that process | No other credentials, files or secrets exist |
| sample_tcp_connected=True, sample_egress_reachable=False | TCP establishment was observed but certificate-valid TLS handshake did not complete to sampled public origin | All outbound traffic is blocked |
| ZeroDivisionError captured | Remote runtime error surfaced | All execution failures are handled |
| Timeout exit 124 then recovery | Foreground command timed out in this test; later command completed | All descendants or all resource exhaustion are contained |

The verify_sample_security() function checks bool(os.getenv("NOVITA_API_KEY")), attempts a certificate-validated TLS handshake to example.com and reports TCP establishment separately. It treats unexpected TLS/certificate errors as unsafe/inconclusive; refuses if the key is present, the probe is reachable, its execution fails, or result shape is invalid. An EOF, timeout, DNS/refusal/reset error is interpreted as unavailable for this sample, not definitive proof of the firewall. The Streamlit credential prompt separately tested whether the variable name exists; observed False (exit 0).

The original 07 test failed when a TCP-only check reported reachable. The corrected policy uses explicit outbound deny and a TLS-level diagnostic. Do not claim a successful TCP connection demonstrates Internet data transfer, and do not bypass a failing probe.

## 4. Application-side limits

| Control | Actual limit |
| --- | --- |
| CSV input | 100,000 bytes, nonempty; UTF-8-sig decoded |
| Question | 1–2,000 characters |
| Code string | 1–12,000 characters |
| Agent LLM rounds | 5 |
| Agent tool requests | 4 |
| Per-inference output | max_tokens=1500 |
| LLM client timeout | 30 seconds; max_retries=0 |
| Foreground generated command | 12 seconds with timeout -k 2s |
| SDK command timeout | 25 seconds |
| Returned stdout/stderr | Up to 8,000 characters each, with remote head -c byte cap |
| Remote regular-file output | ulimit -f 64 in the wrapper; units are shell-dependent |
| Sandbox lifetime | 180 seconds by manager default; 300 seconds for the full agent |
| Cleanup | finally calls sandbox.kill() |
| Chart | 1–30 rows, exact label/value fields, label 1–80 chars, finite numeric magnitude <= 1e15 |

Generated Python is written to a UUID-named remote file and invoked through a fixed command wrapper with shlex-quoted internal paths. No generated code is passed to local exec()/eval(). Python -I is interpreter isolation mode (e.g. user site and environment-path behavior), not an OS security sandbox. The wall-time/regular-file limits are partial controls, not complete quotas for all child processes, memory, disk, network or CPU behavior.

## 5. What the implementation does not guarantee

- A system prompt instructs the model not to access other resources; it is not an enforceable security policy or a Python language allowlist. Arbitrary Python executes inside the permitted sandbox boundary.
- The model can misunderstand or ignore instructions, and tool output may contain misleading data. Successful execution does not prove that the final answer is correct.
- A sample TLS probe is not a comprehensive egress audit, and an environment-variable check is not a secret scan.
- The model receives tool results through the host even when arbitrary outbound networking is denied. Never put confidential input or credentials in a tool result.
- The Streamlit application has no production multi-tenant authentication or authorization. Bind locally to 127.0.0.1 as documented.
- Debug logs and traces can expose generated content and data. Example 09 is demo-only; do not enable raw logs on sensitive workloads.
- Provider isolation depends on service behavior and configuration; this project does not validate hypervisor internals, tenant separation, compliance, data retention or resistance to sandbox escape.
- Cleanup is attempted in finally, not guaranteed after process crashes or failed network calls. Use finite sessions and check account resources.

## 6. Before production

Define a threat model and data classification, implement identity and per-user authorization, use short-lived scoped credentials, redact and limit tool outputs, establish explicit network policy and resource quotas, review provider security/data residency/retention requirements, measure and monitor failures and cost, and test across representative attack and failure cases with authorized procedures. Consider independent security review. This repository deliberately stays a local teaching example, not a production service.

Next: [FAQ and troubleshooting](faq.md).

"""Offline unit tests. No Novita account and no generated local execution."""
import json
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

from src.agent import run_agent, extract_chart
from src.sandbox_manager import execute_python, Execution, upload_csv, verify_sample_security


def response(content=None, calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=calls))])


def call(code, name="execute_python"):
    return NS(id="call-1", function=NS(name=name, arguments=json.dumps({"code": code})))


class AgentTests(unittest.TestCase):
    def test_success_and_chart(self):
        client = Mock()
        client.chat.completions.create.side_effect = [
            response(calls=[call("print(42)")]), response(content="Total: 42"),
        ]
        output = '42\nCHART_JSON: [{"label":"A","value":42}]'
        with patch("src.agent.execute_python", return_value=Execution(0, output, "")) as tool:
            result = run_agent(client, "test-model", Mock(), "Calculate total")
        self.assertEqual(result.answer, "Total: 42")
        self.assertEqual(result.chart, [{"label": "A", "value": 42}])
        tool.assert_called_once()
        messages = client.chat.completions.create.call_args.kwargs["messages"]
        self.assertEqual(messages[-1]["role"], "tool")

    def test_error_then_recovery(self):
        client = Mock()
        client.chat.completions.create.side_effect = [
            response(calls=[call("print(1/0)")]),
            response(calls=[call("print(2)")]),
            response(content="2"),
        ]
        with patch("src.agent.execute_python", side_effect=[
            Execution(1, "", "ZeroDivisionError"), Execution(0, "2", ""),
        ]):
            result = run_agent(client, "test-model", Mock(), "Calculate")
        self.assertEqual([x["exit_code"] for x in result.traces], [1, 0])

    def test_reject_final_without_tool(self):
        client = Mock()
        client.chat.completions.create.return_value = response(content="Unsupported claim")
        result = run_agent(client, "test-model", Mock(), "Calculate")
        self.assertIn("budget exhausted", result.answer)
        self.assertEqual(client.chat.completions.create.call_count, 5)

    def test_tool_budget(self):
        client = Mock()
        client.chat.completions.create.return_value = response(calls=[call("print(1)")])
        with patch("src.agent.execute_python", return_value=Execution(0, "1", "")) as tool:
            result = run_agent(client, "test-model", Mock(), "Calculate")
        self.assertEqual(tool.call_count, 4)
        self.assertIn("budget exhausted", result.answer)

    def test_unknown_tool(self):
        client = Mock()
        client.chat.completions.create.side_effect = [
            response(calls=[call("print(1)", "shell")]),
            *[response(content="No.") for _ in range(4)],
        ]
        with patch("src.agent.execute_python") as tool:
            result = run_agent(client, "test-model", Mock(), "Calculate")
        tool.assert_not_called()
        self.assertEqual(result.traces[0]["exit_code"], -1)

    def test_chart_rejects_nonfinite(self):
        self.assertEqual(extract_chart('CHART_JSON: [{"label":"A","value":NaN}]'), [])
        self.assertEqual(extract_chart('CHART_JSON: {"label":"A","value":2}'), [])


class SandboxTests(unittest.TestCase):
    def test_remote_only(self):
        sandbox = Mock()
        sandbox.commands.run.return_value = NS(exit_code=0, stdout="0\n42\n---STDERR---\n", stderr="")
        result = execute_python(sandbox, "print(42)")
        self.assertEqual(result.stdout.strip(), "42")
        self.assertEqual(result.exit_code, 0)
        sandbox.files.write.assert_called_once()
        self.assertIn("timeout -k 2s", sandbox.commands.run.call_args.args[0])

    def test_security_gate_refuses_reachable_egress(self):
        with patch("src.sandbox_manager.execute_python",
                   return_value=Execution(0, '{"novita_key_present":false,"sample_tcp_connected":true,"sample_egress_reachable":true}', "")):
            with self.assertRaises(RuntimeError):
                verify_sample_security(Mock())

    def test_security_gate_accepts_blocked_tls_after_tcp(self):
        with patch("src.sandbox_manager.execute_python",
                   return_value=Execution(0, '{"novita_key_present":false,"sample_tcp_connected":true,"sample_egress_reachable":false}', "")):
            self.assertEqual(verify_sample_security(Mock())["novita_key_present"], False)

    def test_security_gate_refuses_present_key(self):
        with patch("src.sandbox_manager.execute_python",
                   return_value=Execution(0, '{"novita_key_present":true,"sample_tcp_connected":false,"sample_egress_reachable":false}', "")):
            with self.assertRaises(RuntimeError):
                verify_sample_security(Mock())

    def test_security_gate_refuses_missing_tcp_diagnostic(self):
        with patch("src.sandbox_manager.execute_python",
                   return_value=Execution(0, '{"novita_key_present":false,"sample_egress_reachable":false}', "")):
            with self.assertRaises(RuntimeError):
                verify_sample_security(Mock())

    def test_size_limits(self):
        sandbox = Mock()
        with self.assertRaises(ValueError):
            execute_python(sandbox, "x" * 12001)
        with self.assertRaises(ValueError):
            upload_csv(sandbox, b"x" * 100001)
        sandbox.files.write.assert_not_called()


if __name__ == "__main__":
    unittest.main()

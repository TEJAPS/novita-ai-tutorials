"""Run the full agent against the bundled synthetic sales CSV."""
from src.config import SAMPLE_CSV
from src.agent import analyze

result = analyze(
    SAMPLE_CSV.read_bytes(),
    "Calculate total revenue and revenue by product. Include a chart.",
    debug=True,
)
for i, trace in enumerate(result.traces, 1):
    print(f"\nTool call {i}:")
    print(trace["code"])
    print("Exit:", trace["exit_code"])
    print(trace["stdout"])
    print(trace["stderr"])
print("\nAnswer:\n", result.answer)
print("\nChart:", result.chart)

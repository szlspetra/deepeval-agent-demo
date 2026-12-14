import sys, os

sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

from deepeval.contextvars import get_current_golden
from deepeval.dataset import EvaluationDataset, Golden
from deepeval.metrics import TaskCompletionMetric, ToolCorrectnessMetric
from deepeval.test_case import ToolCall
from deepeval.tracing import observe, update_current_trace
from report_generator import generate_report_from_json, clean_json_reports
from deepeval.evaluate import DisplayConfig
from agent_instrumented import support_agent as _support_agent

# @observe have expected values and actual values
@observe(name="support_agent")
def support_agent(user_input: str) -> str:
    golden = get_current_golden()
    if golden:
        if golden.expected_tools:
            update_current_trace( expected_tools=golden.expected_tools )
        if golden.expected_output:
            update_current_trace( expected_output=golden.expected_output )

    return _support_agent( user_input )

# Metrics
task_completion = TaskCompletionMetric(threshold=0.7,model=os.getenv("GEMINI_MODEL_NAME"))
tool_correctness = ToolCorrectnessMetric()

# Evaluation Dataset
dataSet = EvaluationDataset(goldens= [
    Golden(
        name="TC01 - Check order status",
        input = "Where is my order ORD-1042?",
        expected_tools=[ToolCall(name="get_order_status")]),

    Golden(
        name="TC02 - Check refund policy",
        input = "What is refund policy for electronics?",
        expected_tools=[ToolCall(name="get_refund_policy")]
    )
])
if __name__ == "__main__":

    clean_json_reports("reports")

    for golden in dataSet.evals_iterator(
        metrics=[task_completion, tool_correctness],
            display_config=DisplayConfig(
                results_folder="reports",
                file_output_dir="reports",
                file_type="html",
                inspect_after_run=False
            )
    ):
        support_agent(golden.input)

    generate_report_from_json(
        results_folder="reports",
        report_name="TracingComponents"
    )
import os
import sys

from deepeval.evaluate import evaluate, DisplayConfig
from deepeval.metrics import TaskCompletionMetric
from deepeval.test_case import LLMTestCase
from agent_plain import support_agent
sys.path.insert( 0, os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) ) )

actual_output = support_agent("Where is my order ORD-1042?")

# Golden output is the expected output from the agent for the given input.
test_case = LLMTestCase(
    input = "Where is my order ORD-1042?",
    actual_output = actual_output
)

evaluate(test_cases = [test_case],
         metrics= [TaskCompletionMetric(
             threshold=0.7,
             model = os.getenv("GEMINI_MODEL_NAME")
         )],
        identifier = "Agent Evaluation - Task Completion",
        display_config = DisplayConfig(
            file_output_dir="reports",
            file_type="html"
        )
)
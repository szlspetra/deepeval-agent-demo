import json
from pathlib import Path
from datetime import datetime
from html import escape
from types import SimpleNamespace

import plotly.graph_objects as go


def generate_report(result, report_name):

    def safe(value):
        return escape(str(value)) if value is not None else "N/A"

    cases = result.test_results

    total = len(cases)
    passed = sum(case.success is True for case in cases)
    failed = sum(case.success is False for case in cases)
    other = total - passed - failed
    pass_rate = passed / total * 100 if total else 0

    names = []
    scores = []
    thresholds = []
    colors = []
    details = []

    for index, case in enumerate(cases):

        case_name = (
            getattr(case, "name", None)
            or f"Test case {index + 1}"
        )

        status = (
            "PASSED" if case.success is True
            else "FAILED" if case.success is False
            else "UNKNOWN"
        )

        color = (
            "green" if case.success is True
            else "red" if case.success is False
            else "gray"
        )

        metrics_html = ""

        for metric in case.metrics_data or []:

            names.append(f"{case_name} - {metric.name}")
            scores.append(metric.score)
            thresholds.append(metric.threshold)
            colors.append(
                "green" if metric.success else "red"
            )

            metrics_html += f"""
            <div class="metric">
                <h3>{safe(metric.name)}</h3>
                <p><b>Score:</b> {safe(metric.score)}</p>
                <p><b>Threshold:</b> {safe(metric.threshold)}</p>
                <p><b>Success:</b> {safe(metric.success)}</p>
                <p><b>Model:</b>
                    {safe(getattr(metric, "evaluation_model", None))}
                </p>
                <p><b>Reason:</b> {safe(metric.reason)}</p>
                <p><b>Error:</b>
                    {safe(getattr(metric, "error", None))}
                </p>
            </div>
            """

        details.append(f"""
        <details class="test-case" open>
            <summary>
                {safe(case_name)}
                <span style="color:{color}">
                    {status}
                </span>
            </summary>

            <h3>Input</h3>
            <pre>{safe(getattr(case, "input", None))}</pre>

            <h3>Actual output</h3>
            <pre>{safe(getattr(case, "actual_output", None))}</pre>

            <h3>Expected output</h3>
            <pre>{safe(getattr(case, "expected_output", None))}</pre>

            <h3>Expected tools</h3>
            <pre>{safe(getattr(case, "expected_tools", None))}</pre>

            <h3>Tools called</h3>
            <pre>{safe(getattr(case, "tools_called", None))}</pre>

            <h3>Retrieval context</h3>
            <pre>{safe(getattr(case, "retrieval_context", None))}</pre>

            <h3>Context</h3>
            <pre>{safe(getattr(case, "context", None))}</pre>

            <h2>Evaluation metrics</h2>
            {metrics_html}
        </details>
        """)

    # Passed / Failed chart
    pie = go.Figure(go.Pie(
        labels=["Passed", "Failed", "Unknown"],
        values=[passed, failed, other],
        hole=0.6,
        marker_colors=["#16a34a", "#dc2626", "#94a3b8"]
    ))

    pie.update_layout(
        title="Test results",
        template="plotly_white",
        height=350
    )

    # Metric scores chart
    bar = go.Figure()

    bar.add_trace(go.Bar(
        name="Score",
        x=names,
        y=scores,
        marker_color=colors
    ))

    bar.add_trace(go.Bar(
        name="Threshold",
        x=names,
        y=thresholds
    ))

    bar.update_layout(
        title="Metric scores",
        barmode="group",
        template="plotly_white",
        yaxis_range=[0, 1]
    )

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>{safe(report_name)}</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                background: #f1f5f9;
                color: #1e293b;
                max-width: 1200px;
                margin: auto;
                padding: 30px;
            }}

            .summary {{
                display: flex;
                gap: 20px;
                flex-wrap: wrap;
            }}

            .stat {{
                flex: 1;
                background: white;
                padding: 20px;
                border-radius: 10px;
                text-align: center;
            }}

            .chart, .test-case {{
                background: white;
                padding: 20px;
                margin-top: 20px;
                border-radius: 10px;
            }}

            summary {{
                cursor: pointer;
                font-size: 18px;
                font-weight: bold;
            }}

            summary span {{
                float: right;
            }}

            pre {{
                background: #f8fafc;
                padding: 15px;
                border-radius: 6px;
                white-space: pre-wrap;
                overflow-wrap: anywhere;
            }}

            .metric {{
                border-left: 4px solid #64748b;
                padding: 10px 20px;
                background: #f8fafc;
                margin-bottom: 15px;
            }}
        </style>
    </head>

    <body>
        <h1>{safe(report_name)}</h1>
        <p>Generated: {datetime.now():%Y-%m-%d %H:%M:%S}</p>

        <div class="summary">
            <div class="stat">
                Total tests
                <h2>{total}</h2>
            </div>

            <div class="stat">
                Passed
                <h2 style="color:green">{passed}</h2>
            </div>

            <div class="stat">
                Failed
                <h2 style="color:red">{failed}</h2>
            </div>

            <div class="stat">
                Pass rate
                <h2>{pass_rate:.1f}%</h2>
            </div>
        </div>

        <div class="chart">
            {pie.to_html(full_html=False, include_plotlyjs=True)}
        </div>

        <div class="chart">
            {bar.to_html(full_html=False, include_plotlyjs=False)}
        </div>

        <h2>Test case details</h2>

        {"".join(details)}

    </body>
    </html>
    """

    Path("reports").mkdir(exist_ok=True)

    report_path = Path("reports") / f"{report_name}.html"

    report_path.write_text(html, encoding="utf-8")

    print(f"Report generated: {report_path.resolve()}")


def generate_report_from_json(results_folder, report_name):

    folder = Path(results_folder)
    files = list(folder.glob("*.json"))

    if not files:
        raise FileNotFoundError(
            f"No evaluation results found in {folder}"
        )

    latest_file = max(
        files,
        key=lambda file: file.stat().st_mtime
    )

    with latest_file.open(encoding="utf-8") as file:
        data = json.load(file)

    raw_cases = data.get(
        "testCases",
        data.get("test_cases", [])
    )

    if not raw_cases:
        raise ValueError("No test cases found in JSON report")

    cases = []

    for index, case in enumerate(raw_cases):

        metrics = []

        raw_metrics = case.get(
            "metricsData",
            case.get("metrics_data", [])
        ) or []

        for metric in raw_metrics:

            metrics.append(SimpleNamespace(
                name=metric.get("name"),
                score=metric.get("score"),
                threshold=metric.get("threshold"),
                success=metric.get("success"),
                reason=metric.get("reason"),
                error=metric.get("error"),
                evaluation_model=metric.get(
                    "evaluationModel",
                    metric.get("evaluation_model")
                )
            ))

        cases.append(SimpleNamespace(
            name=case.get("name") or f"Test case {index + 1}",
            success=case.get("success"),
            input=case.get("input"),
            actual_output=case.get(
                "actualOutput",
                case.get("actual_output")
            ),
            expected_output=case.get(
                "expectedOutput",
                case.get("expected_output")
            ),
            expected_tools=case.get(
                "expectedTools",
                case.get("expected_tools")
            ),
            tools_called=case.get(
                "toolsCalled",
                case.get("tools_called")
            ),
            retrieval_context=case.get(
                "retrievalContext",
                case.get("retrieval_context")
            ),
            context=case.get("context"),
            metrics_data=metrics,
            trace=case.get("trace")
        ))

    result = SimpleNamespace(test_results=cases)

    generate_report(result, report_name)

def clean_json_reports(folder="reports"):
    report_folder = Path(folder)
    report_folder.mkdir(parents=True, exist_ok=True)

    for file in report_folder.glob("*.json"):
        file.unlink()
        print(f"Deleted old report: {file.name}")
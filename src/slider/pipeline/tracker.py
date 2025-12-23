from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
import json


@dataclass
class LogEntry:
    timestamp: datetime
    stage: str
    message: str
    details: Optional[Dict[str, Any]] = None
    prompts: Optional[Dict[str, Any]] = None


class GenerationTracker:
    def __init__(self):
        self.entries: List[LogEntry] = []
        self.start_time = datetime.now()

    def log(
        self,
        stage: str,
        message: str,
        details: Any = None,
        prompts: Optional[Dict[str, Any]] = None,
    ):
        if hasattr(details, "model_dump"):
            details = details.model_dump()
        elif hasattr(details, "dict"):
            details = details.dict()

        entry = LogEntry(
            timestamp=datetime.now(),
            stage=stage,
            message=message,
            details=details
            if isinstance(details, dict)
            else {"info": details}
            if details
            else None,
            prompts=prompts,
        )
        self.entries.append(entry)
        print(f"[{stage}] {message}")

    def to_html(self) -> str:
        html = (
            """
        <html>
        <head>
            <title>Generation Debug Log</title>
            <style>
                body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; max-width: 1200px; margin: 0 auto; padding: 40px; background: #f8f9fa; }
                .container { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
                .entry { margin-bottom: 20px; border-left: 5px solid #dee2e6; padding: 15px 20px; background: #fff; transition: all 0.2s; }
                .entry:hover { transform: translateX(5px); box-shadow: -5px 0 0 rgba(0,0,0,0.05); }
                
                .stage-init { border-left-color: #6c757d; }
                .stage-profiles { border-left-color: #17a2b8; }
                .stage-config { border-left-color: #007bff; }
                .stage-outline { border-left-color: #6610f2; }
                .stage-style { border-left-color: #e83e8c; }
                .stage-slide_gen { border-left-color: #fd7e14; }
                .stage-render { border-left-color: #20c997; }
                .stage-validate { border-left-color: #ffc107; }
                .stage-retry { border-left-color: #dc3545; }
                .stage-compile { border-left-color: #28a745; }
                .stage-complete { border-left-color: #28a745; background: #f4fff4; }
                .stage-error { border-left-color: #dc3545; background: #fff4f4; }

                .timestamp { font-family: monospace; font-size: 0.85em; color: #adb5bd; display: block; margin-bottom: 5px; }
                .stage-label { font-weight: bold; text-transform: uppercase; font-size: 0.75em; letter-spacing: 1px; padding: 2px 8px; border-radius: 4px; background: #eee; margin-right: 10px; }
                .message { font-weight: 500; }
                pre { background: #212529; color: #f8f9fa; padding: 15px; overflow-x: auto; font-size: 0.85em; border-radius: 4px; margin-top: 10px; }
                h1 { margin-top: 0; color: #212529; border-bottom: 3px solid #007bff; padding-bottom: 10px; margin-bottom: 30px; }
                .summary { margin-bottom: 30px; display: flex; gap: 20px; }
                .stat-card { background: #e9ecef; padding: 15px; border-radius: 6px; flex: 1; text-align: center; }
                .stat-value { display: block; font-size: 1.5em; font-weight: bold; }
                .stat-label { font-size: 0.8em; color: #6c757d; text-transform: uppercase; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Generation Debug Log</h1>
                <div class="summary">
                    <div class="stat-card">
                        <span class="stat-value">"""
            + str(len(self.entries))
            + """</span>
                        <span class="stat-label">Steps</span>
                    </div>
                    <div class="stat-card">
                        <span class="stat-value">"""
            + self.start_time.strftime("%Y-%m-%d %H:%M")
            + """</span>
                        <span class="stat-label">Started At</span>
                    </div>
                </div>
        """
        )

        for entry in self.entries:
            stage_class = f"stage-{entry.stage.lower()}"
            html += f"""
            <div class="entry {stage_class}">
                <span class="timestamp">{entry.timestamp.strftime("%H:%M:%S.%f")[:-3]}</span>
                <span class="stage-label">{entry.stage}</span>
                <span class="message">{entry.message}</span>
            """
            if entry.details:
                html += f"<pre>{json.dumps(entry.details, indent=2)}</pre>"

            if entry.prompts:
                html += f"""
                <details>
                    <summary style="cursor: pointer; color: #007bff; margin-top: 10px;">View Full Prompts</summary>
                    <pre style="background: #343a40;">{json.dumps(entry.prompts, indent=2)}</pre>
                </details>
                """

            html += "</div>"

        html += """
            </div>
        </body>
        </html>
        """
        return html

    def save_log(self, output_path: Path):
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(self.to_html())

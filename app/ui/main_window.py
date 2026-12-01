from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QProgressBar,
    QFileDialog,
    QComboBox,
    QMessageBox
)

from app.core.planning_thread_manager import PlanningThreadManager
from app.core.agent_controller import AgentController
from app.core.thread_manager import ThreadManager
from app.services.interaction_engine import InteractionEngine


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.agent_controller = AgentController()
        self.planning_manager = PlanningThreadManager(None)
        self.execution_manager = ThreadManager()
        self.interaction_engine = InteractionEngine("natural")
        self.workspace_root = None
        self.execution_history = []

        self.planning_manager.completed.connect(self.on_plan_completed)
        self.planning_manager.error_occurred.connect(self.on_planning_error)
        self.planning_manager.cancelled.connect(self.on_planning_cancelled)
        self.planning_manager.timed_out.connect(self.on_planning_timeout)

        self.execution_manager.progress.connect(self.on_execution_progress)
        self.execution_manager.status_changed.connect(self.on_execution_status)
        self.execution_manager.completed.connect(self.on_execution_completed)
        self.execution_manager.error_occurred.connect(self.on_execution_error)

        self.setWindowTitle("Potential Barnacle Bot")
        self.resize(1100, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        sidebar = QVBoxLayout()
        title = QLabel("POTENTIAL BARNACLE BOT")
        new_task_button = QPushButton("+ New Task")
        new_task_button.clicked.connect(self.start_new_task)
        projects_button = QPushButton("Projects")
        projects_button.clicked.connect(self.select_workspace)
        history_button = QPushButton("History")
        history_button.clicked.connect(self.show_history)
        settings_button = QPushButton("Settings")
        settings_button.clicked.connect(self.show_settings)

        sidebar.addWidget(title)
        sidebar.addWidget(new_task_button)
        sidebar.addWidget(projects_button)
        sidebar.addWidget(history_button)
        sidebar.addStretch()
        sidebar.addWidget(settings_button)

        workspace = QVBoxLayout()
        workspace.addWidget(QLabel("AI Coding Workspace"))
        workspace.addWidget(QLabel(
            "Describe the coding task you want the AI to perform."
        ))

        self.workspace_label = QLabel("Workspace: Not selected")
        workspace.addWidget(self.workspace_label)

        self.task_input = QTextEdit()
        self.task_input.setPlaceholderText(
            "Describe what you want the AI to build..."
        )
        self.task_input.setMinimumHeight(150)
        workspace.addWidget(self.task_input)

        self.submit_button = QPushButton("Generate Plan")
        self.submit_button.clicked.connect(self.submit_task)
        workspace.addWidget(self.submit_button)

        self.cancel_planning_button = QPushButton("Cancel Planning")
        self.cancel_planning_button.setEnabled(False)
        self.cancel_planning_button.clicked.connect(
            self.planning_manager.cancel
        )
        workspace.addWidget(self.cancel_planning_button)

        self.status_label = QLabel("Ready")
        workspace.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        workspace.addWidget(self.progress_bar)

        self.plan_output = QTextEdit()
        self.plan_output.setReadOnly(True)
        self.plan_output.setPlaceholderText(
            "AI-generated plan and approval details..."
        )
        workspace.addWidget(self.plan_output)

        approval_layout = QHBoxLayout()
        self.approve_button = QPushButton("Approve Plan")
        self.approve_button.setEnabled(False)
        self.approve_button.clicked.connect(self.approve_plan)

        self.pause_button = QPushButton("Pause")
        self.pause_button.setEnabled(False)
        self.pause_button.clicked.connect(self.pause_execution)

        self.resume_button = QPushButton("Resume")
        self.resume_button.setEnabled(False)
        self.resume_button.clicked.connect(self.resume_execution)

        self.cancel_execution_button = QPushButton("Cancel Execution")
        self.cancel_execution_button.setEnabled(False)
        self.cancel_execution_button.clicked.connect(
            self.execution_manager.cancel
        )

        approval_layout.addWidget(self.approve_button)
        approval_layout.addWidget(self.pause_button)
        approval_layout.addWidget(self.resume_button)
        approval_layout.addWidget(self.cancel_execution_button)
        workspace.addLayout(approval_layout)

        self.activity_output = QTextEdit()
        self.activity_output.setReadOnly(True)
        self.activity_output.setPlaceholderText(
            "Execution progress and terminal output..."
        )
        workspace.addWidget(self.activity_output)

        self.profile_selector = QComboBox()
        self.profile_selector.addItems(
            ["focused", "natural", "careful"]
        )
        self.profile_selector.currentTextChanged.connect(
            self.change_interaction_profile
        )
        workspace.addWidget(QLabel("Interaction profile"))
        workspace.addWidget(self.profile_selector)

        main_layout.addLayout(sidebar, 1)
        main_layout.addLayout(workspace, 5)

    def select_workspace(self):
        selected = QFileDialog.getExistingDirectory(
            self,
            "Select Approved Workspace"
        )
        if not selected:
            return

        self.workspace_root = Path(selected)
        self.workspace_label.setText(
            f"Workspace: {self.workspace_root}"
        )
        self.append_activity(
            f"Workspace selected: {self.workspace_root}"
        )

    def start_new_task(self):
        self.task_input.clear()
        self.plan_output.clear()
        self.progress_bar.setValue(0)
        self.status_label.setText("Ready")
        self.submit_button.setText("Generate Plan")
        self.submit_button.clicked.disconnect()
        self.submit_button.clicked.connect(self.submit_task)

    def submit_task(self):
        task = self.task_input.toPlainText().strip()

        if not task:
            self.status_label.setText("Please enter a task first.")
            return

        if self.workspace_root is None:
            self.status_label.setText(
                "Please select an approved workspace first."
            )
            return

        if self.planning_manager.is_running():
            self.status_label.setText(
                "Planning is already in progress."
            )
            return

        self.agent_controller.start_task(task)
        history = self.agent_controller.get_clarification_history()

        self.status_label.setText("Generating plan...")
        self.submit_button.setEnabled(False)
        self.cancel_planning_button.setEnabled(True)
        self.plan_output.clear()
        self.append_activity("Started planning.")

        try:
            if self.planning_manager.planning_service is None:
                service = self._create_planning_service()
                self.planning_manager.planning_service = service
            self.planning_manager.start(task, tuple(history))
        except Exception as error:
            self.on_planning_error(str(error))

    def _create_planning_service(self):
        from app.ai.planning_service import AIPlanningService

        service = AIPlanningService()
        self.agent_controller.planning_service = service
        return service

    def on_plan_completed(self, response):
        self.submit_button.setEnabled(True)
        self.cancel_planning_button.setEnabled(False)

        self.agent_controller.process_ai_response(response)

        if response.status == "clarification_required":
            self.status_label.setText(
                "Clarification required: "
                + response.clarification_question
            )
            self.task_input.setPlaceholderText(
                "Enter your answer to the clarification question..."
            )
            self.submit_button.setText("Send Answer")
            self.submit_button.clicked.disconnect()
            self.submit_button.clicked.connect(
                self.submit_clarification
            )
            self.append_activity(
                "Clarification required: "
                + response.clarification_question
            )
            return

        lines = [
            f"Task: {response.task_summary}",
            ""
        ]
        for step in response.steps:
            lines.append(
                f"{step.id}. [{step.risk.upper()}] "
                f"{step.description}"
            )
            lines.append(f"   Action: {step.action}")
            lines.append(
                f"   Expected: {step.expected_result}"
            )

        self.plan_output.setPlainText("\n".join(lines))
        self.status_label.setText("Plan ready for approval.")
        self.approve_button.setEnabled(True)
        self.append_activity("Plan generated and awaiting approval.")
        self.submit_button.setText("Generate Plan")
        self.submit_button.clicked.disconnect()
        self.submit_button.clicked.connect(self.submit_task)

    def submit_clarification(self):
        answer = self.task_input.toPlainText().strip()
        if not answer:
            self.status_label.setText("Please enter an answer.")
            return

        self.agent_controller.provide_clarification(answer)
        history = self.agent_controller.get_clarification_history()
        task = self.agent_controller.get_current_task()

        self.task_input.clear()
        self.task_input.setPlaceholderText(
            "Describe what you want the AI to build..."
        )
        self.status_label.setText("Replanning...")
        self.submit_button.setEnabled(False)
        self.cancel_planning_button.setEnabled(True)

        try:
            if self.planning_manager.planning_service is None:
                service = self._create_planning_service()
                self.planning_manager.planning_service = service
            self.planning_manager.start(task, tuple(history))
        except Exception as error:
            self.on_planning_error(str(error))

    def approve_plan(self):
        try:
            self.agent_controller.approve_plan()
        except Exception as error:
            QMessageBox.warning(
                self,
                "Approval Required",
                str(error)
            )
            return

        self.approve_button.setEnabled(False)
        self.status_label.setText("Plan approved.")
        self.append_activity("Plan approved.")

        plan = self.agent_controller.get_current_plan()
        if plan is None:
            return

        self.progress_bar.setRange(0, len(plan.steps))
        self.progress_bar.setValue(0)
        self.pause_button.setEnabled(True)
        self.cancel_execution_button.setEnabled(True)

        try:
            self.execution_manager.start(
                plan,
                lambda step: self.append_activity(
                    f"Executing: {step}"
                )
            )
        except Exception as error:
            self.on_execution_error(str(error))

    def on_execution_progress(self, step, current, total):
        self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(current)
        self.status_label.setText(
            f"Executing step {current} of {total}"
        )

    def on_execution_status(self, status):
        self.append_activity(f"Execution status: {status}")
        self.status_label.setText(status)

        if status == "Paused":
            self.pause_button.setEnabled(False)
            self.resume_button.setEnabled(True)
        elif status == "Running":
            self.pause_button.setEnabled(True)
            self.resume_button.setEnabled(False)

    def pause_execution(self):
        self.execution_manager.pause()

    def resume_execution(self):
        self.execution_manager.resume()

    def on_execution_completed(self, result):
        self.pause_button.setEnabled(False)
        self.resume_button.setEnabled(False)
        self.cancel_execution_button.setEnabled(False)
        self.append_activity(
            f"Execution completed: {result.status.value}"
        )
        self.execution_history.append({
            "task": self.agent_controller.get_current_task(),
            "status": result.status.value,
            "error": result.error
        })

    def on_execution_error(self, message):
        self.pause_button.setEnabled(False)
        self.resume_button.setEnabled(False)
        self.cancel_execution_button.setEnabled(False)
        self.status_label.setText("Execution failed.")
        self.append_activity(
            f"Execution error: {message}"
        )

    def on_planning_error(self, message):
        self.submit_button.setEnabled(True)
        self.cancel_planning_button.setEnabled(False)
        self.status_label.setText("Planning failed: " + message)
        self.append_activity("Planning failed: " + message)

    def on_planning_cancelled(self):
        self.submit_button.setEnabled(True)
        self.cancel_planning_button.setEnabled(False)
        self.status_label.setText("Planning cancelled.")
        self.append_activity("Planning cancelled.")

    def on_planning_timeout(self):
        self.submit_button.setEnabled(True)
        self.cancel_planning_button.setEnabled(False)
        self.status_label.setText("Planning timed out.")
        self.append_activity("Planning timed out.")

    def change_interaction_profile(self, profile_name):
        self.interaction_engine.configure_profile(profile_name)
        self.append_activity(
            f"Interaction profile changed to {profile_name}"
        )

    def show_history(self):
        if not self.execution_history:
            QMessageBox.information(
                self,
                "Execution History",
                "No execution history is available."
            )
            return

        lines = [
            f"{item['task']} — {item['status']}"
            for item in self.execution_history
        ]
        QMessageBox.information(
            self,
            "Execution History",
            "\n".join(lines)
        )

    def show_settings(self):
        QMessageBox.information(
            self,
            "Settings",
            "Select an interaction profile from the dropdown below "
            "the workspace controls."
        )

    def append_activity(self, message):
        self.activity_output.append(message)


from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit
)


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        # Main window configuration
        self.setWindowTitle("Potential Barnacle Bot")
        self.resize(1100, 700)

        # Main container
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main horizontal layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # ==========================
        # SIDEBAR
        # ==========================

        sidebar = QVBoxLayout()

        title = QLabel("POTENTIAL BARNACLE BOT")

        new_task_button = QPushButton("+ New Task")
        projects_button = QPushButton("Projects")
        history_button = QPushButton("History")
        settings_button = QPushButton("Settings")

        sidebar.addWidget(title)
        sidebar.addWidget(new_task_button)
        sidebar.addWidget(projects_button)
        sidebar.addWidget(history_button)
        sidebar.addStretch()
        sidebar.addWidget(settings_button)

        # ==========================
        # MAIN WORKSPACE
        # ==========================

        workspace = QVBoxLayout()

        heading = QLabel("AI Coding Workspace")

        description = QLabel(
            "Describe the coding task you want the AI to perform."
        )

        # Task input area
        self.task_input = QTextEdit()

        self.task_input.setPlaceholderText(
            "Describe what you want the AI to build..."
        )

        self.task_input.setMinimumHeight(180)

        # Submit button
        self.submit_button = QPushButton("Generate Task")

        # Status label
        self.status_label = QLabel("Ready")

        # Connect button to function
        self.submit_button.clicked.connect(self.submit_task)

        # Add components to workspace
        workspace.addWidget(heading)
        workspace.addWidget(description)
        workspace.addWidget(self.task_input)
        workspace.addWidget(self.submit_button)
        workspace.addWidget(self.status_label)
        workspace.addStretch()

        # ==========================
        # COMBINE LAYOUTS
        # ==========================

        main_layout.addLayout(sidebar, 1)
        main_layout.addLayout(workspace, 4)

    # ==========================
    # TASK SUBMISSION FUNCTION
    # ==========================

    def submit_task(self):

        task = self.task_input.toPlainText().strip()

        if not task:
            self.status_label.setText(
                "Please enter a task first."
            )
            return

        self.status_label.setText(
            "Task received successfully!"
        )

        print("User task:", task)

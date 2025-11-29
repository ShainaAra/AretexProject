import tkinter as tk
from tkinter import ttk


class AboutTab(tk.Frame):
    """About tab for application information."""

    def __init__(self, master, app_ref):
        super().__init__(master, bg="white")
        self.app_ref = app_ref
        self.setup_ui()

    def setup_ui(self):
        ttk.Label(self, text="About Aretex Attendance System",
                  font=("Arial", 18, "bold"), background="white").pack(pady=20)

        about_text = """
Aretex Employee Attendance System

Version: 1.0
Developed for Aretex Corporation

Features:
• Facial Recognition Attendance
• Real-time Clock In/Out
• Google Sheets Integration
• Data Export Capabilities
• Employee Management

For support or questions, please contact your system administrator.
"""

        text_widget = tk.Text(self, height=15, width=60, font=("Arial", 11),
                              wrap=tk.WORD, bg="white", relief="flat")
        text_widget.pack(pady=10, padx=20)
        text_widget.insert(1.0, about_text)
        text_widget.config(state="disabled")  # Make it read-only
import tkinter as tk
from tkinter import ttk


class AboutTab(tk.Frame):
    """About tab for application information."""

    def __init__(self, master, app_ref):
        super().__init__(master, bg="white")
        self.app_ref = app_ref
        self.setup_ui()

    def setup_ui(self):
        ttk.Label(self, text="Aretex FaceLog System",
                  font=("Arial", 20, "bold"), background="white").pack(pady=20)

        about_text = """
A Face Recognition-Based Attendance System for the Employees of Aretex
        

Automatically identify employees using their facial features
Record clock-in and clock-out times in real-time
Store attendance data directly to Google Sheets
Generate exportable reports for management


Features:
• Facial Recognition Attendance
• Smart Time Tracking
• Data Management & Export 
• User-Friendly Interface
• Security & Validation
"""

        text_widget = tk.Text(self, height=15, width=60, font=("Arial", 15),
                              wrap=tk.WORD, bg="white", relief="flat")
        text_widget.pack(pady=10, padx=20)
        text_widget.insert(1.0, about_text)
        text_widget.config(state="disabled")  # Make it read-only
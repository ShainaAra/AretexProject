import tkinter as tk
from tkinter import ttk, messagebox
import threading
from datetime import datetime
from PIL import Image, ImageTk
import cv2
import os

# --- Import modules ---
from face_recog import load_known_faces, recognize_face_from_frame
from google_oauth import CLIENT_ID, CLIENT_SECRET
from google_oauth import get_sheets_service
from config import GOOGLE_SHEET_URL
from employee_data import get_employee_display_name

# --- Global Variables ---
KNOWN_FACES, KNOWN_NAMES, EMPLOYEE_DATA_MAP = load_known_faces()

# DEBUG: Print exactly what was loaded
print("📋 Employees loaded:")
for i, name in enumerate(KNOWN_NAMES):
    display_name = get_employee_display_name(name)
    print(f"   {i + 1}. {name} -> {display_name}")

if len(KNOWN_FACES) == 0:
    print("❌ CRITICAL: No employee faces loaded!")
    print("💡 Please check:")
    print("   1. 'aretex_employees' folder exists")
    print("   2. Folder contains employee photos (Jamie Jodelle.jpeg, Jenella Yvonne.jpeg, ,  etc.)")
    print("   3. Photos contain clear front-facing faces")
else:
    print(f"🎯 Employees loaded: {', '.join(KNOWN_NAMES)}")


class AttendanceApp(tk.Tk):
    """Main application class for the Attendance System with sidebar toggle."""

    def __init__(self):
        super().__init__()
        self.title("Aretex Employee Attendance System")

        window_width = 1000
        window_height = 700
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)

        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.minsize(800, 600)
        self.style = ttk.Style(self)
        self.style.theme_use('clam')
        self.configure(bg="#f0f0f0")

        # Sidebar state
        self.sidebar_visible = True

        # --- Frames ---
        self.sidebar_frame = tk.Frame(self, bg="#1a237e", width=200)
        self.sidebar_frame.pack(side="left", fill="y")
        self.content_frame = tk.Frame(self, bg="white")
        self.content_frame.pack(side="right", fill="both", expand=True)

        # Toggle button (top-left)
        self.toggle_button = tk.Button(
            self, text="☰", bg="#1a237e", fg="white",
            font=("Arial", 16, "bold"), bd=0,
            highlightthickness=0,  # Remove orange highlight
            command=self.toggle_sidebar
        )
        self.toggle_button.place(x=10, y=10, width=40, height=40)

        self.current_tab = None
        self.setup_sidebar()
        self.show_attendance_tab()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def toggle_sidebar(self):
        """Toggle the sidebar open/close."""
        if self.sidebar_visible:
            self.sidebar_frame.pack_forget()
            self.sidebar_visible = False
        else:
            self.sidebar_frame.pack(side="left", fill="y")
            self.sidebar_visible = True

    def setup_sidebar(self):
        logo_label = tk.Label(self.sidebar_frame, text="aretex", font=("Arial", 28, "bold"), fg="white", bg="#1a237e")
        logo_label.pack(pady=(10, 5))

        # Configure sidebar button style to remove focus highlights
        self.style.configure('T.TButton',
                             font=('Arial', 12, 'bold'),
                             background='#3f51b5',
                             foreground='white',
                             borderwidth=0,
                             focuscolor='none',  # Remove focus color
                             highlightthickness=0)  # Remove highlight border

        self.style.map('T.TButton',
                       background=[('active', '#5c6bc0')],
                       focuscolor=[('active', 'none')])  # Ensure no focus color in active state

        # Create sidebar buttons without focus
        attendance_btn = ttk.Button(self.sidebar_frame, text="👤 Employee Attendance",
                                    command=self.show_attendance_tab, style='T.TButton')
        attendance_btn.pack(fill="x", pady=5, padx=10)
        attendance_btn.configure(takefocus=0)  # Remove focus ability

        export_btn = ttk.Button(self.sidebar_frame, text="📤 Export Data",
                                command=self.show_export_tab, style='T.TButton')
        export_btn.pack(fill="x", pady=5, padx=10)
        export_btn.configure(takefocus=0)  # Remove focus ability

        about_btn = ttk.Button(self.sidebar_frame, text="About",
                               command=self.show_about_tab, style='T.TButton')
        about_btn.pack(fill="x", pady=5, padx=10)
        about_btn.configure(takefocus=0)  # Remove focus ability

    def switch_tab(self, new_tab_factory):
        if self.current_tab:
            if isinstance(self.current_tab, AttendanceTab):
                self.current_tab.stop_video_feed()
            self.current_tab.destroy()

        self.current_tab = new_tab_factory(self.content_frame, self)
        self.current_tab.pack(fill="both", expand=True, padx=20, pady=20)

    def show_attendance_tab(self):
        self.switch_tab(AttendanceTab)

    def show_export_tab(self):
        self.switch_tab(ExportTab)

    def show_about_tab(self):
        self.switch_tab(AboutTab)

    def on_closing(self):
        print("🔄 Shutting down application...")
        if isinstance(self.current_tab, AttendanceTab):
            print("🔄 Stopping video feed...")
            self.current_tab.stop_video_feed()
        print("✅ Application shutdown complete")
        self.destroy()


class AttendanceTab(tk.Frame):
    """The main tab for employee clock-in/out, with embedded camera."""

    def log_to_google_sheets_api(self, data):
        try:
            # This automatically uses token.json or prompts OAuth login if missing
            service = get_sheets_service()
            if service is None:
                self.status_label.config(text="Google Sheets authentication failed", foreground="red")
                return

            sheet = service.spreadsheets()
            SPREADSHEET_ID = "1JZBwZeWy0tk76j1PhRc3MDPyqUWd-9jT8-XEUqWwgk0"

            # For Time Out: Try to find existing row to update
            if data["time_out"]:  # This is a Time Out action
                # First, read all existing data to find matching row
                result = sheet.values().get(
                    spreadsheetId=SPREADSHEET_ID,
                    range="Sheet1!A:E"
                ).execute()

                values = result.get('values', [])

                # Look for a row with same date, employee_id, and empty time_out
                row_to_update = None
                for i, row in enumerate(values):
                    if (len(row) >= 5 and
                            row[0] == data["date"] and  # Same date
                            row[1] == data["employee_id"] and  # Same employee
                            row[3] and  # Has time_in
                            (len(row) < 5 or not row[4])):  # No time_out or empty time_out
                        row_to_update = i + 1  # Sheets are 1-indexed
                        break

                if row_to_update:
                    # Update the existing row with time_out
                    update_range = f"Sheet1!E{row_to_update}"
                    update_body = {
                        "values": [[data["time_out"]]]
                    }

                    result = sheet.values().update(
                        spreadsheetId=SPREADSHEET_ID,
                        range=update_range,
                        valueInputOption="USER_ENTERED",
                        body=update_body
                    ).execute()

                    print(f"✅ Updated Time Out for {data['name']} at row {row_to_update}")
                    self.status_label.config(text="Time Out logged successfully!", foreground="green")
                else:
                    # No matching Time In found, create new row
                    RANGE = "Sheet1!A:E"
                    values = [[
                        data["date"],
                        data["employee_id"],
                        data["name"],
                        "",  # Empty time_in since this is time_out only
                        data["time_out"]
                    ]]

                    body = {"values": values}
                    result = sheet.values().append(
                        spreadsheetId=SPREADSHEET_ID,
                        range=RANGE,
                        valueInputOption="USER_ENTERED",
                        body=body
                    ).execute()

                    print(f"✅ Created new Time Out entry for {data['name']} (no matching Time In found)")
                    self.status_label.config(text="Time Out logged (no matching Time In)", foreground="orange")

            else:  # This is a Time In action
                RANGE = "Sheet1!A:E"
                values = [[
                    data["date"],
                    data["employee_id"],
                    data["name"],
                    data["time_in"],
                    ""  # Empty time_out
                ]]

                body = {"values": values}
                result = sheet.values().append(
                    spreadsheetId=SPREADSHEET_ID,
                    range=RANGE,
                    valueInputOption="USER_ENTERED",
                    body=body
                ).execute()

                print(f"✅ Time In logged for {data['name']}")
                self.status_label.config(text="Time In logged successfully!", foreground="green")

        except Exception as e:
            error_msg = f"API Error: {str(e)}"
            print(f"❌ {error_msg}")
            self.status_label.config(text=error_msg, foreground="red")

            # Show more detailed error message for common issues
            if "token" in str(e).lower():
                messagebox.showerror("Authentication Error",
                                     "Google authentication failed. Please check your internet connection and try again.")
            elif "spreadsheet" in str(e).lower():
                messagebox.showerror("Spreadsheet Error",
                                     "Cannot access Google Sheet. Please check:\n"
                                     "1. The spreadsheet exists and is shared with your account\n"
                                     "2. You have edit permissions")

    def __init__(self, master, app_ref):
        super().__init__(master, bg="white")

        # --- Check for first-time Google OAuth login ---
        if not os.path.exists("token.json"):
            messagebox.showinfo(
                "Google Login Required",
                "Please complete the Google OAuth login in the browser to enable Google Sheets logging."
            )

        self.app_ref = app_ref
        self.video_capture = None
        self.is_running = False
        self.after_id = None
        self.recognition_mode = None
        self.recognition_active = False

        self.setup_ui()
        self.start_video_feed()

    def setup_ui(self):
        ttk.Label(self, text="Employee Attendance", font=("Arial", 18, "bold"), background="white").pack(pady=(0, 20))

        self.camera_label = tk.Label(self, bg="#000000", width=640, height=480)
        self.camera_label.pack(pady=10)

        # Alert label for displaying recognition messages - MAKE SURE THIS EXISTS
        self.alert_label = ttk.Label(
            self,
            text="",
            font=("Arial", 12, "bold"),
            background="white",
            foreground="red",
            wraplength=600  # Allow text to wrap
        )
        self.alert_label.pack(pady=(5, 5))

        # Update status label based on whether faces are loaded
        if len(KNOWN_FACES) == 0:
            status_text = " No employee faces loaded! Please add photos to 'aretex_employees' folder"
            status_color = "red"
        else:
            status_text = f"Camera Active. Ready to recognize {len(KNOWN_FACES)} employees."
            status_color = "green"

        self.status_label = ttk.Label(self, text=status_text,
                                      font=("Arial", 12), foreground=status_color, background="white")
        self.status_label.pack(pady=(10, 5))
        self.greeting_label = ttk.Label(self, text="", font=("Arial", 24, "bold"), background="white")
        self.greeting_label.pack(pady=(5, 20))

        button_frame = tk.Frame(self, bg="white")
        button_frame.pack(pady=10)

        style = ttk.Style()
        style.configure('TimeButton.TButton',
                        font=('Arial', 14, 'bold'),
                        background='#ff9800',
                        foreground='black',
                        borderwidth=0,
                        padding=10,
                        focuscolor='none',  # Remove focus color
                        highlightthickness=0)  # Remove highlight border
        style.map('TimeButton.TButton',
                  background=[('active', '#fb8c00')],
                  focuscolor=[('active', 'none')])

        time_in_btn = ttk.Button(button_frame, text="Time In", style='TimeButton.TButton',
                                 command=lambda: self.start_recognition_process("in"))
        time_in_btn.pack(side="left", padx=15)
        time_in_btn.configure(takefocus=0)  # Remove focus ability

        time_out_btn = ttk.Button(button_frame, text="Time Out", style='TimeButton.TButton',
                                  command=lambda: self.start_recognition_process("out"))
        time_out_btn.pack(side="left", padx=15)
        time_out_btn.configure(takefocus=0)  # Remove focus ability

        # Disable buttons if no faces are loaded
        if len(KNOWN_FACES) == 0:
            for widget in button_frame.winfo_children():
                widget.configure(state="disabled")

    def show_alert_message(self, message, alert_type="warning"):
        """Display alert message in the UI"""
        colors = {
            "warning": "red",
            "success": "green",
            "info": "blue"
        }
        self.alert_label.config(text=message, foreground=colors.get(alert_type, "red"))

    def clear_alert_message(self):
        """Clear the alert message"""
        self.alert_label.config(text="")

    def start_video_feed(self):
        self.video_capture = cv2.VideoCapture(0)
        if not self.video_capture.isOpened():
            messagebox.showerror("Camera Error", "Could not open camera. Check connections.")
            return
        self.is_running = True
        self.update_video_feed()

    def update_video_feed(self):
        if not self.is_running:
            return

        try:
            ret, frame = self.video_capture.read()
            if ret and frame is not None:
                # Convert frame to RGB for PIL
                cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
                img = Image.fromarray(cv2image)
                imgtk = ImageTk.PhotoImage(image=img)
                self.camera_label.imgtk = imgtk  # Keep a reference to prevent garbage collection
                self.camera_label.configure(image=imgtk)
            else:
                print("⚠️  No frame received from camera")

        except Exception as e:
            print(f"❌ Error in video feed: {e}")
            # Don't stop the video feed on single frame error
            # Just continue to next frame

        # Schedule next update only if still running
        if self.is_running:
            self.after_id = self.app_ref.after(10, self.update_video_feed)

    def stop_video_feed(self):
        if self.is_running:
            self.is_running = False
            # Cancel any pending updates
            if self.after_id:
                self.app_ref.after_cancel(self.after_id)
                self.after_id = None
            # Release camera
            if self.video_capture:
                self.video_capture.release()
            # Clear camera display
            self.camera_label.configure(image=None, text="Camera Feed Stopped", bg="#f5f5f5")

    def log_to_google_sheets(self, data):
        try:
            response = requests.post(WEB_APP_URL, json=data, timeout=10)
            if response.status_code == 200:
                self.after(0, lambda: self.status_label.config(text="Log Successful!", foreground="#28a745"))
            else:
                error_msg = f"Failed to log attendance: {response.text}"
                self.after(0, lambda: self.status_label.config(text=error_msg, foreground="red"))
                self.after(0, lambda: messagebox.showerror("Error", error_msg))
        except requests.exceptions.RequestException as e:
            error_msg = f"Could not connect to Google Sheets.\n\n{e}"
            self.after(0, lambda: self.status_label.config(text="Connection Error", foreground="red"))
            self.after(0, lambda: messagebox.showerror("Connection Error", error_msg))
        finally:
            if len(KNOWN_FACES) > 0:
                self.after(3000, lambda: self.status_label.config(
                    text=f"Camera Active. Ready to recognize {len(KNOWN_FACES)} employees.", foreground="green"))
            self.recognition_mode = None

    def start_recognition_process(self, mode):
        if not self.is_running:
            messagebox.showerror("Error", "Camera is not active.")
            return

        if len(KNOWN_FACES) == 0:
            messagebox.showerror("Error", "No employee faces loaded. Please add photos to 'aretex_employees' folder.")
            return

        if self.recognition_active:
            messagebox.showinfo("Wait", "Recognition is already in progress.")
            return

        self.recognition_mode = mode
        self.recognition_active = True
        self.status_label.config(text=f"Searching for face for Time {mode.upper()}...", foreground="blue")
        self.greeting_label.config(text="")
        self.clear_alert_message()  # Clear any previous alerts

        threading.Thread(target=self.recognize_face_loop, daemon=True).start()

    def recognize_face_loop(self):
        """
        Runs face recognition in a separate thread until a known face is recognized.
        Provides better feedback for unknown faces.
        """
        max_attempts = 10  # Limit recognition attempts
        attempt_count = 0

        while (self.recognition_active and
               self.video_capture.isOpened() and
               attempt_count < max_attempts):

            ret, frame = self.video_capture.read()
            if not ret:
                continue

            # FIX: This function returns a dictionary, not multiple values
            result = recognize_face_from_frame(frame, KNOWN_FACES, KNOWN_NAMES)
            name = result['name']
            recognized = result['recognized']
            alert_message = result['alert_message']

            attempt_count += 1

            # ... rest of your code remains the same ...

            if recognized:
                if name == "Unknown":
                    # Unknown face detected - show alert in UI
                    self.recognition_active = False
                    self.after(0, lambda: self.show_alert_message(
                        "Face Not Recognized. Please see HR.",
                        "warning"
                    ))
                    self.after(0, lambda: self.status_label.config(
                        text="Employee not recognized in system",
                        foreground="red"
                    ))
                    # Keep the alert visible for longer
                    self.after(8000, lambda: self.clear_alert_message())  # Clear alert after 8 seconds
                    self.after(5000, lambda: self.reset_camera_status())
                    break  # Stop the loop completely
                elif name == "No employees loaded":
                    # No faces loaded at all
                    self.recognition_active = False
                    self.after(0, lambda: self.status_label.config(
                        text="No employee data loaded. Please add photos to 'aretex_employees' folder.",
                        foreground="red"
                    ))
                    self.after(0, lambda: messagebox.showerror(
                        "Configuration Error",
                        "No employee faces found. Please add employee photos to the 'aretex_employees' folder."
                    ))
                    break
                else:
                    # Successfully recognized known employee
                    self.recognition_active = False
                    self.after(0, lambda: self.show_popup(name, self.recognition_mode))
                    self.after(0, lambda: self.mark_attendance(self.recognition_mode, name))
                    break
            else:
                if alert_message:
                    # Show alert message in UI for unknown faces
                    self.recognition_active = False
                    self.after(0, lambda: self.show_alert_message(alert_message, "warning"))
                    self.after(0, lambda: self.status_label.config(
                        text="Employee not recognized",
                        foreground="red"
                    ))
                    self.after(8000, lambda: self.clear_alert_message())
                    self.after(5000, lambda: self.reset_camera_status())
                    break
                else:
                    # No face detected in frame
                    self.after(0, lambda: self.status_label.config(
                        text="No face detected. Please position yourself in front of the camera.",
                        foreground="blue"
                    ))

            # Small sleep to reduce CPU usage
            cv2.waitKey(100)

        # If max attempts reached without recognition
        if attempt_count >= max_attempts and self.recognition_active:
            self.recognition_active = False
            self.after(0, lambda: self.status_label.config(
                text="Recognition timeout. Please try again.",
                foreground="orange"
            ))
            self.after(3000, lambda: self.reset_camera_status())

    def reset_camera_status(self):
        """Reset the camera status message after recognition attempts"""
        if len(KNOWN_FACES) > 0:
            self.status_label.config(
                text=f"Camera Active. Ready to recognize {len(KNOWN_FACES)} employees.",
                foreground="green"
            )
        else:
            self.status_label.config(
                text="No employee faces loaded! Please add photos to 'aretex_employees' folder",
                foreground="red"
            )
        self.greeting_label.config(text="")
        self.clear_alert_message()

    def show_popup(self, name, mode):
        """Show a popup message centered over the face detection camera."""
        display_name = get_employee_display_name(name)

        if mode == "in":
            greeting = f"Welcome, {display_name}! Good morning!"
            color = "#28a745"
        else:
            greeting = f"Goodbye, {display_name}! Good afternoon!"
            color = "#dc3545"

        popup = tk.Toplevel(self)
        popup.title("Employee Recognized")

        # Set size
        popup_width = 500
        popup_height = 160

        # CENTER OVER CAMERA BORDER - Key change here
        # Get camera widget position and dimensions
        camera_x = self.camera_label.winfo_rootx()
        camera_y = self.camera_label.winfo_rooty()
        camera_width = self.camera_label.winfo_width()
        camera_height = self.camera_label.winfo_height()

        # Calculate center position relative to camera border
        x = camera_x + (camera_width - popup_width) // 2
        y = camera_y + (camera_height - popup_height) // 2

        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        popup.configure(bg=color)
        popup.resizable(False, False)

        # Simple centered label
        label = tk.Label(
            popup,
            text=greeting,
            font=("Arial", 16, "bold"),
            fg="white",
            bg=color,
            wraplength=450
        )
        label.pack(expand=True)

        popup.after(5000, popup.destroy)

        # Update main UI
        self.greeting_label.config(text=greeting, foreground=color)
        self.status_label.config(text=f"Clocked {mode.upper()} for {display_name}", foreground=color)

    def mark_attendance(self, mode, name):
        # Check if this is a valid employee
        if not name or name == "Unknown" or name == "No employees loaded":
            self.after(0, lambda: self.status_label.config(
                text="Employee not recognized in system!",
                foreground="red"
            ))
            self.after(0, lambda: messagebox.showerror(
                "Recognition Error",
                "Your face was not recognized as an employee in the system.\n\n"
                "Please contact your administrator to:\n"
                "1. Add your photo to the system\n"
                "2. Verify your employee record"
            ))
            self.after(3000, lambda: self.reset_camera_status())
            return

        # Rest of your existing mark_attendance code...
        employee_id = name.split("_")[1] if "_" in name else name
        now = datetime.now()

        if mode == "in":
            greeting = f"Welcome, {name.split('_')[0]}! Good morning!"
            color = "#28a745"
        else:
            greeting = f"Goodbye, {name.split('_')[0]}! Good afternoon!"
            color = "#dc3545"

        self.after(0, lambda: self.greeting_label.config(text=greeting, foreground=color))
        self.after(0, lambda: self.status_label.config(text=f"Clocked {mode.upper()} for {name}", foreground=color))

        data = {
            "action": "logAttendance",
            "date": now.strftime("%Y-%m-%d"),
            "employee_id": employee_id,
            "name": name,
            "time_in": now.strftime("%H:%M:%S") if mode == "in" else "",
            "time_out": now.strftime("%H:%M:%S") if mode == "out" else "",
        }

        threading.Thread(
            target=lambda: self.log_to_google_sheets_api(data),
            daemon=True
        ).start()


class ExportTab(tk.Frame):
    """Tab to handle data export."""

    def __init__(self, master, app_ref):
        super().__init__(master, bg="white")
        self.app_ref = app_ref

        ttk.Label(self, text="Export Data", font=("Arial", 18, "bold"), background="white").pack(pady=20)
        ttk.Label(self, text="This tab links to the Attendance Log on Google Sheets for export.",
                  font=("Arial", 12), background="white").pack(pady=10)

        export_url = GOOGLE_SHEET_URL

        ttk.Label(self, text=f"Access Google Sheet Log (Read-Only):",
                  font=("Arial", 10, "bold"), background="white").pack(pady=(20, 5))

        link_label = ttk.Label(self, text=export_url, foreground="blue", cursor="hand2",
                               font=("Arial", 10), background="white")
        link_label.pack()

        ttk.Label(self, text="(Copy and paste the link into your browser if it does not open automatically.)",
                  foreground="gray", font=("Arial", 9), background="white").pack(pady=5)


class AboutTab(tk.Frame):
    """Information about the application."""

    def __init__(self, master, app_ref):
        super().__init__(master, bg="white")
        self.app_ref = app_ref

        ttk.Label(self, text="About", font=("Arial", 18, "bold"), background="white").pack(pady=20)
        ttk.Label(self, text="Aretex Face Recognition Attendance System\nVersion 1.0",
                  font=("Arial", 12), background="white").pack(pady=10)
        ttk.Label(self, text="Developed for seamless and professional employee time tracking.",
                  font=("Arial", 10), background="white").pack(pady=10)


if __name__ == "__main__":
    app = AttendanceApp()
    app.mainloop()
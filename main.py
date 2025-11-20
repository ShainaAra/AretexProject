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
KNOWN_FACES, KNOWN_NAMES = load_known_faces()

print("🔹 Loading employee faces...")
print(f"✅ Loaded {len(KNOWN_FACES)} known faces.")

# DEBUG: Print exactly what was loaded
print("📋 Employees loaded:")
for i, name in enumerate(KNOWN_NAMES):
    display_name = get_employee_display_name(name)
    print(f"   {i+1}. {name} -> {display_name}")

if len(KNOWN_FACES) == 0:
    print("❌ CRITICAL: No employee faces loaded!")
    print("💡 Please check:")
    print("   1. 'aretex_employees' folder exists")
    print("   2. Folder contains employee photos (EMP001.jpeg, EMP002.jpeg, etc.)")
    print("   3. Photos contain clear front-facing faces")
else:
    print(f"🎯 Employees loaded: {', '.join(KNOWN_NAMES)}")

# Rest of your main.py code remains the same...
# [Keep all your existing main.py code here]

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
        if isinstance(self.current_tab, AttendanceTab):
            self.current_tab.stop_video_feed()
        self.destroy()


class AttendanceTab(tk.Frame):
    """The main tab for employee clock-in/out, with embedded camera."""

    def log_to_google_sheets_api(self, data):
        try:
            # This automatically uses token.json or prompts OAuth login if missing
            service = get_sheets_service()
            sheet = service.spreadsheets()

            SPREADSHEET_ID = "1JZBwZeWy0tk76j1PhRc3MDPyqUWd-9jT8-XEUqWwgk0"
            RANGE = "Sheet1!A:E"

            values = [[
                data["date"],
                data["employee_id"],
                data["name"],
                data["time_in"],
                data["time_out"]
            ]]

            body = {"values": values}

            sheet.values().append(
                spreadsheetId=SPREADSHEET_ID,
                range=RANGE,
                valueInputOption="USER_ENTERED",
                body=body
            ).execute()

            self.status_label.config(text="Logged to Google Sheets!", foreground="green")

        except Exception as e:
            self.status_label.config(text=f"API Error: {e}", foreground="red")
            print("ERROR:", e)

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

        ret, frame = self.video_capture.read()
        if ret:
            cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
            img = Image.fromarray(cv2image)
            imgtk = ImageTk.PhotoImage(image=img)
            self.camera_label.imgtk = imgtk
            self.camera_label.configure(image=imgtk)

        self.after_id = self.app_ref.after(10, self.update_video_feed)

    def stop_video_feed(self):
        if self.is_running:
            self.app_ref.after_cancel(self.after_id)
            self.video_capture.release()
            self.is_running = False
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

        threading.Thread(target=self.recognize_face_loop, daemon=True).start()

    def recognize_face_loop(self):
        """
        Runs face recognition in a separate thread until a known face is recognized.
        Ignores unknown faces and updates status messages accordingly.
        """
        while self.recognition_active and self.video_capture.isOpened():
            ret, frame = self.video_capture.read()
            if not ret:
                continue

            name, recognized = recognize_face_from_frame(frame, KNOWN_FACES, KNOWN_NAMES)

            if recognized:
                # Stop the recognition loop
                self.recognition_active = False

                # Show greeting popup
                self.after(0, lambda: self.show_popup(name, self.recognition_mode))

                # Log attendance
                self.mark_attendance(self.recognition_mode, name)
                break
            else:
                # Update status if unknown face detected
                self.after(0, lambda: self.status_label.config(
                    text="Face not recognized. Please try again.", foreground="orange"
                ))

            # Small sleep to reduce CPU usage
            cv2.waitKey(100)

    def show_popup(self, name, mode):
        """Show a temporary popup message for 5 seconds when a face is recognized."""
        if mode == "in":
            greeting = f"Welcome, {name.split('_')[0]}! Good morning!"
            color = "#28a745"
        else:
            greeting = f"Goodbye, {name.split('_')[0]}! Good afternoon!"
            color = "#dc3545"

        popup = tk.Toplevel(self)
        popup.title("Employee Recognized")
        popup.geometry("350x120")
        popup.configure(bg=color)
        popup.resizable(False, False)

        label = tk.Label(popup, text=greeting, font=("Arial", 16, "bold"), fg="white", bg=color)
        label.pack(expand=True, fill="both", padx=10, pady=10)

        # Center the popup on the screen
        x = self.winfo_screenwidth() // 2 - 175
        y = self.winfo_screenheight() // 2 - 60
        popup.geometry(f"+{x}+{y}")

        popup.after(5000, popup.destroy)

    def mark_attendance(self, mode, name):
        if not name or name == "Unknown":
            self.after(0, lambda: self.status_label.config(text="Face not recognized or Unknown!", foreground="red"))
            self.after(0, lambda: messagebox.showerror("Error", "Face not recognized. Please try again."))
            self.after(3000, lambda: self.status_label.config(
                text=f"Camera Active. Ready to recognize {len(KNOWN_FACES)} employees.", foreground="green"))
            return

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
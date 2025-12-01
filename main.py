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

# --- Import Export Data modules ---
from export_data import ExportManager, open_google_sheets, format_attendance_data

# --- Import About tab ---
from about_page import AboutTab

# --- Global Variables ---
KNOWN_FACES, KNOWN_NAMES, EMPLOYEE_DATA_MAP = load_known_faces()

# DEBUG: Print exactly what was loaded
print("Employees loaded:")
for i, name in enumerate(KNOWN_NAMES):
    print(f"   {i + 1}. {name}")

if len(KNOWN_FACES) == 0:
    print(" CRITICAL: No employee faces loaded!")
    print(" Please check:")
    print("   1. 'aretex_employees' folder exists")
    print("   2. Folder contains employee photos (Jamie Jodelle.jpeg, Jenella Yvonne.jpeg, ,  etc.)")
    print("   3. Photos contain clear front-facing faces")
else:
    print(f"🎯 Employees loaded: {', '.join(KNOWN_NAMES)}")


class AttendanceApp(tk.Tk):
    """Main application class for the Attendance System without sidebar toggle."""

    def __init__(self):
        super().__init__()
        self.title("Aretex FaceLog System")

        # Use maximized window instead of fullscreen to keep window controls
        self.state('zoomed')  # This maximizes the window but keeps title bar and controls

        # Alternative: Set specific size and position if you prefer
        # screen_width = self.winfo_screenwidth()
        # screen_height = self.winfo_screenheight()
        # self.geometry(f"{screen_width}x{screen_height}+0+0")

        self.minsize(800, 600)
        self.style = ttk.Style(self)
        self.style.theme_use('clam')
        self.configure(bg="#f0f0f0")

        # --- Main container frame ---
        self.main_container = tk.Frame(self, bg="#f0f0f0")
        self.main_container.pack(fill="both", expand=True)

        # --- Navbar frame ---
        self.navbar_frame = tk.Frame(self.main_container, bg="#32449C", height=60)
        self.navbar_frame.pack(fill="x", padx=0, pady=0)
        self.navbar_frame.pack_propagate(False)  # Prevent frame from shrinking

        # --- Content frames container ---
        self.content_container = tk.Frame(self.main_container, bg="#f0f0f0")
        self.content_container.pack(fill="both", expand=True)

        # --- Frames ---
        self.sidebar_frame = tk.Frame(self.content_container, bg="#32449C", width=200)  # CHANGED: #1a237e to #32449C
        self.sidebar_frame.pack(side="left", fill="y")
        self.content_frame = tk.Frame(self.content_container, bg="white")
        self.content_frame.pack(side="right", fill="both", expand=True)

        self.current_tab = None
        self.setup_navbar()
        self.setup_sidebar()
        self.show_attendance_tab()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_navbar(self):
        """Setup the navbar with logo only"""
        # Create a container frame for navbar content
        navbar_content = tk.Frame(self.navbar_frame, bg="#32449C")
        navbar_content.pack(fill="both", padx=20, pady=10)

        # Load and display the logo image on the left
        try:
            # Load the logo image and resize it for navbar
            logo_image = Image.open("aretexlogo.png")
            # Resize to appropriate dimensions for navbar
            logo_image = logo_image.resize((160, 60), Image.Resampling.LANCZOS)
            self.logo_photo = ImageTk.PhotoImage(logo_image)

            logo_label = tk.Label(navbar_content, image=self.logo_photo, bg="#32449C")
            logo_label.pack(side="left", padx=(0, 15))

        except Exception as e:
            print(f"❌ Could not load logo image: {e}")
            # Fallback to text if image loading fails
            logo_label = tk.Label(navbar_content, text="aretex", font=("Arial", 20, "bold"),
                                  fg="white", bg="#1a237e")
            logo_label.pack(side="left", padx=(0, 15))

        # Add Escape key binding to exit fullscreen
        self.bind('<Escape>', self.toggle_fullscreen)

    def toggle_fullscreen(self, event=None):
        """Toggle fullscreen mode with Escape key"""
        self.attributes('-fullscreen', not self.attributes('-fullscreen'))

    def setup_sidebar(self):
        # Create a header frame for sidebar (empty since we moved logo to navbar)
        header_frame = tk.Frame(self.sidebar_frame, bg="#32449C", height=20)  # CHANGED: #1a237e to #32449C
        header_frame.pack(fill="x", pady=(0, 10))
        header_frame.pack_propagate(False)

        # Configure sidebar button style to remove focus highlights and align left
        self.style.configure('T.TButton',
                             font=('Arial', 12, 'bold'),
                             background='#3f51b5',
                             foreground='white',
                             borderwidth=0,
                             focuscolor='none',  # Remove focus color
                             highlightthickness=0,  # Remove highlight border
                             anchor='w')  # Align text to the left

        self.style.map('T.TButton',
                       background=[('active', '#5c6bc0')],
                       focuscolor=[('active', 'none')])  # Ensure no focus color in active state

        # Create sidebar buttons with left alignment
        attendance_btn = ttk.Button(
            self.sidebar_frame,
            text="👤 Aretex FaceLog System",
            command=self.show_attendance_tab,
            style='T.TButton'
        )
        attendance_btn.pack(fill="x", pady=5, padx=10, anchor='w')
        attendance_btn.configure(takefocus=0)  # Remove focus ability

        export_btn = ttk.Button(
            self.sidebar_frame,
            text="📤 Export Data",
            command=self.show_export_tab,
            style='T.TButton'
        )
        export_btn.pack(fill="x", pady=5, padx=10, anchor='w')
        export_btn.configure(takefocus=0)  # Remove focus ability

        about_btn = ttk.Button(
            self.sidebar_frame,
            text="ℹ️ About",
            command=self.show_about_tab,
            style='T.TButton'
        )
        about_btn.pack(fill="x", pady=5, padx=10, anchor='w')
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
            service = get_sheets_service()
            if service is None:
                self.status_label.config(text="Google Sheets authentication failed", foreground="red")
                self.show_alert_message("Google Sheets authentication failed", "error")
                return False

            sheet = service.spreadsheets()
            SPREADSHEET_ID = "1JZBwZeWy0tk76j1PhRc3MDPyqUWd-9jT8-XEUqWwgk0"

            # First, read all existing data to check for existing entries
            result = sheet.values().get(
                spreadsheetId=SPREADSHEET_ID,
                range="Sheet1!A:E"
            ).execute()

            values = result.get('values', [])

            # Check for existing entries for this employee today
            existing_time_in = False
            existing_time_out = False
            row_to_update = None

            for i, row in enumerate(values):
                if i == 0:  # Skip header
                    continue

                # Check if same employee and same date
                if (len(row) > 0 and row[0] == data["date"] and
                        len(row) > 1 and row[1] == data["employee_id"]):

                    # Check if has time_in
                    if len(row) > 3 and row[3] and row[3].strip():
                        existing_time_in = True
                        # If this row has time_in but no time_out, it's the row to update
                        if len(row) < 5 or not row[4] or not row[4].strip():
                            row_to_update = i + 1

                    # Check if has time_out
                    if len(row) > 4 and row[4] and row[4].strip():
                        existing_time_out = True

            # For Time In action
            if data["time_in"]:
                if existing_time_in:
                    print(f"❌ {data['name']} already timed in today")
                    # Show WARNING popup (ORANGE) for duplicate
                    self.show_alert_message("You have already timed in today!", "warning")
                    return False

                # If no existing Time In, proceed to log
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
                return True

            # For Time Out action
            elif data["time_out"]:
                if existing_time_out:
                    print(f"❌ {data['name']} already timed out today")
                    # Show WARNING popup (ORANGE) for duplicate
                    self.show_alert_message("You have already timed out today!", "warning")
                    return False

                if not existing_time_in:
                    print(f"❌ {data['name']} cannot time out without time in")
                    # Show ERROR popup (RED) for no time-in
                    self.show_alert_message("Cannot Time Out - Please Time In first!", "error")
                    return False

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
                    return True
                else:
                    print(f"❌ Error: Found Time In but no row to update for {data['name']}")
                    self.status_label.config(
                        text="Error updating Time Out!",
                        foreground="red"
                    )
                    return False

        except Exception as e:
            error_msg = f"API Error: {str(e)}"
            print(f"❌ {error_msg}")
            self.status_label.config(text=error_msg, foreground="red")
            self.show_alert_message(f"System Error: {str(e)}", "error")
            return False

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
        ttk.Label(self, text="Aretex FaceLog System", font=("Arial", 18, "bold"), background="white").pack(pady=(0, 20))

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

        button_frame = tk.Frame(self, bg="white")
        button_frame.pack(pady=10)

        style = ttk.Style()
        style.configure('TimeButton.TButton',
                        font=('Arial', 14, 'bold'),
                        background='#EF8B16',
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
        """Display alert message as a popup ONLY - no text below camera"""
        colors = {
            "success": "#28a745",  # Green for successful Time In/Out
            "warning": "orange",  # Orange for duplicates
            "error": "red"  # Red for errors
        }

        # Show as popup message only
        popup = tk.Toplevel(self)
        popup.title("Attendance System")

        popup_width = 400
        popup_height = 150

        # Center over camera feed
        camera_x = self.camera_label.winfo_rootx()
        camera_y = self.camera_label.winfo_rooty()
        camera_width = self.camera_label.winfo_width()
        camera_height = self.camera_label.winfo_height()

        x = camera_x + (camera_width - popup_width) // 2
        y = camera_y + (camera_height - popup_height) // 2

        popup_color = colors.get(alert_type, "orange")
        popup.geometry(f"{popup_width}x{popup_height}+{x}+{y}")
        popup.configure(bg=popup_color)
        popup.resizable(False, False)

        # Make it modal
        popup.transient(self)
        popup.grab_set()

        # Message label
        label = tk.Label(
            popup,
            text=message,
            font=("Arial", 12, "bold"),
            fg="white",
            bg=popup_color,
            wraplength=350
        )
        label.pack(expand=True, fill="both", padx=20, pady=20)

        # Auto-close after 3 seconds
        popup.after(3000, popup.destroy)

    def clear_alert_message(self):
        """Clear the alert message - now does nothing since we removed the alert label"""
        pass  # No alert label to clear anymore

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
        # No need to clear alert message since we removed the alert label

        threading.Thread(target=self.recognize_face_loop, daemon=True).start()

    def recognize_face_loop(self):
        """Runs face recognition in a separate thread until a known face is recognized."""
        max_attempts = 20
        attempt_count = 0

        while (self.recognition_active and
               self.video_capture.isOpened() and
               attempt_count < max_attempts):

            ret, frame = self.video_capture.read()
            if not ret:
                continue

            result = recognize_face_from_frame(frame, KNOWN_FACES, KNOWN_NAMES)
            name = result['name']
            recognized = result['recognized']
            alert_message = result['alert_message']

            attempt_count += 1

            if recognized:
                if name == "Unknown":
                    # Unknown face detected
                    self.recognition_active = False
                    self.after(0, lambda: self.show_alert_message(
                        "Employee Not Recognized. Please see HR.",
                        "error"
                    ))
                    break
                elif name == "No employees loaded":
                    # No faces loaded at all
                    self.recognition_active = False
                    self.after(0, lambda: self.show_alert_message(
                        "No employee data loaded. Please add photos to 'aretex_employees' folder.",
                        "error"
                    ))
                    break
                else:
                    # Successfully recognized known employee - ONLY CALL mark_attendance
                    self.recognition_active = False
                    self.after(0, lambda: self.mark_attendance(self.recognition_mode, name))
                    break
            else:
                if alert_message:
                    # Show alert message in UI for unknown faces
                    self.recognition_active = False
                    self.after(0, lambda: self.show_alert_message(alert_message, "error"))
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
            self.after(0, lambda: self.show_alert_message(
                "Recognition timeout. Please try again.",
                "warning"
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
        # No alert message to clear anymore

    def mark_attendance(self, mode, name):
        # Check if this is a valid employee
        if not name or name == "Unknown" or name == "No employees loaded":
            self.after(0, lambda: self.show_alert_message(
                "Face Not Recognized. Please see HR.",
                "error"
            ))
            self.after(3000, lambda: self.reset_camera_status())
            return

        # Use the name directly (removed get_employee_display_name call)
        display_name = name

        # Extract employee ID from the name
        if "_" in name:
            parts = name.split("_")
            employee_id = parts[-1]
            clean_display_name = " ".join(parts[:-1])
        else:
            employee_id = name
            clean_display_name = name

        now = datetime.now()

        if mode == "in":
            success_message = f"Good morning, {clean_display_name}!"
            status_text = f"Time In for {clean_display_name}"
        else:
            success_message = f"Goodbye, {clean_display_name}! See you tomorrow!"
            status_text = f"Time Out for {clean_display_name}"

        data = {
            "date": now.strftime("%Y-%m-%d"),
            "employee_id": employee_id,
            "name": clean_display_name,
            "time_in": now.strftime("%H:%M:%S") if mode == "in" else "",
            "time_out": now.strftime("%H:%M:%S") if mode == "out" else "",
        }

        print(f"📝 Logging attendance: {data}")

        # Run the Google Sheets logging and check the result
        def log_and_check():
            success = self.log_to_google_sheets_api(data)
            if success:
                # SUCCESSFUL Time In/Out - Show GREEN popup ONLY
                # Show ONLY the popup (no additional text below camera)
                self.after(0, lambda: self.show_alert_message(success_message, "success"))
            # If success is False, the error message is already handled in log_to_google_sheets_api

        threading.Thread(target=log_and_check, daemon=True).start()


class ExportTab(tk.Frame):
    """Functional tab for data export and management."""

    def __init__(self, master, app_ref):
        super().__init__(master, bg="white")
        self.app_ref = app_ref
        self.export_manager = ExportManager()

        self.setup_ui()
        self.load_today_data()

    def setup_ui(self):
        # Main title
        ttk.Label(self, text="Export Data", font=("Arial", 18, "bold"),
                  background="white").pack(pady=20)

        # Today's Data Section
        today_frame = tk.Frame(self, bg="white", relief="groove", bd=1)
        today_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(today_frame, text="📊 Today's Attendance Records",
                  font=("Arial", 14, "bold"), background="white").pack(anchor="w", pady=(10, 5))

        # Today's date display
        today = datetime.now().strftime("%Y-%m-%d (%A)")
        ttk.Label(today_frame, text=f"Date: {today}",
                  font=("Arial", 10), background="white").pack(anchor="w")

        # Today's data display
        self.today_data_text = tk.Text(today_frame, height=8, width=80,
                                       font=("Courier", 9), wrap=tk.NONE)
        self.today_data_text.pack(fill="both", expand=True, padx=10, pady=10)

        # Scrollbars for today's data
        scrollbar_y = ttk.Scrollbar(today_frame, orient="vertical",
                                    command=self.today_data_text.yview)
        scrollbar_y.pack(side="right", fill="y")
        self.today_data_text.configure(yscrollcommand=scrollbar_y.set)

        scrollbar_x = ttk.Scrollbar(today_frame, orient="horizontal",
                                    command=self.today_data_text.xview)
        scrollbar_x.pack(side="bottom", fill="x")
        self.today_data_text.configure(xscrollcommand=scrollbar_x.set)

        # Refresh button for today's data
        refresh_btn = ttk.Button(today_frame, text="🔄 Refresh Today's Data",
                                 command=self.load_today_data)
        refresh_btn.pack(pady=5)

        # Export Controls Section
        export_frame = tk.Frame(self, bg="white", relief="groove", bd=1)
        export_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(export_frame, text="📤 Download Controls",
                  font=("Arial", 14, "bold"), background="white").pack(anchor="w", pady=(10, 5))

        # Export buttons frame
        button_frame = tk.Frame(export_frame, bg="white")
        button_frame.pack(fill="x", padx=10, pady=10)

        # Download Today's Data
        export_today_btn = ttk.Button(
            button_frame,
            text="📥 Download Today's Data (Excel)",
            command=self.download_today_data
        )
        export_today_btn.pack(side="left", padx=5)

        # Open Downloads folder button
        downloads_btn = ttk.Button(
            button_frame,
            text="📁 Open Downloads Folder",
            command=self.open_downloads_folder
        )
        downloads_btn.pack(side="left", padx=5)

        # Open Google Sheets button
        sheets_btn = ttk.Button(
            button_frame,
            text="📊 Open Google Sheets",
            command=open_google_sheets
        )
        sheets_btn.pack(side="left", padx=5)

        # Status label
        self.status_label = ttk.Label(export_frame, text="",
                                      font=("Arial", 10), background="white", wraplength=600)
        self.status_label.pack(pady=5)

        # Date Range Export Section
        range_frame = tk.Frame(self, bg="white", relief="groove", bd=1)
        range_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(range_frame, text="📅 Download by Date Range",
                  font=("Arial", 14, "bold"), background="white").pack(anchor="w", pady=(10, 5))

        # Date range controls
        range_controls = tk.Frame(range_frame, bg="white")
        range_controls.pack(fill="x", padx=10, pady=10)

        ttk.Label(range_controls, text="From:", background="white").pack(side="left")
        self.start_date = ttk.Entry(range_controls, width=12)
        self.start_date.pack(side="left", padx=5)
        self.start_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        ttk.Label(range_controls, text="To:", background="white").pack(side="left", padx=(10, 0))
        self.end_date = ttk.Entry(range_controls, width=12)
        self.end_date.pack(side="left", padx=5)
        self.end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        export_range_btn = ttk.Button(
            range_controls,
            text="📥 Download Date Range",
            command=self.download_date_range
        )
        export_range_btn.pack(side="left", padx=10)

    def load_today_data(self):
        """Load and display today's attendance data"""
        self.today_data_text.delete(1.0, tk.END)
        self.today_data_text.insert(tk.END, "Loading today's data...")

        def load_data():
            today_data, error = self.export_manager.get_today_attendance_data()

            def update_ui():
                if error:
                    self.today_data_text.delete(1.0, tk.END)
                    self.today_data_text.insert(tk.END, f"Error: {error}")
                    # REMOVED: Don't show error in status label, only show popup
                    messagebox.showerror("Error", error)
                else:
                    formatted_data = format_attendance_data(today_data)
                    self.today_data_text.delete(1.0, tk.END)
                    self.today_data_text.insert(tk.END, formatted_data)

                    record_count = len(today_data)
                    self.status_label.config(
                        text=f"Today's data loaded: {record_count} records",
                        foreground="green"
                    )
                    # Clear success message after 3 seconds
                    self.after(3000, lambda: self.status_label.config(text=""))

            self.after(0, update_ui)

        threading.Thread(target=load_data, daemon=True).start()

    def download_today_data(self):
        """Download today's data to Excel in Downloads folder"""

        def download():
            success, message = self.export_manager.export_today_to_excel_with_prompt()

            def update_ui():
                if success:
                    # REMOVED: Don't show status message for downloads
                    # Only show the popup message box
                    messagebox.showinfo("Download Successful",
                                        f"✅ Your file has been downloaded successfully!\n\n"
                                        f"Click 'Open Downloads Folder' to view your file.")
                else:
                    # REMOVED: Don't show error in status label, only show popup
                    messagebox.showerror("Download Failed", message)

            self.after(0, update_ui)

        threading.Thread(target=download, daemon=True).start()

    def download_date_range(self):
        """Download data for a specific date range to Downloads folder"""
        start_date = self.start_date.get()
        end_date = self.end_date.get()

        try:
            # Validate dates
            datetime.strptime(start_date, "%Y-%m-%d")
            datetime.strptime(end_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Please use YYYY-MM-DD format for dates")
            return

        def download():
            success, message = self.export_manager.export_date_range_with_prompt(start_date, end_date)

            def update_ui():
                if success:
                    # REMOVED: Don't show status message for downloads
                    # Only show the popup message box
                    messagebox.showinfo("Download Successful",
                                        f"✅ Your file has been downloaded successfully!\n\n"
                                        f"Click 'Open Downloads Folder' to view your file.")
                else:
                    # REMOVED: Don't show error in status label, only show popup
                    messagebox.showerror("Download Failed", message)

            self.after(0, update_ui)

        threading.Thread(target=download, daemon=True).start()

    def open_downloads_folder(self):
        """Open the Downloads folder"""

        def open_folder():
            success, message = self.export_manager.open_downloads_folder()

            def update_ui():
                if success:
                    self.status_label.config(text=message, foreground="blue")
                    # Clear message after 3 seconds
                    self.after(3000, lambda: self.status_label.config(text=""))
                else:
                    # REMOVED: Don't show error in status label, only show popup
                    messagebox.showerror("Error", message)

            self.after(0, update_ui)

        threading.Thread(target=open_folder, daemon=True).start()


if __name__ == "__main__":
    app = AttendanceApp()
    app.mainloop()
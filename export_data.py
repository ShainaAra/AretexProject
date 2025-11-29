# export_data.py
import os
import pandas as pd
from datetime import datetime
import tkinter as tk
from tkinter import filedialog
import threading
from tkinter import messagebox

# Import from your existing modules
from google_oauth import get_sheets_service
from config import GOOGLE_SHEET_URL


class ExportManager:
    def __init__(self):
        self.sheets_service = None
        self.SPREADSHEET_ID = "1JZBwZeWy0tk76j1PhRc3MDPyqUWd-9jT8-XEUqWwgk0"

    def get_downloads_folder(self):
        """Get the fixed Downloads folder path"""
        fixed_downloads_path = r"C:\Users\AretexInterns-Ara\Downloads"

        # Ensure the directory exists
        os.makedirs(fixed_downloads_path, exist_ok=True)

        return fixed_downloads_path

    def get_sheets_service(self):
        """Get or create Google Sheets service"""
        if not self.sheets_service:
            self.sheets_service = get_sheets_service()
        return self.sheets_service

    def get_all_attendance_data(self):
        """Retrieve all attendance data from Google Sheets"""
        try:
            service = self.get_sheets_service()
            if not service:
                return None, "Google Sheets authentication failed"

            # Get all data from Sheet1
            result = service.spreadsheets().values().get(
                spreadsheetId=self.SPREADSHEET_ID,
                range="Sheet1!A:E"
            ).execute()

            values = result.get('values', [])
            return values, None

        except Exception as e:
            return None, f"Error retrieving data: {str(e)}"

    def get_today_attendance_data(self):
        """Get today's attendance data"""
        all_data, error = self.get_all_attendance_data()
        if error:
            return None, error

        if not all_data:
            return [], "No attendance data found"

        # Get today's date
        today = datetime.now().strftime("%Y-%m-%d")
        today_data = []

        # Skip header row
        for row in all_data[1:]:
            if row and row[0] == today:  # Check date column
                today_data.append(row)

        return today_data, None

    def get_data_by_date_range(self, start_date, end_date):
        """Get attendance data for a specific date range"""
        all_data, error = self.get_all_attendance_data()
        if error:
            return None, error

        if not all_data:
            return [], "No attendance data found"

        filtered_data = [all_data[0]]  # Include header

        for row in all_data[1:]:
            if len(row) >= 1 and row[0]:  # Check if date exists
                try:
                    row_date = datetime.strptime(row[0], "%Y-%m-%d").date()
                    start = datetime.strptime(start_date, "%Y-%m-%d").date()
                    end = datetime.strptime(end_date, "%Y-%m-%d").date()

                    if start <= row_date <= end:
                        filtered_data.append(row)
                except ValueError:
                    continue

        return filtered_data, None

    def export_to_excel(self, data, filename=None):
        """Export data to Excel file in Downloads folder"""
        if not data:
            return False, "No data to export"

        # Get Downloads folder
        downloads_folder = self.get_downloads_folder()

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"attendance_export_{timestamp}.xlsx"
        elif not filename.endswith('.xlsx'):
            filename += '.xlsx'

        try:
            # Create full path in Downloads folder
            file_path = os.path.join(downloads_folder, filename)

            # Create DataFrame
            df = pd.DataFrame(data[1:],
                              columns=data[0] if data[0] else ['Date', 'Employee ID', 'Name', 'Time In', 'Time Out'])

            # Export to Excel
            df.to_excel(file_path, index=False)

            return True, f"Today's data downloaded successfully!"

        except Exception as e:
            return False, f"❌ Error downloading file: {str(e)}"

    def export_today_to_excel_with_prompt(self):
        """Export today's data with automatic Downloads folder selection"""
        today_data, error = self.get_today_attendance_data()
        if error:
            return False, error

        if not today_data:
            return False, "No attendance data found for today"

        # Add header to data
        header = ['Date', 'Employee ID', 'Name', 'Time In', 'Time Out']
        data_with_header = [header] + today_data

        # Generate filename with today's date
        today_str = datetime.now().strftime("%Y-%m-%d")
        filename = f"attendance_{today_str}.xlsx"

        return self.export_to_excel(data_with_header, filename)

    def export_date_range_with_prompt(self, start_date, end_date):
        """Export date range data with automatic Downloads folder selection"""
        range_data, error = self.get_data_by_date_range(start_date, end_date)
        if error:
            return False, error

        if len(range_data) <= 1:  # Only header or empty
            return False, f"No attendance data found for {start_date} to {end_date}"

        # Generate filename with date range
        filename = f"attendance_{start_date}_to_{end_date}.xlsx"

        return self.export_to_excel(range_data, filename)

    def open_downloads_folder(self):
        """Open the Downloads folder in file explorer"""
        try:
            downloads_folder = self.get_downloads_folder()
            if os.path.exists(downloads_folder):
                os.startfile(downloads_folder)  # Windows
                return True, f"📁 Downloads folder opened!"
            else:
                return False, "Downloads folder not found"
        except Exception as e:
            return False, f"Error opening Downloads folder: {str(e)}"

    def auto_create_daily_sheets(self):
        """Automatically create sheets for dates that don't have them"""
        try:
            service = self.get_sheets_service()
            if not service:
                return False, "Google Sheets authentication failed"

            # Get all data
            all_data, error = self.get_all_attendance_data()
            if error:
                return False, error

            if not all_data or len(all_data) <= 1:
                return True, "No attendance data to organize"

            # Get unique dates from data (skip header)
            dates = set()
            for row in all_data[1:]:
                if row and row[0]:
                    dates.add(row[0])

            # Get existing sheets
            spreadsheet = service.spreadsheets().get(
                spreadsheetId=self.SPREADSHEET_ID
            ).execute()

            existing_sheets = [sheet['properties']['title'] for sheet in spreadsheet.get('sheets', [])]

            created_count = 0
            for date in sorted(dates):
                sheet_title = f"Attendance_{date.replace('-', '')}"

                if sheet_title not in existing_sheets:
                    success, message = self.create_daily_sheet(date)
                    if success:
                        created_count += 1
                    else:
                        print(f"Warning: {message}")

            return True, f"Created {created_count} new daily sheets"

        except Exception as e:
            return False, f"Error auto-creating sheets: {str(e)}"

    def create_daily_sheet(self, date=None):
        """Create a new sheet for a specific date"""
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")

        sheet_title = f"Attendance_{date.replace('-', '')}"

        try:
            service = self.get_sheets_service()
            if not service:
                return False, "Google Sheets authentication failed"

            # Check if sheet already exists
            spreadsheet = service.spreadsheets().get(
                spreadsheetId=self.SPREADSHEET_ID
            ).execute()

            sheets = spreadsheet.get('sheets', [])
            for sheet in sheets:
                if sheet['properties']['title'] == sheet_title:
                    return False, f"Sheet for {date} already exists"

            # Create new sheet
            requests = [{
                'addSheet': {
                    'properties': {
                        'title': sheet_title
                    }
                }
            }]

            service.spreadsheets().batchUpdate(
                spreadsheetId=self.SPREADSHEET_ID,
                body={'requests': requests}
            ).execute()

            return True, f"Daily sheet '{sheet_title}' created successfully"

        except Exception as e:
            return False, f"Error creating daily sheet: {str(e)}"


# Utility functions for UI components
def open_google_sheets():
    """Open Google Sheets in default browser"""
    import webbrowser
    webbrowser.open(GOOGLE_SHEET_URL)


def format_attendance_data(data):
    """Format attendance data for display"""
    if not data:
        return "No data available"

    formatted = []
    for row in data:
        if len(row) >= 5:
            formatted.append(f"{row[0]} | {row[2]} | IN: {row[3]} | OUT: {row[4]}")
        elif len(row) >= 4:
            formatted.append(f"{row[0]} | {row[2]} | IN: {row[3]} | OUT: -")

    return "\n".join(formatted) if formatted else "No records found"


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
                self.status_label.config(text=message, foreground="red")
                messagebox.showerror("Error", message)
                # Clear error message after 3 seconds
                self.after(3000, lambda: self.status_label.config(text=""))

        self.after(0, update_ui)

    threading.Thread(target=open_folder, daemon=True).start()
# employee_data.py
EMPLOYEE_DATA = {
    "EMP001": {"name": "Jamie Malvar", "position": "Manager"},
    "EMP002": {"name": "Shaina Queturas", "position": "Developer"},
    "EMP003": {"name": "Alex Balaan", "position": "Web Developer"},
    "EMP004": {"name": "Shaina Queturas", "position": "IT"},
    # Add more employees as needed
}

def get_employee_display_name(emp_id):
    """Convert EMP001 to 'John Doe (Manager)' for display"""
    if emp_id in EMPLOYEE_DATA:
        emp = EMPLOYEE_DATA[emp_id]
        return f"{emp['name']} - {emp['position']}"
    return emp_id  # Return original ID if not found
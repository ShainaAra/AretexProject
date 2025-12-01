A Face Recognition-Based Attendance System for the Employees of Aretex

**What is this project about?**
Automatically identify employees using their facial features
Record clock-in and clock-out times in real-time
Store attendance data directly to Google Sheets
Generate exportable reports for management


**Features**
Facial Recognition Attendance
- Real-time face detection and recognition
- Supports multiple employees simultaneously
- High accuracy with confidence scoring
- Automatic employee identification
  
Smart Time Tracking
- One-click "Time In" and "Time Out" functionality
- Prevents duplicate entries (can't clock in twice per day)
- Validates time-out only after time-in
- Real-time status updates
  
Data Management & Export 
- Today's Attendance View:
    - Live display of current day will be record
- Excel Export:
    - HR can Downlaod attendance data in spreadsheet format and can see the downloaded file in the file manager
- Date Range Filtering:
    - Export data for specific date.
- Google Sheets Integration
    - Automatic cloud sychornization.
      
User-Friendly Interface
- A Modern, intuitive GUI with sidebar navigation
- Live camera feed with face detection overlay
- Responsive design that maximizes screen space
- Color-coded alert system (Green=Success, Orange=Warning, Red=Error)

Security & Validation
- It Prevents unauthorized access (only recognized employees)
- Duplicate entry protection
- Data validation rules
- Secure Google OAuth authentication



**Software & Technologies Used**
Programming Languages
- Python 3.10 version
  
Computer Vision & AI as well as GUI Framework
- Tkinter which is a built-in python GUI toolkit. 
- ttk which is a module that provides access to the Tk themed widget set.

Cloud Integration
- Google Sheets for Data Storage
- Google OAuth 2.0 for Secure Authentication
  
Data Processing
- Pandas for the data manipulating and excel export
  
File Management
- OS Module which is a file system operations was used. 
- Date Time for time and data handling as well.
  
Additional Libraries
- Authlib to support for JSON Web Tokens(JWT).



**How it Works?**

Setup: Employee photos are stored in aretex_employees/ folder
Authentication: Users complete Google OAuth login once
Recognition: System detects faces and matches against known employees
Logging: Attendance data is automatically saved to Google Sheets
Reporting: Managers can export data to Excel for analysis



**Core Facial Recognition Stack:**
- dlib: Provides machine learning algorithms for face detection
- face_recognition: Simplified wrapper around dlib for easy face recognition
- OpenCV: Handles camera input and image processing
- CMake: Required to compile dlib's C++ code



**Application Infrastructure**
- Pillow: Image manipulation for the GUI
- pandas: Data processing for Excel exports
- Google APIs: Cloud synchronization with Sheets





**Demo for Aretex FaceLog System**
https://www.canva.com/design/DAGm08A61Bc/xVGxuLaicTLJV4OUffyVrg/edit?utm_content=DAGm08A61Bc&utm_campaign=designshare&utm_medium=link2&utm_source=sharebutton






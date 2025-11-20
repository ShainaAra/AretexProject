from google_oauth import get_sheets_service
import os

if not os.path.exists("token.json"):
    print("Opening browser for Google OAuth login...")
    get_sheets_service()  # This triggers OAuth flow and saves token.json
    print("Login complete. token.json created.")
else:
    print("token.json already exists. Google Sheets logging is ready.")

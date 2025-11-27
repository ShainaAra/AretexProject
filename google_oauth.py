from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get OAuth credentials from .env file
CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

# MINIMAL SCOPES - Only what's absolutely necessary
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
TOKEN_PATH = "token.json"

def get_sheets_service():
    # Validate that credentials are loaded
    if not CLIENT_ID or not CLIENT_SECRET:
        print("❌ Error: Google OAuth credentials not found in .env file")
        print("   Make sure GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are set in your .env file")
        return None

    creds = None

    # Load saved token if it exists
    if os.path.exists(TOKEN_PATH):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
            print("✅ Loaded existing token")
        except Exception as e:
            print(f"❌ Error loading token: {e}")
            # Delete corrupted token
            if os.path.exists(TOKEN_PATH):
                os.remove(TOKEN_PATH)
            creds = None

    # If no token or invalid → start login
    if not creds or not creds.valid:
        print("🔐 Starting OAuth authentication...")
        try:
            flow = InstalledAppFlow.from_client_config(
                {
                    "installed": {
                        "client_id": CLIENT_ID,
                        "client_secret": CLIENT_SECRET,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"]
                    }
                },
                SCOPES
            )

            creds = flow.run_local_server(port=0, open_browser=True)

            # Save the token
            with open(TOKEN_PATH, "w") as token_file:
                token_file.write(creds.to_json())
            print("✅ Authentication successful! Token saved.")

        except Exception as e:
            print(f"❌ Authentication failed: {e}")
            return None

    # Return Sheets API service
    try:
        service = build("sheets", "v4", credentials=creds)
        print("✅ Google Sheets service created successfully")
        return service
    except Exception as e:
        print(f"❌ Error building Sheets service: {e}")
        return None


# Optional: Add a function to validate environment setup
def check_environment():
    """Check if all required environment variables are present"""
    required_vars = ['GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET']
    missing = []

    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)

    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
        print("   Please add them to your .env file")
        return False
    else:
        print("✅ All required environment variables are set")
        return True


# You can call this at the start of your application
if __name__ == "__main__":
    check_environment()
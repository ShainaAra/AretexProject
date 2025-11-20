# # google_oauth.py
# CLIENT_ID = "338720366048-0gjbcijmbvfu69d0fdb7l7t8emgs20pg.apps.googleusercontent.com"
# CLIENT_SECRET = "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"
# REDIRECT_URI = "http://localhost:8080/"
# SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
#

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import os

CLIENT_ID = "338720366048-0gjbcijmbvfu69d0fdb7l7t8emgs20pg.apps.googleusercontent.com"
CLIENT_SECRET = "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"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# Path to store the user's access/refresh token
TOKEN_PATH = "token.json"

def get_sheets_service():
    creds = None

    # Load saved token if it exists
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    # If no token or invalid → start login
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_config(
            {
                "installed": {
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost"]
                }
            },
            SCOPES
        )

        creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, "w") as token_file:
            token_file.write(creds.to_json())

    # Return Sheets API service
    return build("sheets", "v4", credentials=creds)

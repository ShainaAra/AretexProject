from authlib.integrations.requests_client import OAuth2Session
import os
from dotenv import load_dotenv
import json
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

# Load environment variables from .env file
load_dotenv()

# Get OAuth credentials from .env file
CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

# OAuth configuration
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
TOKEN_PATH = "token.json"
REDIRECT_PORT = 8080
REDIRECT_URI = f"http://localhost:{REDIRECT_PORT}"

# Google OAuth endpoints
AUTHORIZATION_BASE_URL = "https://accounts.google.com/o/oauth2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"


def get_sheets_service():
    # Validate that credentials are loaded
    if not CLIENT_ID or not CLIENT_SECRET:
        print("❌ Error: Google OAuth credentials not found in .env file")
        print("   Make sure GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET are set in your .env file")
        return None

    # Try to use existing token with googleapiclient first (for compatibility)
    creds = None
    if os.path.exists(TOKEN_PATH):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
            print("✅ Loaded existing token with googleapiclient")

            # Test if token is valid
            service = build("sheets", "v4", credentials=creds)
            # Simple test call
            service.spreadsheets().get(spreadsheetId="1JZBwZeWy0tk76j1PhRc3MDPyqUWd-9jT8-XEUqWwgk0").execute()
            print("✅ Token is valid")
            return service

        except Exception as e:
            print(f"❌ Error with existing token: {e}")
            # Token is invalid, delete it and reauthenticate
            if os.path.exists(TOKEN_PATH):
                os.remove(TOKEN_PATH)
            creds = None

    # If no valid token, start OAuth flow with authlib
    print("🔐 Starting OAuth authentication with Authlib...")
    try:
        # Create OAuth2 client
        client = OAuth2Session(
            CLIENT_ID,
            CLIENT_SECRET,
            scope=SCOPES,
            redirect_uri=REDIRECT_URI
        )

        # Start local server to handle redirect
        authorization_url, state = client.create_authorization_url(AUTHORIZATION_BASE_URL)

        # Create a simple HTTP server to handle the redirect
        class OAuthHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if 'code' in self.path:
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    self.wfile.write(b"""
                        <html>
                            <body>
                                <h2>Authentication successful!</h2>
                                <p>You can close this window and return to the application.</p>
                            </body>
                        </html>
                    """)

                    # Extract authorization code from URL
                    query_params = self.path.split('?')[1]
                    params = dict(param.split('=') for param in query_params.split('&') if '=' in param)
                    auth_code = params.get('code')

                    # Store auth code for the main thread
                    self.server.auth_code = auth_code
                    self.server.state = params.get('state')

            def log_message(self, format, *args):
                pass  # Suppress server logs

        server = HTTPServer(('localhost', REDIRECT_PORT), OAuthHandler)
        server.auth_code = None
        server.state = None

        # Start server in a thread
        server_thread = threading.Thread(target=server.handle_request)
        server_thread.daemon = True
        server_thread.start()

        # Open browser for authentication
        print(f"📋 Please authorize the application in your browser...")
        webbrowser.open(authorization_url)

        # Wait for the authentication to complete
        server_thread.join(timeout=120)  # Wait up to 2 minutes

        if server.auth_code:
            # Fetch token using authorization code
            token = client.fetch_token(
                TOKEN_URL,
                authorization_response=f"{REDIRECT_URI}?code={server.auth_code}&state={server.state}",
                client_secret=CLIENT_SECRET
            )

            # Convert authlib token to googleapiclient format
            google_token = {
                "token": token['access_token'],
                "refresh_token": token.get('refresh_token'),
                "token_uri": TOKEN_URL,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "scopes": SCOPES,
                "expiry": token.get('expires_at')
            }

            # Save the token in googleapiclient format
            with open(TOKEN_PATH, "w") as token_file:
                json.dump(google_token, token_file)
            print("✅ Authentication successful! Token saved.")

            # Create service with the new token
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
            service = build("sheets", "v4", credentials=creds)
            print("✅ Google Sheets service created successfully")
            return service

        else:
            print("❌ Authentication failed: No authorization code received")
            return None

    except Exception as e:
        print(f"❌ Authentication failed: {e}")
        return None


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


if __name__ == "__main__":
    check_environment()
# Google Drive API - Web Application Setup

## Google Cloud Console Setup for Web Application

1. **Go to Google Cloud Console**: https://console.cloud.google.com/
2. **Create/Select Project**: Create a new project or select existing one
3. **Enable Google Drive API**:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Google Drive API"
   - Click "Enable"

4. **Create Web Application Credentials**:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth 2.0 Client IDs"
   - Choose **"Web application"** (NOT Desktop application)
   - Give it a name (e.g., "Drive Web App")

5. **Configure Redirect URIs**:
   Add these authorized redirect URIs:
   - `http://localhost:5000/callback` (for local development)
   - `http://127.0.0.1:5000/callback` (alternative localhost)
   - Add your production domain when deploying (e.g., `https://yourdomain.com/callback`)

6. **Download Credentials**:
   - Click "Create" then download the JSON file
   - Save as `credentials.json` in your project directory

## Installation & Usage

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the web application**:
   ```bash
   python web_app_example.py
   ```

3. **Access the app**:
   - Open browser to http://localhost:5000
   - Click "Login with Google Drive"
   - Complete OAuth flow
   - View your Drive files

## Web Application Flow

1. **User visits `/login`** → Redirected to Google OAuth
2. **User authorizes** → Google redirects to `/callback` with auth code
3. **App exchanges code for tokens** → Stores credentials
4. **User can access `/files`** → View Drive files
5. **API endpoint `/api/files`** → JSON response for AJAX calls

## Production Deployment

- Change `app.secret_key` to a secure random value
- Update redirect URIs in Google Cloud Console for your domain
- Use HTTPS in production
- Consider using environment variables for sensitive config
- Implement proper session management and security headers

## Key Differences from Desktop App

- Uses `Flow` instead of `InstalledAppFlow`
- Requires explicit redirect URI configuration
- Handles OAuth callback via web endpoint
- Stores authentication state in web sessions
- Supports multiple concurrent users
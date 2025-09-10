#!/usr/bin/env python3
"""
Web Application Example for Google Drive API
Demonstrates how to use the GoogleDriveClient in a web application context
"""

from flask import Flask, request, redirect, session, url_for, jsonify
import secrets
from google_drive_client import GoogleDriveClient

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # Change this in production

# Initialize the Google Drive client
drive_client = GoogleDriveClient(redirect_uri='http://127.0.0.1:5000/callback')

@app.route('/')
def index():
    """Home page with login link"""
    return '''
    <h1>Google Drive Web App</h1>
    <p><a href="/login">Login with Google Drive</a></p>
    <p><a href="/files">View Files</a> (requires authentication)</p>
    <p><a href="/test">Test Route</a></p>
    '''

@app.route('/test')
def test():
    """Simple test route"""
    return "Flask is working! Session ID: " + str(session.get('_id', 'none'))

@app.route('/login')
def login():
    """Initiate Google OAuth flow"""
    try:
        auth_url, state = drive_client.get_authorization_url()
        session['oauth_state'] = state
        return redirect(auth_url)
    except Exception as e:
        return f"Error initiating login: {e}", 500

@app.route('/callback')
def callback():
    """Handle OAuth callback"""
    print(f"=== CALLBACK ROUTE HIT ===")
    print(f"Callback received - URL: {request.url}")
    print(f"Request args: {dict(request.args)}")
    print(f"Session state: {session.get('oauth_state')}")
    print(f"Session contents: {dict(session)}")
    
    try:
        # Get authorization code from callback
        code = request.args.get('code')
        state = request.args.get('state')
        error = request.args.get('error')
        
        print(f"Code: {code[:20] if code else None}...")
        print(f"State: {state}")
        print(f"Error: {error}")
        
        if error:
            return f"Authorization error: {error}", 400
        
        if not code:
            return "No authorization code received", 400
        
        # Verify state
        stored_state = session.get('oauth_state')
        if state != stored_state:
            return f"Invalid state parameter. Received: {state}, Expected: {stored_state}", 400
        
        print("State verification passed, attempting authentication...")
        
        # Complete authentication
        service = drive_client.authenticate_with_code(code, state)
        
        if service:
            session['authenticated'] = True
            print("Authentication successful, redirecting to files")
            return redirect(url_for('files'))
        else:
            return "Authentication failed - service is None", 500
            
    except Exception as e:
        print(f"Exception in callback: {e}")
        import traceback
        traceback.print_exc()
        return f"Callback error: {e}", 500

@app.route('/files')
def files():
    """Display user's Google Drive files"""
    if not session.get('authenticated'):
        return redirect(url_for('login'))
    
    try:
        # Try to use existing authentication
        service = drive_client.authenticate()
        if not service:
            # Need to re-authenticate
            session['authenticated'] = False
            return redirect(url_for('login'))
        
        # Get files from Drive
        files = drive_client.list_files(page_size=20)
        
        # Create HTML response
        html = '<h1>Your Google Drive Files</h1>'
        html += f'<p>Found {len(files)} files:</p><ul>'
        
        for file in files:
            html += f'<li><strong>{file["name"]}</strong> (ID: {file["id"]})</li>'
        
        html += '</ul>'
        html += '<p><a href="/">Home</a> | <a href="/logout">Logout</a></p>'
        
        return html
        
    except Exception as e:
        return f"Error retrieving files: {e}", 500

@app.route('/api/files')
def api_files():
    """API endpoint to get files as JSON"""
    if not session.get('authenticated'):
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        service = drive_client.authenticate()
        if not service:
            return jsonify({'error': 'Authentication required'}), 401
        
        files = drive_client.list_files(page_size=50)
        return jsonify({'files': files})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("Starting Google Drive Web App...")
    print("Make sure your OAuth2 redirect URI is set to: http://127.0.0.1:5000/callback")
    app.run(debug=True, host='127.0.0.1', port=5000)
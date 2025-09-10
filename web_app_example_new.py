#!/usr/bin/env python3
"""
Web Application Example for Google Drive API
Demonstrates how to use the GoogleDriveClient in a web application context
"""

from flask import Flask, request, redirect, session, url_for, jsonify
import secrets
import json
import hmac
import hashlib
import threading
import time
from datetime import datetime
from google_drive_client import GoogleDriveClient

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # Change this in production

# Initialize the Google Drive client
drive_client = GoogleDriveClient(redirect_uri='http://127.0.0.1:5000/callback')

# Store for notifications (in production, use a database)
notifications = []
active_webhooks = {}

# Polling state
polling_active = False
polling_thread = None
last_page_token = None

@app.route('/')
def index():
    """Home page with login link"""
    auth_status = "✓ Authenticated" if session.get('authenticated') else "✗ Not authenticated"
    monitoring_status = "✓ Active" if polling_active else "✗ Inactive"
    
    return f'''
    <h1>Google Drive Web App with Notifications</h1>
    <p><strong>Authentication:</strong> {auth_status}</p>
    <p><strong>Monitoring:</strong> {monitoring_status}</p>
    <hr>
    <h2>Authentication</h2>
    <p><a href="/login">Login with Google Drive</a></p>
    <p><a href="/files">View Files</a> (requires authentication)</p>
    <p><a href="/clear-token">Clear Token & Re-authenticate</a></p>
    
    <h2>File Monitoring (No External URLs Required)</h2>
    <p><a href="/start-monitoring">Start Monitoring</a> - Monitor Drive changes every 30 seconds</p>
    <p><a href="/stop-monitoring">Stop Monitoring</a></p>
    <p><a href="/notifications">View Notifications</a></p>
    
    <h2>Webhook Setup (Requires Public URL)</h2>
    <p><a href="/setup-webhook">Setup Webhook</a> (requires ngrok or public server)</p>
    
    <hr>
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
        print("=== FILES ROUTE ===")
        print(f"Session authenticated: {session.get('authenticated')}")
        
        # Try to use existing authentication
        service = drive_client.authenticate()
        if not service:
            print("Authentication failed, redirecting to login")
            # Need to re-authenticate
            session['authenticated'] = False
            return redirect(url_for('login'))
        
        print("Authentication successful, fetching files...")
        
        # Get files from Drive
        files = drive_client.list_files(page_size=20)
        
        print(f"Retrieved {len(files)} files")
        
        # Create HTML response
        html = '<h1>Your Google Drive Files</h1>'
        html += f'<p>Found {len(files)} files:</p><ul>'
        
        for file in files:
            html += f'<li><strong>{file["name"]}</strong> (ID: {file["id"]})</li>'
        
        html += '</ul>'
        html += '<p><a href="/">Home</a> | <a href="/logout">Logout</a></p>'
        
        return html
        
    except Exception as e:
        print(f"Exception in files route: {e}")
        import traceback
        traceback.print_exc()
        
        # Check if it's a refresh token issue
        if "refresh_token" in str(e).lower():
            # Clear session and redirect to re-authenticate
            session.clear()
            return f'''
            <h1>Authentication Issue</h1>
            <p>Error: {e}</p>
            <p>This usually happens when the refresh token is missing. Please re-authenticate.</p>
            <p><a href="/login">Login Again</a></p>
            <p><a href="/clear-token">Clear Token and Login</a></p>
            '''
        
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

@app.route('/webhook', methods=['POST'])
def webhook():
    """Handle Google Drive webhook notifications"""
    print(f"=== WEBHOOK RECEIVED ===")
    print(f"Headers: {dict(request.headers)}")
    print(f"Data: {request.get_data()}")
    
    # Get webhook headers
    channel_id = request.headers.get('X-Goog-Channel-ID')
    resource_id = request.headers.get('X-Goog-Resource-ID')
    resource_state = request.headers.get('X-Goog-Resource-State')
    
    print(f"Channel ID: {channel_id}")
    print(f"Resource ID: {resource_id}")
    print(f"Resource State: {resource_state}")
    
    # Store notification
    notification = {
        'timestamp': datetime.now().isoformat(),
        'channel_id': channel_id,
        'resource_id': resource_id,
        'resource_state': resource_state,
        'headers': dict(request.headers)
    }
    
    notifications.append(notification)
    
    # Keep only last 50 notifications
    if len(notifications) > 50:
        notifications.pop(0)
    
    print(f"Stored notification. Total notifications: {len(notifications)}")
    
    return '', 200

@app.route('/setup-webhook')
def setup_webhook():
    """Set up webhook for Google Drive notifications"""
    if not session.get('authenticated'):
        return redirect(url_for('login'))
    
    try:
        service = drive_client.authenticate()
        if not service:
            session['authenticated'] = False
            return redirect(url_for('login'))
        
        # Use ngrok URL or your public URL here
        # For local testing, you'll need to use a service like ngrok
        webhook_url = 'https://your-ngrok-url.ngrok.io/webhook'  # Replace with your actual URL
        
        result = drive_client.setup_webhook(webhook_url)
        
        # Store webhook info
        active_webhooks[result['id']] = {
            'channel_id': result['id'],
            'resource_id': result['resourceId'],
            'expiration': result.get('expiration'),
            'created': datetime.now().isoformat()
        }
        
        return f'''
        <h1>Webhook Setup Successful!</h1>
        <p><strong>Channel ID:</strong> {result['id']}</p>
        <p><strong>Resource ID:</strong> {result['resourceId']}</p>
        <p><strong>Expiration:</strong> {result.get('expiration')}</p>
        <p><strong>Webhook URL:</strong> {webhook_url}</p>
        <p><em>Note: Make sure your webhook URL is publicly accessible!</em></p>
        <p><a href="/">Home</a> | <a href="/notifications">View Notifications</a></p>
        '''
        
    except Exception as e:
        return f"Error setting up webhook: {e}", 500

@app.route('/notifications')
def view_notifications():
    """View received notifications"""
    monitoring_status = "Active" if polling_active else "Inactive"
    
    html = f'<h1>Google Drive Notifications</h1>'
    html += f'<p><strong>Monitoring Status:</strong> {monitoring_status}</p>'
    html += f'<p><strong>Total notifications:</strong> {len(notifications)}</p>'
    
    if notifications:
        html += '<h2>Recent Notifications:</h2>'
        for i, notif in enumerate(reversed(notifications[-10:])):  # Show last 10
            html += f'<div style="border: 1px solid #ccc; margin: 10px; padding: 10px;">'
            html += f'<h3>Notification #{len(notifications) - i}</h3>'
            html += f'<p><strong>Timestamp:</strong> {notif["timestamp"]}</p>'
            
            if notif.get('type') == 'polling':
                # Polling notification
                html += f'<p><strong>Type:</strong> File Change (Polling)</p>'
                html += f'<p><strong>File Name:</strong> {notif.get("file_name", "Unknown")}</p>'
                html += f'<p><strong>File ID:</strong> {notif.get("file_id", "Unknown")}</p>'
                html += f'<p><strong>File Type:</strong> {notif.get("file_type", "Unknown")}</p>'
                if notif.get('created_time'):
                    html += f'<p><strong>Created:</strong> {notif["created_time"]}</p>'
                if notif.get('modified_time'):
                    html += f'<p><strong>Modified:</strong> {notif["modified_time"]}</p>'
            else:
                # Webhook notification
                html += f'<p><strong>Type:</strong> Webhook</p>'
                html += f'<p><strong>Channel ID:</strong> {notif.get("channel_id", "N/A")}</p>'
                html += f'<p><strong>Resource State:</strong> {notif.get("resource_state", "N/A")}</p>'
                html += f'<p><strong>Resource ID:</strong> {notif.get("resource_id", "N/A")}</p>'
            
            html += '</div>'
    else:
        html += '<p>No notifications received yet.</p>'
        html += '<p>Try <a href="/start-monitoring">starting monitoring</a> and then add a file to your Google Drive!</p>'
    
    html += f'''
    <p>
        <a href="/">Home</a> | 
        <a href="/start-monitoring">Start Monitoring</a> | 
        <a href="/stop-monitoring">Stop Monitoring</a>
    </p>
    '''
    
    return html

@app.route('/api/notifications')
def api_notifications():
    """API endpoint to get notifications as JSON"""
    return jsonify({
        'total': len(notifications),
        'notifications': notifications[-20:]  # Return last 20
    })

@app.route('/stop-webhook/<channel_id>')
def stop_webhook(channel_id):
    """Stop a specific webhook"""
    if not session.get('authenticated'):
        return redirect(url_for('login'))
    
    try:
        webhook_info = active_webhooks.get(channel_id)
        if not webhook_info:
            return "Webhook not found", 404
        
        service = drive_client.authenticate()
        if not service:
            session['authenticated'] = False
            return redirect(url_for('login'))
        
        drive_client.stop_webhook(channel_id, webhook_info['resource_id'])
        
        # Remove from active webhooks
        del active_webhooks[channel_id]
        
        return f"Webhook {channel_id} stopped successfully. <a href='/'>Home</a>"
        
    except Exception as e:
        return f"Error stopping webhook: {e}", 500

@app.route('/clear-token')
def clear_token():
    """Clear stored token and session for fresh authentication"""
    import os
    
    # Clear session
    session.clear()
    
    # Remove token file if it exists
    token_file = 'token.json'
    if os.path.exists(token_file):
        os.remove(token_file)
        message = "Token file and session cleared."
    else:
        message = "Session cleared (no token file found)."
    
    return f'''
    <h1>Authentication Reset</h1>
    <p>{message}</p>
    <p><a href="/login">Login with Google Drive</a></p>
    <p><a href="/">Home</a></p>
    '''

def poll_drive_changes():
    """Background thread to poll for Google Drive changes"""
    global polling_active, last_page_token
    
    print("Starting Google Drive polling...")
    
    while polling_active:
        try:
            service = drive_client.authenticate()
            if not service:
                print("Authentication failed in polling thread")
                time.sleep(30)
                continue
            
            if not last_page_token:
                # Get initial page token
                last_page_token = drive_client.get_start_page_token()
                print(f"Got initial page token: {last_page_token}")
                time.sleep(10)  # Wait before first check
                continue
            
            # Check for changes
            result = drive_client.monitor_changes_since_token(last_page_token)
            
            if result and result['changes']:
                print(f"Found {len(result['changes'])} changes")
                
                for change in result['changes']:
                    file_info = change.get('file', {})
                    
                    # Skip trashed files
                    if file_info.get('trashed'):
                        continue
                    
                    # Create notification
                    notification = {
                        'timestamp': datetime.now().isoformat(),
                        'type': 'polling',
                        'change_type': 'file_change',
                        'file_id': change.get('fileId'),
                        'file_name': file_info.get('name', 'Unknown'),
                        'file_type': file_info.get('mimeType', 'Unknown'),
                        'created_time': file_info.get('createdTime'),
                        'modified_time': file_info.get('modifiedTime')
                    }
                    
                    notifications.append(notification)
                    print(f"Added notification for file: {file_info.get('name')}")
                
                # Keep only last 50 notifications
                if len(notifications) > 50:
                    notifications[:] = notifications[-50:]
                
                # Update page token
                last_page_token = result['nextPageToken']
            
            # Poll every 30 seconds
            time.sleep(30)
            
        except Exception as e:
            print(f"Error in polling thread: {e}")
            time.sleep(60)  # Wait longer on error

@app.route('/start-monitoring')
def start_monitoring():
    """Start monitoring Google Drive for changes using polling"""
    global polling_active, polling_thread
    
    if not session.get('authenticated'):
        return redirect(url_for('login'))
    
    try:
        service = drive_client.authenticate()
        if not service:
            session['authenticated'] = False
            return redirect(url_for('login'))
        
        if polling_active:
            return '''
            <h1>Monitoring Already Active</h1>
            <p>Google Drive monitoring is already running.</p>
            <p><a href="/stop-monitoring">Stop Monitoring</a></p>
            <p><a href="/notifications">View Notifications</a></p>
            <p><a href="/">Home</a></p>
            '''
        
        # Start polling
        polling_active = True
        polling_thread = threading.Thread(target=poll_drive_changes, daemon=True)
        polling_thread.start()
        
        return '''
        <h1>Monitoring Started!</h1>
        <p>Your Google Drive is now being monitored for changes.</p>
        <p>The app will check for new files every 30 seconds.</p>
        <p><strong>Try it:</strong> Add, modify, or delete a file in your Google Drive and check notifications in a minute.</p>
        <p><a href="/notifications">View Notifications</a></p>
        <p><a href="/stop-monitoring">Stop Monitoring</a></p>
        <p><a href="/">Home</a></p>
        '''
        
    except Exception as e:
        return f"Error starting monitoring: {e}", 500

@app.route('/stop-monitoring')
def stop_monitoring():
    """Stop monitoring Google Drive changes"""
    global polling_active
    
    polling_active = False
    
    return '''
    <h1>Monitoring Stopped</h1>
    <p>Google Drive monitoring has been stopped.</p>
    <p><a href="/start-monitoring">Start Monitoring</a></p>
    <p><a href="/">Home</a></p>
    '''

@app.route('/logout')
def logout():
    """Logout user"""
    global polling_active
    polling_active = False  # Stop polling when user logs out
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("Starting Google Drive Web App...")
    print("Make sure your OAuth2 redirect URI is set to: http://127.0.0.1:5000/callback")
    app.run(debug=True, host='127.0.0.1', port=5000)
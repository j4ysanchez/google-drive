#!/usr/bin/env python3
"""
Helper script to diagnose and fix OAuth2 redirect URI issues
"""

import json
import os

def check_credentials_file():
    """Check the credentials.json file and provide setup guidance"""
    
    if not os.path.exists('credentials.json'):
        print("❌ credentials.json not found!")
        return False
    
    try:
        with open('credentials.json', 'r') as f:
            creds = json.load(f)
        
        # Check if it's the right format
        if 'installed' in creds:
            client_info = creds['installed']
            print("✅ Found desktop application credentials")
        elif 'web' in creds:
            client_info = creds['web']
            print("✅ Found web application credentials")
            print("For web applications, you need to manually configure redirect URIs")
        else:
            print("❌ Invalid credentials format")
            return False
        
        # Check redirect URIs
        redirect_uris = client_info.get('redirect_uris', [])
        print(f"\n📋 Current redirect URIs: {redirect_uris}")
        
        # Check if localhost URIs are present
        localhost_uris = [uri for uri in redirect_uris if 'localhost' in uri or '127.0.0.1' in uri]
        
        if localhost_uris:
            print("✅ Localhost redirect URIs found")
            return True
        else:
            print("❌ No localhost redirect URIs found")
            print_fix_instructions()
            return False
            
    except json.JSONDecodeError:
        print("❌ Invalid JSON in credentials.json")
        return False
    except Exception as e:
        print(f"❌ Error reading credentials: {e}")
        return False

def print_setup_instructions():
    """Print instructions for setting up OAuth2 credentials correctly"""
    print("\n" + "="*60)
    print("🔧 GOOGLE CLOUD CONSOLE SETUP INSTRUCTIONS")
    print("="*60)
    print("""
1. Go to Google Cloud Console: https://console.cloud.google.com/
2. Select your project (or create a new one)
3. Enable the Google Drive API:
   - Go to "APIs & Services" > "Library"
   - Search for "Google Drive API"
   - Click "Enable"

4. Create OAuth2 Credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth 2.0 Client IDs"
   - Choose "Desktop application" (NOT Web application)
   - Give it a name (e.g., "Python Drive Client")
   - Click "Create"

5. Download the credentials:
   - Click the download button next to your new credential
   - Save as "credentials.json" in your project directory

6. The redirect URIs should automatically include:
   - http://localhost:5000/
   - urn:ietf:wg:oauth:2.0:oob
""")

def print_fix_instructions():
    """Print instructions for fixing redirect URI issues"""
    print("\n" + "="*60)
    print("🔧 FIX REDIRECT URI MISMATCH")
    print("="*60)
    print("""
Your OAuth2 client needs these redirect URIs:

1. Go to Google Cloud Console: https://console.cloud.google.com/
2. Navigate to "APIs & Services" > "Credentials"
3. Click on your OAuth 2.0 Client ID
4. In "Authorized redirect URIs", add these URIs:
   - http://localhost:5000/
   - http://127.0.0.1:5000/
   - urn:ietf:wg:oauth:2.0:oob

5. Click "Save"
6. Wait a few minutes for changes to propagate
7. Try running your script again

Alternative: Use console flow (no browser required):
- The updated script will automatically fallback to console flow
- You'll get a URL to visit manually and paste back the code
""")

def main():
    print("Google Drive OAuth2 Setup Checker")
    print("="*40)
    
    if check_credentials_file():
        print("\n✅ Your credentials.json looks good!")
        print("If you're still getting redirect_uri_mismatch:")
        print("1. Make sure you're using 'Desktop application' type credentials")
        print("2. Check that localhost:8080 is in your authorized redirect URIs")
        print("3. Wait a few minutes after making changes in Google Cloud Console")
    else:
        print("\n❌ Please fix your OAuth2 setup and try again")

if __name__ == '__main__':
    main()
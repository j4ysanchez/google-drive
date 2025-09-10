#!/usr/bin/env python3
"""
Google Drive API Client
A minimal script to connect and interact with Google Drive API
"""

import os
import json
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Scopes required for Google Drive API
SCOPES = ['https://www.googleapis.com/auth/drive']

import uuid
import time

class GoogleDriveClient:
    def __init__(self, credentials_file='credentials.json', token_file='token.json', redirect_uri=None):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.redirect_uri = redirect_uri or 'http://localhost:5000/callback'
        self.service = None
        
    def get_authorization_url(self):
        """Get the authorization URL for web application flow"""
        flow = Flow.from_client_secrets_file(
            self.credentials_file,
            scopes=SCOPES,
            redirect_uri=self.redirect_uri
        )
        
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'  # Force consent screen to ensure refresh token
        )
        
        # Store state for verification
        self.state = state
        return authorization_url, state
    
    def authenticate_with_code(self, authorization_code, state=None):
        """Complete authentication using authorization code from web flow"""
        print(f"Authenticating with code: {authorization_code[:20]}...")
        print(f"Using redirect URI: {self.redirect_uri}")
        print(f"State: {state}")
        
        # Verify state if provided
        if state and hasattr(self, 'state') and state != self.state:
            raise ValueError(f"Invalid state parameter. Expected: {self.state}, Got: {state}")
        
        try:
            flow = Flow.from_client_secrets_file(
                self.credentials_file,
                scopes=SCOPES,
                redirect_uri=self.redirect_uri,
                state=state
            )
            
            print("Flow created successfully, fetching token...")
            
            # Exchange authorization code for credentials
            flow.fetch_token(code=authorization_code)
            creds = flow.credentials
            
            print("Token fetched successfully, checking refresh token...")
            print(f"Has refresh token: {creds.refresh_token is not None}")
            
            # Verify we have a refresh token
            if not creds.refresh_token:
                print("WARNING: No refresh token received. This may cause authentication issues.")
                print("Try clearing your browser cookies for accounts.google.com and re-authenticating.")
            
            # Save credentials for future use
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
            
            print("Building Drive service...")
            self.service = build('drive', 'v3', credentials=creds)
            print("Authentication completed successfully!")
            
            return self.service
            
        except Exception as e:
            print(f"Error in authenticate_with_code: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def authenticate(self):
        """Authenticate using existing token or prompt for web flow"""
        creds = None
        
        # Load existing token
        if os.path.exists(self.token_file):
            try:
                creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
                print(f"Loaded credentials from {self.token_file}")
                print(f"Has refresh token: {creds.refresh_token is not None}")
            except Exception as e:
                print(f"Error loading credentials: {e}")
                # Delete corrupted token file
                os.remove(self.token_file)
                return None
        
        # Check if credentials are valid
        if creds and creds.valid:
            self.service = build('drive', 'v3', credentials=creds)
            return self.service
        
        # Try to refresh expired credentials
        if creds and creds.expired and creds.refresh_token:
            try:
                print("Refreshing expired credentials...")
                creds.refresh(Request())
                # Save refreshed credentials
                with open(self.token_file, 'w') as token:
                    token.write(creds.to_json())
                self.service = build('drive', 'v3', credentials=creds)
                print("Successfully refreshed credentials")
                return self.service
            except Exception as e:
                print(f"Failed to refresh token: {e}")
                # Delete invalid token file
                if os.path.exists(self.token_file):
                    os.remove(self.token_file)
        
        # Need new authorization - return authorization URL
        auth_url, state = self.get_authorization_url()
        print(f"\nNo valid credentials found. Please visit this URL to authorize:")
        print(f"{auth_url}")
        print(f"\nAfter authorization, you'll be redirected to: {self.redirect_uri}")
        print("Copy the authorization code from the URL and use authenticate_with_code()")
        
        return None
    
    def list_files(self, page_size=10):
        """List files in Google Drive"""
        try:
            results = self.service.files().list(
                pageSize=page_size,
                fields="nextPageToken, files(id, name, mimeType)"
            ).execute()
            
            items = results.get('files', [])
            return items
            
        except HttpError as error:
            print(f'An error occurred: {error}')
            return []
    
    def setup_webhook(self, webhook_url, channel_id=None):
        """Set up a webhook to receive notifications when files change"""
        if not self.service:
            raise Exception("Not authenticated. Call authenticate() first.")
        
        if not channel_id:
            channel_id = str(uuid.uuid4())
        
        try:
            # First, get the start page token for changes
            start_page_token = self.service.changes().getStartPageToken().execute()
            page_token = start_page_token.get('startPageToken')
            
            print(f"Got start page token: {page_token}")
            
            # Set up push notification channel for changes
            body = {
                'id': channel_id,
                'type': 'web_hook',
                'address': webhook_url,
                'expiration': str(int((time.time() + 3600) * 1000))  # 1 hour from now
            }
            
            result = self.service.changes().watch(
                pageToken=page_token,
                body=body
            ).execute()
            
            print(f"Webhook set up successfully:")
            print(f"Channel ID: {result.get('id')}")
            print(f"Resource ID: {result.get('resourceId')}")
            print(f"Expiration: {result.get('expiration')}")
            
            return result
            
        except HttpError as error:
            print(f'Error setting up webhook: {error}')
            raise
    
    def stop_webhook(self, channel_id, resource_id):
        """Stop a webhook channel"""
        if not self.service:
            raise Exception("Not authenticated. Call authenticate() first.")
        
        try:
            body = {
                'id': channel_id,
                'resourceId': resource_id
            }
            
            self.service.channels().stop(body=body).execute()
            print(f"Webhook stopped for channel: {channel_id}")
            
        except HttpError as error:
            print(f'Error stopping webhook: {error}')
            raise
    
    def get_changes(self, page_token='1'):
        """Get list of changes since the given page token"""
        if not self.service:
            raise Exception("Not authenticated. Call authenticate() first.")
        
        try:
            results = self.service.changes().list(
                pageToken=page_token,
                fields="nextPageToken, changes(fileId, file(id, name, mimeType, trashed))"
            ).execute()
            
            return results
            
        except HttpError as error:
            print(f'Error getting changes: {error}')
            return None
    
    def get_start_page_token(self):
        """Get the current start page token for monitoring changes"""
        if not self.service:
            raise Exception("Not authenticated. Call authenticate() first.")
        
        try:
            result = self.service.changes().getStartPageToken().execute()
            return result.get('startPageToken')
        except HttpError as error:
            print(f'Error getting start page token: {error}')
            return None
    
    def monitor_changes_since_token(self, page_token):
        """Get all changes since the given page token"""
        if not self.service:
            raise Exception("Not authenticated. Call authenticate() first.")
        
        all_changes = []
        next_page_token = page_token
        
        try:
            while next_page_token:
                results = self.service.changes().list(
                    pageToken=next_page_token,
                    fields="nextPageToken, changes(fileId, file(id, name, mimeType, trashed, createdTime, modifiedTime))"
                ).execute()
                
                changes = results.get('changes', [])
                all_changes.extend(changes)
                
                next_page_token = results.get('nextPageToken')
                
                # If we have the same token, we're up to date
                if next_page_token == page_token:
                    break
            
            return {
                'changes': all_changes,
                'nextPageToken': next_page_token or page_token
            }
            
        except HttpError as error:
            print(f'Error monitoring changes: {error}')
            return None

def main():
    """Example usage for web application flow"""
    print("Google Drive Web Application Client")
    print("For web app usage, see web_app_example.py")
    print("For manual testing:")
    
    # Initialize client
    client = GoogleDriveClient()
    
    # Try to authenticate with existing token
    service = client.authenticate()
    
    if service:
        print("✓ Successfully authenticated with existing token")
        # List files
        files = client.list_files()
        if files:
            print(f"\nFound {len(files)} files in your Drive:")
            for file in files:
                print(f"- {file['name']} ({file['id']})")
        else:
            print("No files found.")
    else:
        print("Manual authorization required - use the provided URL")
        print("Then call client.authenticate_with_code(authorization_code)")

if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""
Live API test for Google Drive authentication
This test uses actual Google Drive API calls to verify authentication works
"""

import os
import sys
import tempfile
import shutil
from google_drive_client import GoogleDriveClient
from googleapiclient.errors import HttpError

def test_authenticate_with_existing_token():
    """Test authentication when token.json already exists"""
    print("Testing authentication with existing token...")
    
    # Use existing credentials and token files
    client = GoogleDriveClient()
    
    try:
        service = client.authenticate()
        
        # Verify service is created
        assert service is not None, "Service should not be None"
        assert hasattr(service, 'files'), "Service should have files method"
        
        # Test a simple API call to verify authentication works
        result = service.files().list(pageSize=1).execute()
        assert 'files' in result, "API call should return files key"
        
        print("✓ Authentication with existing token successful")
        return True
        
    except Exception as e:
        print(f"✗ Authentication failed: {e}")
        return False

def test_authenticate_fresh_flow():
    """Test authentication flow from scratch (requires user interaction)"""
    print("\nTesting fresh authentication flow...")
    
    # Create temporary directory for test
    with tempfile.TemporaryDirectory() as temp_dir:
        # Copy credentials to temp directory
        temp_creds = os.path.join(temp_dir, 'credentials.json')
        temp_token = os.path.join(temp_dir, 'token.json')
        
        if os.path.exists('credentials.json'):
            shutil.copy('credentials.json', temp_creds)
        else:
            print("✗ credentials.json not found - skipping fresh flow test")
            return False
        
        # Create client with temp files
        client = GoogleDriveClient(
            credentials_file=temp_creds,
            token_file=temp_token
        )
        
        try:
            print("This will open a browser for authentication...")
            service = client.authenticate()
            
            # Verify service works
            assert service is not None, "Service should not be None"
            
            # Test API call
            result = service.files().list(pageSize=1).execute()
            assert 'files' in result, "API call should return files key"
            
            # Verify token file was created
            assert os.path.exists(temp_token), "Token file should be created"
            
            print("✓ Fresh authentication flow successful")
            return True
            
        except Exception as e:
            print(f"✗ Fresh authentication failed: {e}")
            return False

def test_api_functionality():
    """Test that authenticated service can make actual API calls"""
    print("\nTesting API functionality...")
    
    client = GoogleDriveClient()
    
    try:
        service = client.authenticate()
        
        # Test files().list() call
        files_result = service.files().list(
            pageSize=5,
            fields="files(id, name, mimeType)"
        ).execute()
        
        assert 'files' in files_result, "Should return files"
        files = files_result['files']
        
        print(f"✓ Successfully retrieved {len(files)} files")
        
        # Test about().get() call to get user info
        about_result = service.about().get(fields="user").execute()
        assert 'user' in about_result, "Should return user info"
        
        user_email = about_result['user'].get('emailAddress', 'Unknown')
        print(f"✓ Authenticated as: {user_email}")
        
        return True
        
    except HttpError as e:
        print(f"✗ API call failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

def test_invalid_credentials():
    """Test behavior with invalid credentials file"""
    print("\nTesting invalid credentials handling...")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        invalid_creds = os.path.join(temp_dir, 'invalid_credentials.json')
        
        # Create invalid credentials file
        with open(invalid_creds, 'w') as f:
            f.write('{"invalid": "json"}')
        
        client = GoogleDriveClient(credentials_file=invalid_creds)
        
        try:
            client.authenticate()
            print("✗ Should have failed with invalid credentials")
            return False
        except Exception as e:
            print(f"✓ Correctly handled invalid credentials: {type(e).__name__}")
            return True

def main():
    """Run all authentication tests"""
    print("Google Drive API Authentication Tests")
    print("=" * 50)
    
    # Check if credentials file exists
    if not os.path.exists('credentials.json'):
        print("✗ credentials.json not found!")
        print("Please download your OAuth2 credentials from Google Cloud Console")
        sys.exit(1)
    
    tests = [
        test_authenticate_with_existing_token,
        test_api_functionality,
        test_invalid_credentials,
    ]
    
    # Only run fresh flow test if user confirms
    response = input("\nRun fresh authentication test? (requires browser) [y/N]: ")
    if response.lower() in ['y', 'yes']:
        tests.insert(1, test_authenticate_fresh_flow)
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Tests passed: {passed}/{total}")
    
    if passed == total:
        print("✓ All tests passed! Authentication is working correctly.")
    else:
        print("✗ Some tests failed. Check your setup.")
        sys.exit(1)

if __name__ == '__main__':
    main()
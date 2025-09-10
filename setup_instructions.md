# Google Drive API Setup

## Prerequisites
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Google Cloud Console Setup
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Drive API
4. Create credentials (**Desktop Application** - NOT Web Application)
5. Add these redirect URIs to your OAuth2 client:
   - `http://localhost:8080/`
   - `http://127.0.0.1:8080/`
   - `urn:ietf:wg:oauth:2.0:oob`
6. Download the credentials file as `credentials.json`
7. Place `credentials.json` in the same directory as the script

## Troubleshooting
If you get "redirect_uri_mismatch" error:
```bash
python fix_oauth_setup.py
```

This will check your setup and provide specific fix instructions.

## Usage
```bash
python google_drive_client.py
```

On first run, it will open a browser for authentication and create a `token.json` file for future use.

## Next Steps
- Extend the `GoogleDriveClient` class with methods for uploading, downloading, or managing files
- Add error handling for specific use cases
- Implement file filtering and search functionality
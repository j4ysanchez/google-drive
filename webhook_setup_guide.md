# Google Drive Webhook Setup Guide

This guide explains how to set up Google Drive push notifications (webhooks) to get notified when files are added, modified, or deleted in your Google Drive.

## Prerequisites

1. **Google Cloud Project**: Your OAuth2 credentials must be from a Google Cloud Project
2. **Domain Verification**: For production, you need to verify your domain in Google Search Console
3. **Public URL**: Your webhook endpoint must be publicly accessible (use ngrok for local testing)

## Setup Steps

### 1. Enable Push Notifications in Google Cloud Console

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select your project
3. Navigate to "APIs & Services" > "Library"
4. Make sure "Google Drive API" is enabled
5. Go to "APIs & Services" > "Domain verification"
6. Add and verify your domain (for production)

### 2. Set Up Public URL (Local Development)

For local testing, use ngrok to create a public tunnel:

```bash
# Install ngrok (if not already installed)
# Visit https://ngrok.com/ to download

# Start your Flask app
python web_app_example_new.py

# In another terminal, create a tunnel
ngrok http 5000
```

Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`)

### 3. Update Webhook URL

In `web_app_example_new.py`, update the webhook URL:

```python
# Replace this line in the setup_webhook() function:
webhook_url = 'https://your-ngrok-url.ngrok.io/webhook'
# With your actual ngrok URL:
webhook_url = 'https://abc123.ngrok.io/webhook'
```

### 4. Test the Webhook

1. Start your Flask app: `python web_app_example_new.py`
2. Start ngrok: `ngrok http 5000`
3. Visit `http://127.0.0.1:5000`
4. Login with Google Drive
5. Click "Setup Webhook"
6. Make changes to your Google Drive (add, modify, or delete files)
7. Check "View Notifications" to see received webhooks

## Webhook Events

The webhook will receive notifications for:
- File additions
- File modifications
- File deletions
- File moves
- Permission changes

## Important Notes

### Security
- In production, validate webhook requests using the `X-Goog-Channel-Token` header
- Use HTTPS for webhook URLs
- Implement proper authentication and authorization

### Rate Limits
- Google Drive has rate limits for API calls
- Webhooks expire after a maximum of 24 hours
- You need to renew webhooks periodically

### Production Considerations
- Use a database to store notifications instead of in-memory list
- Implement proper error handling and logging
- Set up monitoring for webhook health
- Use a message queue for processing notifications

## Troubleshooting

### Common Issues

1. **"Invalid webhook URL"**
   - Make sure URL is publicly accessible
   - Use HTTPS (required by Google)
   - Verify domain ownership in Google Search Console

2. **"Permission denied"**
   - Check OAuth2 scopes include Drive access
   - Verify user has granted necessary permissions

3. **"Webhook not receiving notifications"**
   - Check if webhook has expired (max 24 hours)
   - Verify the public URL is still accessible
   - Check server logs for errors

### Testing Webhook Locally

```bash
# Test if your webhook endpoint is accessible
curl -X POST https://your-ngrok-url.ngrok.io/webhook \
  -H "X-Goog-Channel-ID: test-channel" \
  -H "X-Goog-Resource-State: sync" \
  -d "test data"
```

## Example Notification Data

When a file changes, you'll receive headers like:
```
X-Goog-Channel-ID: your-channel-id
X-Goog-Resource-ID: resource-id-from-google
X-Goog-Resource-State: update
X-Goog-Message-Number: 1
```

Resource states include:
- `sync`: Initial sync message
- `update`: File was updated
- `remove`: File was removed
- `trash`: File was moved to trash

## Next Steps

- Implement database storage for notifications
- Add email/SMS notifications when files change
- Create filters for specific file types or folders
- Add webhook renewal automation
"""
LinkedIn OAuth 2.0 authentication and posting
"""
import os
import requests
from dotenv import load_dotenv
import webbrowser
from urllib.parse import urlencode, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import json
import base64

load_dotenv()

LINKEDIN_CLIENT_ID = os.getenv('LINKEDIN_CLIENT_ID')
LINKEDIN_CLIENT_SECRET = os.getenv('LINKEDIN_CLIENT_SECRET')
LINKEDIN_REDIRECT_URI = os.getenv('LINKEDIN_REDIRECT_URI', 
                                  'http://localhost:8000')

class LinkedInOAuth:
    def __init__(self):
        self.client_id = LINKEDIN_CLIENT_ID
        self.client_secret = LINKEDIN_CLIENT_SECRET
        self.redirect_uri = LINKEDIN_REDIRECT_URI
        self.access_token = None
        self.id_token = None
        self.authorization_code = None
        
    def get_authorization_url(self):
        """Generate LinkedIn OAuth authorization URL"""
        params = {
            'response_type': 'code',
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'state': 'random_state_string',
            'scope': 'w_member_social openid profile email'
        }
        
        # URL encode properly - spaces become %20
        from urllib.parse import urlencode
        auth_url = (
            'https://www.linkedin.com/oauth/v2/authorization?' +
            urlencode(params)
        )
        return auth_url
    
    def start_local_server(self, port=None):
        """Start a local HTTP server to receive OAuth callback"""
        # Try ports 8000, 8001, 8002, etc.
        if port is None:
            port = 8000
        
        for attempt_port in range(port, port + 10):
            try:
                class CallbackHandler(BaseHTTPRequestHandler):
                    def do_GET(self):
                        # Handle both /?code=... and ?code=... formats
                        if self.path.startswith('/?') or self.path.startswith('?'):
                            # Remove leading /? or ?
                            query_string = self.path[2:] if self.path.startswith('/?') else self.path[1:]
                            query = parse_qs(query_string)
                            code = query.get('code', [None])[0]
                            state = query.get('state', [None])[0]
                            error = query.get('error', [None])[0]
                            error_description = query.get('error_description', [''])[0]
                            
                            if error:
                                error_msg = f"Error: {error}"
                                if error_description:
                                    error_msg += f" - {error_description}"
                                print(f"\n✗ {error_msg}")
                                self.send_response(400)
                                self.send_header('Content-type', 'text/html')
                                self.end_headers()
                                self.wfile.write(
                                    f"<html><body><h1 style='color:red;'>{error_msg}</h1></body></html>".encode()
                                )
                                return
                            
                            if code:
                                self.server.authorization_code = code
                                self.send_response(200)
                                self.send_header('Content-type', 'text/html')
                                self.end_headers()
                                self.wfile.write(
                                    b"<html><body>"
                                    b"<h1 style='color:green;'>Authorization successful!</h1>"
                                    b"<p>You can close this window and return to the terminal.</p>"
                                    b"<script>setTimeout(function(){window.close();}, 3000);</script>"
                                    b"</body></html>"
                                )
                                print("\n✓ Callback received in browser!")
                                print(f"✓ Authorization code received!")
                            else:
                                # No code but no error - might be a different redirect
                                print(f"\n⚠ Received callback but no code: {self.path}")
                                self.send_response(200)
                                self.send_header('Content-type', 'text/html')
                                self.end_headers()
                                self.wfile.write(
                                    b"<html><body>"
                                    b"<h1>Waiting for authorization code...</h1>"
                                    b"<p>If this page stays open, check the terminal for errors.</p>"
                                    b"</body></html>"
                                )
                        else:
                            # Root path or other - send a simple response
                            self.send_response(200)
                            self.send_header('Content-type', 'text/html')
                            self.end_headers()
                            self.wfile.write(
                                b"<html><body>"
                                b"<h1>OAuth Callback Server</h1>"
                                b"<p>Waiting for LinkedIn redirect...</p>"
                                b"</body></html>"
                            )
                    
                    def log_message(self, format, *args):
                        # Log requests for debugging
                        print(f"  Server received: {self.path}")
                
                server = HTTPServer(('localhost', attempt_port), CallbackHandler)
                print(f"Server started on port {attempt_port}")
                return server
            except OSError:
                continue
        
        raise Exception(f"Could not find available port in range {port}-{port+9}")
    
    def get_access_token(self, authorization_code=None):
        """Exchange authorization code for access token"""
        code = authorization_code or self.authorization_code
        
        if not code:
            raise Exception("No authorization code available")
        
        token_url = 'https://www.linkedin.com/oauth/v2/accessToken'
        
        data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': self.redirect_uri,
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }
        
        response = requests.post(token_url, data=data)
        
        if response.status_code == 200:
            token_data = response.json()
            self.access_token = token_data.get('access_token')
            # Store ID token if present (OpenID Connect)
            self.id_token = token_data.get('id_token')
            return self.access_token
        else:
            raise Exception(
                f"Failed to get access token: {response.status_code} - "
                f"{response.text}"
            )
    
    def extract_person_id_from_id_token(self):
        """Extract person ID (sub) from ID token JWT"""
        if not self.id_token:
            return None
        
        try:
            # Decode JWT token (skip signature verification for now)
            parts = self.id_token.split('.')
            if len(parts) < 2:
                return None
            
            # Decode the payload (second part)
            payload = parts[1]
            # Add padding if needed
            payload += '=' * (4 - len(payload) % 4)
            decoded = base64.urlsafe_b64decode(payload)
            data = json.loads(decoded)
            
            # Extract 'sub' (subject identifier) which is the person ID
            return data.get('sub')
        except Exception as e:
            print(f"Could not decode ID token: {e}")
            return None
    
    def get_person_id(self):
        """
        Get person ID using OpenID Connect methods
        Tries: ID token -> /v2/userinfo -> /v2/me
        Returns person ID (sub) or None
        """
        if not self.access_token:
            raise Exception("No access token available")
        
        # Method 1: Extract from ID token (fastest)
        person_id = self.extract_person_id_from_id_token()
        if person_id:
            print(f"✓ Got person ID from ID token: {person_id}")
            return person_id
        
        # Method 2: Call /v2/userinfo endpoint
        try:
            profile_url = 'https://api.linkedin.com/v2/userinfo'
            headers = {
                'Authorization': f'Bearer {self.access_token}'
            }
            
            response = requests.get(profile_url, headers=headers)
            if response.status_code == 200:
                data = response.json()
                person_id = data.get('sub')
                if person_id:
                    print(f"✓ Got person ID from /v2/userinfo: {person_id}")
                    return person_id
        except Exception as e:
            print(f"Error calling /v2/userinfo: {e}")
        
        # Method 3: Try /v2/me (fallback)
        try:
            alt_url = 'https://api.linkedin.com/v2/me'
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'LinkedIn-Version': '202412',
                'X-Restli-Protocol-Version': '2.0.0'
            }
            response = requests.get(alt_url, headers=headers)
            if response.status_code == 200:
                data = response.json()
                person_id = data.get('id') or data.get('sub')
                if person_id:
                    print(f"✓ Got person ID from /v2/me: {person_id}")
                    return person_id
        except Exception as e:
            print(f"Error calling /v2/me: {e}")
        
        return None
    
    def get_user_profile(self):
        """Get user profile using access token"""
        if not self.access_token:
            raise Exception("No access token available")
        
        profile_url = 'https://api.linkedin.com/v2/userinfo'
        
        headers = {
            'Authorization': f'Bearer {self.access_token}'
        }
        
        response = requests.get(profile_url, headers=headers)
        
        if response.status_code == 200:
            return response.json()
        else:
            # Try alternative endpoint
            alt_url = 'https://api.linkedin.com/v2/me'
            response = requests.get(alt_url, headers=headers)
            if response.status_code == 200:
                return response.json()
            raise Exception(
                f"Failed to get profile: {response.status_code} - "
                f"{response.text}"
            )
    
    def create_post(self, post_text, visibility='CONNECTIONS', person_id=None):
        """
        Create a LinkedIn post using OAuth
        Uses the /rest/posts endpoint (not /v2/ugcPosts)
        visibility: 'PUBLIC', 'CONNECTIONS', or 'LOGGED_IN'
        person_id: Optional - can be provided manually if API can't fetch it
        """
        if not self.access_token:
            raise Exception("No access token available")
        
        # Get user profile to get person URN
        person_urn = None
        
        # Use provided person_id if available (from .env)
        # LinkedIn documentation uses 'urn:li:person:{id}' as Person URN
        # This works for both numeric IDs and alphanumeric OpenID Connect sub identifiers
        if person_id:
            # Use urn:li:person: format as per LinkedIn API documentation
            person_urn = f"urn:li:person:{person_id}"
            print(f"✓ Using provided person ID: {person_id}")
        else:
            # Try to get from OpenID Connect (ID token or userinfo)
            try:
                fetched_id = self.get_person_id()
                if fetched_id:
                    person_id = fetched_id
                    # Use urn:li:person: format as per LinkedIn API documentation
                    person_urn = f"urn:li:person:{person_id}"
                    print(f"✓ Got person ID using OpenID Connect")
            except Exception as e:
                print(f"⚠ Could not get person ID: {e}")
        
        if not person_urn:
            print("⚠ Note: Could not get person ID - trying post without it")
            print("   (LinkedIn may infer it from token or require re-auth)")
        
        # Try /rest/posts first (newer endpoint), fallback to /v2/ugcPosts
        # Map visibility to LinkedIn's format
        visibility_map = {
            'PUBLIC': 'PUBLIC',
            'CONNECTIONS': 'CONNECTIONS_ONLY',
            'LOGGED_IN': 'LOGGED_IN'
        }
        visibility_value = visibility_map.get(visibility, 'CONNECTIONS_ONLY')
        
        # Try /rest/posts endpoint first
        post_url = 'https://api.linkedin.com/rest/posts'
        
        # Build payload for /rest/posts
        # This endpoint requires both 'author' and 'distribution' fields
        payload = {
            "commentary": post_text,
            "visibility": visibility_value,
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False
        }
        
        # Add author and distribution if we have person_urn
        # Both are required for /rest/posts endpoint
        if person_urn:
            payload["author"] = person_urn
            payload["distribution"] = {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": []
            }
        else:
            # If no person_urn, we can't use /rest/posts - will fall back to /v2/ugcPosts
            print("⚠ No person URN - /rest/posts requires author field")
            print("Will try /v2/ugcPosts endpoint instead")
        
        # Try different API versions
        versions_to_try = ['202412', '202411', '202410']
        last_error = None
        
        for version in versions_to_try:
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json',
                'X-Restli-Protocol-Version': '2.0.0',
                'LinkedIn-Version': version
            }
            
            response = requests.post(
                post_url,
                headers=headers,
                json=payload
            )
            
            if response.status_code in [200, 201]:
                # Check for X-RestLi-Id header first
                restli_id = response.headers.get('X-RestLi-Id')
                try:
                    if response.text:
                        return response.json()
                    else:
                        return {'id': restli_id or 'posted', 'status': 'success'}
                except ValueError:
                    # Not JSON but success status
                    return {'id': restli_id or 'posted', 'status': 'success'}
            
            # Parse error response
            error_data = {}
            try:
                if response.text:
                    error_data = response.json()
            except ValueError:
                error_data = {'message': response.text or 'Unknown error'}
            error_code = error_data.get('code', '')
            last_error = (response.status_code, error_data)
            
            # If version error, try next version
            if response.status_code == 426 or 'VERSION' in error_code:
                continue
            # If other error, break and try fallback
            break
        
        # If /rest/posts fails, try with author field if we didn't use it
        if last_error and last_error[0] not in [200, 201] and person_urn:
            error_msg = str(last_error[1]).lower()
            if 'author' in error_msg or last_error[0] == 422:
                print("Trying /rest/posts with author field...")
                payload_with_author = payload.copy()
                payload_with_author["author"] = person_urn
                
                for version in ['202412', '202411', '202410']:
                    headers = {
                        'Authorization': f'Bearer {self.access_token}',
                        'Content-Type': 'application/json',
                        'X-Restli-Protocol-Version': '2.0.0',
                        'LinkedIn-Version': version
                    }
                    response = requests.post(post_url, headers=headers, json=payload_with_author)
                    if response.status_code in [200, 201]:
                        restli_id = response.headers.get('X-RestLi-Id')
                        try:
                            if response.text:
                                return response.json()
                            else:
                                return {'id': restli_id or 'posted', 'status': 'success'}
                        except ValueError:
                            return {'id': restli_id or 'posted', 'status': 'success'}
        
        # If /rest/posts still fails, try /v2/ugcPosts (older but more stable)
        if last_error and last_error[0] not in [200, 201]:
            print("Trying /v2/ugcPosts endpoint instead...")
            return self._post_ugc_v2(post_text, visibility, person_urn)
        
        # Should not reach here if successful
        if last_error:
            error_text = str(last_error[1])
            raise Exception(
                f"Failed to create post: {last_error[0]} - {error_text}"
            )
        
        # Parse response
        try:
            if response.text:
                return response.json()
            else:
                # Empty response - check for X-RestLi-Id header
                restli_id = response.headers.get('X-RestLi-Id')
                return {'id': restli_id or 'posted', 'status': 'success'}
        except ValueError:
            # Not JSON - still success if status is 200/201
            restli_id = response.headers.get('X-RestLi-Id')
            return {'id': restli_id or 'posted', 'status': 'success'}
    
    def _post_ugc_v2(self, post_text, visibility, person_urn):
        """Fallback to v2/ugcPosts endpoint"""
        post_url = 'https://api.linkedin.com/v2/ugcPosts'
        
        visibility_map = {
            'PUBLIC': 'PUBLIC',
            'CONNECTIONS': 'CONNECTIONS',
            'LOGGED_IN': 'LOGGED_IN'
        }
        visibility_value = visibility_map.get(visibility, 'CONNECTIONS')
        
        # Try to get person ID from token if we don't have it
        if not person_urn:
            # LinkedIn tokens are opaque, can't extract from token
            # We'll try posting without person_urn and see if LinkedIn accepts it
            pass
        
        # Try posting without author field - some endpoints infer it from token
        if not person_urn:
            print("No person URN available.")
            print("Attempting post without explicit author field.")
            print("LinkedIn may infer the author from the access token.")
        
        payload = {
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": post_text
                    },
                    "shareMediaCategory": "NONE"
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": visibility_value
            }
        }
        
        if person_urn:
            payload["author"] = person_urn
        # If no person_urn, try without it - might work if token is user-specific
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }
        
        response = requests.post(post_url, headers=headers, json=payload)
        
        if response.status_code in [200, 201]:
            # Check for X-RestLi-Id header (as per LinkedIn docs)
            restli_id = response.headers.get('X-RestLi-Id')
            if restli_id:
                return {'id': restli_id, 'status': 'success'}
            
            # Try to parse JSON response
            try:
                if response.text:
                    return response.json()
                else:
                    # Empty response but success status
                    return {'id': 'posted', 'status': 'success'}
            except ValueError:
                # Response not JSON - still a success if status is 200/201
                return {'id': restli_id or 'posted', 'status': 'success'}
        else:
            error_text = response.text
            try:
                if response.text:
                    error_json = response.json()
                    error_text = str(error_json)
                    error_message = error_json.get('message', '')
                    # If error says we need author, try to help
                    if 'author' in error_message.lower():
                        raise Exception(
                            f"Post requires author URN. Token may need additional "
                            f"permissions or person ID extraction. Error: {error_text}"
                        )
            except ValueError:
                # Not JSON - use raw text
                pass
            raise Exception(
                f"Failed to create post with v2 API: {response.status_code} - {error_text}"
            )

def authenticate_interactive():
    """Interactive OAuth authentication flow"""
    oauth = LinkedInOAuth()
    
    print("=" * 60)
    print("LinkedIn OAuth Authentication")
    print("=" * 60)
    print()
    print("Step 1: Opening browser for authorization...")
    print()
    
    auth_url = oauth.get_authorization_url()
    print(f"Authorization URL: {auth_url}")
    print()
    
    # Start local server
    server = oauth.start_local_server()
    server.authorization_code = None
    
    # Open browser
    webbrowser.open(auth_url)
    
    print("Waiting for authorization...")
    print("(Complete the authorization in your browser)")
    print()
    
    # Wait for callback
    timeout = 300  # 5 minutes
    import time
    start_time = time.time()
    
    print("\nServer is waiting for callback...")
    print("After you click 'Allow' in the browser, it should redirect back here.")
    print("If nothing happens, check the browser URL for any error messages.\n")
    
    while not server.authorization_code:
        try:
            server.timeout = 1  # Set timeout so we can check elapsed time
            server.handle_request()
        except Exception as e:
            pass  # Timeout is expected
        
        if time.time() - start_time > timeout:
            server.shutdown()
            raise Exception("Authorization timeout - no callback received")
        
        # Print progress every 10 seconds
        elapsed = int(time.time() - start_time)
        if elapsed > 0 and elapsed % 10 == 0:
            print(f"Still waiting... ({elapsed}s elapsed)")
    
    code = server.authorization_code
    server.shutdown()
    print(f"\n✓ Received authorization code!")
    
    print("✓ Authorization code received!")
    print()
    print("Step 2: Exchanging code for access token...")
    
    access_token = oauth.get_access_token(code)
    
    print("✓ Access token obtained!")
    print()
    print("Access token (save this for future use):")
    print(access_token[:50] + "...")
    print()
    
    # Save token to .env or token file
    return oauth

if __name__ == "__main__":
    oauth = authenticate_interactive()
    print("Authentication complete!")
    print("\nYou can now use this OAuth instance to post to LinkedIn.")


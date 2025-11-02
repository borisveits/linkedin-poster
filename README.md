# LinkedIn Poster

Automated LinkedIn posting script that fetches articles from RSS feeds, summarizes them using DeepSeek AI, and posts to LinkedIn.

## Features

- Fetches articles from multiple RSS feeds by topic (Full Stack, AI/LLM, Crypto/Web3)
- Filters articles from the past 7 days
- Summarizes content using DeepSeek AI
- Posts to LinkedIn using OAuth 2.0
- Supports scheduled posting

## Setup

1. **Install dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure credentials in `.env`:**
   ```
   DEEPSEEK_API_KEY=your_deepseek_api_key
   LINKEDIN_CLIENT_ID=your_linkedin_client_id
   LINKEDIN_CLIENT_SECRET=your_linkedin_client_secret
   LINKEDIN_REDIRECT_URI=http://localhost:8000
   LINKEDIN_ACCESS_TOKEN=your_access_token
   LINKEDIN_PERSON_ID=your_person_id
   ```

3. **Get LinkedIn credentials:**
   - Create a LinkedIn Developer App: https://www.linkedin.com/developers/apps
   - Request access to "Sign In with LinkedIn using OpenID Connect" product
   - Get your person ID by running: `python get_person_id_openid.py`

## Usage

**Test posting:**
```bash
python test_post_only.py
```

**Run main automation:**
```bash
python poster.py
```

**Run with specific topic:**
```bash
python poster.py "Full Stack"
python poster.py "AI/LLM"
python poster.py "Crypto/Web3"
```

**Schedule for cloud deployment:**
- Monday 8am: Full Stack
- Wednesday 8am: Crypto/Web3
- Friday 8am: AI/LLM

See [DEPLOYMENT.md](DEPLOYMENT.md) for cloud hosting options.

## Main Files

- `poster.py` - Main automation script
- `linkedin_oauth.py` - LinkedIn OAuth 2.0 authentication handler
- `test_post_only.py` - Test posting functionality
- `.env` - Configuration and credentials (not in git)

## Requirements

- Python 3.7+
- DeepSeek API key
- LinkedIn Developer App credentials
- OAuth 2.0 scopes: `w_member_social openid profile email`


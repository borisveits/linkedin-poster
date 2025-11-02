# Cloud Deployment Guide

Deploy your LinkedIn poster to run automatically 3 times per week:
- **Monday 8am**: Full Stack
- **Wednesday 8am**: Crypto/Web3
- **Friday 8am**: AI/LLM

## Option 1: Railway (Recommended - Easiest)

Railway is the simplest option with built-in scheduling.

### Steps:

1. **Create Railway account**: https://railway.app
2. **Create new project** → Deploy from GitHub
3. **Add environment variables** in Railway dashboard:
   ```
   DEEPSEEK_API_KEY=your_key
   LINKEDIN_CLIENT_ID=your_id
   LINKEDIN_CLIENT_SECRET=your_secret
   LINKEDIN_REDIRECT_URI=http://localhost:8000
   LINKEDIN_ACCESS_TOKEN=your_token
   LINKEDIN_PERSON_ID=your_person_id
   ```
4. **Set up Cron Job**:
   - Railway doesn't have built-in cron, but you can use:
   - **Better alternative**: Use GitHub Actions (see Option 2)

## Option 2: GitHub Actions (Recommended - Free)

GitHub Actions can run scheduled workflows for free.

### Steps:

1. **Create `.github/workflows/linkedin-poster.yml`**:

```yaml
name: LinkedIn Poster

on:
  schedule:
    # Monday 8am UTC (adjust timezone as needed)
    - cron: '0 8 * * 1'
    # Wednesday 8am UTC
    - cron: '0 8 * * 3'
    # Friday 8am UTC
    - cron: '0 8 * * 5'
  workflow_dispatch: # Allow manual runs

jobs:
  post:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.13'
      
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      
      - name: Run LinkedIn Poster
        env:
          DEEPSEEK_API_KEY: ${{ secrets.DEEPSEEK_API_KEY }}
          LINKEDIN_CLIENT_ID: ${{ secrets.LINKEDIN_CLIENT_ID }}
          LINKEDIN_CLIENT_SECRET: ${{ secrets.LINKEDIN_CLIENT_SECRET }}
          LINKEDIN_REDIRECT_URI: http://localhost:8000
          LINKEDIN_ACCESS_TOKEN: ${{ secrets.LINKEDIN_ACCESS_TOKEN }}
          LINKEDIN_PERSON_ID: ${{ secrets.LINKEDIN_PERSON_ID }}
        run: python poster.py
```

2. **Add secrets to GitHub**:
   - Go to your repo → Settings → Secrets and variables → Actions
   - Add all environment variables as secrets

3. **Push to GitHub** - GitHub Actions will run automatically!

**Note**: GitHub Actions runs in UTC. Adjust cron times for your timezone:
- 8am EST = 1pm UTC (13:00)
- 8am PST = 4pm UTC (16:00)

## Option 3: AWS Lambda + EventBridge

### Steps:

1. **Create Lambda function** with Python 3.13 runtime
2. **Create EventBridge rule** with cron expressions:
   - `cron(0 8 ? * MON *)` - Monday 8am
   - `cron(0 8 ? * WED *)` - Wednesday 8am
   - `cron(0 8 ? * FRI *)` - Friday 8am
3. **Set environment variables** in Lambda configuration
4. **Upload code** as ZIP file

## Option 4: Google Cloud Functions + Cloud Scheduler

### Steps:

1. **Create Cloud Function** with HTTP trigger
2. **Set up Cloud Scheduler** jobs for Mon/Wed/Fri at 8am
3. **Set environment variables** in Cloud Function

## Option 5: PythonAnywhere (Simple but limited)

1. **Sign up**: https://www.pythonanywhere.com
2. **Upload your code**
3. **Set up scheduled task** (Free tier: runs at specific times daily)
4. **Note**: Free tier doesn't allow custom cron - you'll need paid plan

## Recommended: GitHub Actions

GitHub Actions is:
- ✅ Free for public repos
- ✅ Easy to set up
- ✅ No credit card required
- ✅ Reliable and well-documented

See the `.github/workflows/linkedin-poster.yml` file for the complete setup.


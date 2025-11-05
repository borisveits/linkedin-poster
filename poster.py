# Install: pip install feedparser openai requests python-dotenv
import os
import feedparser
from openai import OpenAI
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from linkedin_oauth import LinkedInOAuth

# Load environment variables
load_dotenv()

# Setup API clients
deepseek_api_key = os.getenv('DEEPSEEK_API') or os.getenv('DEEPSEEK_API_KEY')
linkedin_token = os.getenv('LINKEDIN_ACCESS_TOKEN')
linkedin_person_id = os.getenv('LINKEDIN_PERSON_ID')

client = OpenAI(
    api_key=deepseek_api_key,
    base_url='https://api.deepseek.com'
)

# Setup LinkedIn OAuth client
linkedin_oauth = LinkedInOAuth()
linkedin_oauth.access_token = linkedin_token

def fetch_and_summarize(topic_feeds, topic_name):
    articles = []
    feed = None
    week_ago = None
    entry_date = None
    
    week_ago = datetime.now() - timedelta(days=7)
    
    for feed_url in topic_feeds:
        feed = feedparser.parse(feed_url)
        for e in feed.entries:
            entry_date = None
            if hasattr(e, 'published_parsed') and e.published_parsed:
                entry_date = datetime(*e.published_parsed[:6])
            elif hasattr(e, 'updated_parsed') and e.updated_parsed:
                entry_date = datetime(*e.updated_parsed[:6])
            
            if entry_date and entry_date >= week_ago:
                articles.append({
                    'title': e.title,
                    'link': e.link,
                    'summary': e.get('summary', '')[:200],
                    'date': entry_date
                })
    
    if not articles:
        print(f"No articles found from the past week for {topic_name}")
        return None
    
    # Sort by date (newest first) and limit to top 15
    articles.sort(key=lambda x: x['date'], reverse=True)
    articles = articles[:15]
    
    # Remove date field before sending to API
    for article in articles:
        del article['date']
    
    # Dynamic prompt based on topic
    topic_prompts = {
        'Full Stack': {
            'title': 'Full-Stack Development News',
            'context': 'full-stack development',
            'hook': "what's shaking up full-stack this week?",
            'hashtags': '#FullStackDev #WebDev #TechNews #JavaScript #NodeJS'
        },
        'AI/LLM': {
            'title': 'AI and LLM News',
            'context': 'artificial intelligence and large language models',
            'hook': "what's happening in AI and LLMs this week?",
            'hashtags': '#AI #MachineLearning #LLM #TechNews #ArtificialIntelligence'
        },
        'Crypto/Web3': {
            'title': 'Crypto and Web3 News',
            'context': 'cryptocurrency, DeFi, and Web3',
            'hook': "what's happening in crypto and Web3 this week?",
            'hashtags': '#Crypto #Web3 #DeFi #Blockchain #TechNews'
        }
    }
    
    topic_info = topic_prompts.get(topic_name, topic_prompts['Full Stack'])
    
    prompt = (
        f"Task: Create an Engaging LinkedIn Post on Weekly "
        f"{topic_info['title']}\n\n"
        "Role: You are a friendly tech enthusiast and expert "
        "summarizer, passionate about sharing insights with "
        "fellow developers in a conversational way.\n\n"
        f"Context: Your aim is to craft a short, engaging "
        f"LinkedIn post summarizing the top news in "
        f"{topic_info['context']} from the past 7 days. Draw "
        "from the articles provided below to keep it fresh, "
        "highlight trends, tools, and updates that matter to "
        "pros. Make it fun, relatable, and interactive to "
        "spark discussions.\n\n"
        "Articles to summarize:\n"
    )
    
    for article in articles:
        prompt += (
            f"- {article['title']}\n"
            f"  Link: {article['link']}\n"
            f"  Summary: {article['summary']}\n\n"
        )
    
    prompt += (
        "Instructions:\n"
        f"Structure: Start with a hook (e.g., 'Hey devs, "
        f"{topic_info['hook']}'), list 3-5 key highlights in "
        "bullet points with brief explanations, add your "
        "friendly take (e.g., 'I'm excited about this "
        "because...'), end with a question to engage (e.g., "
        "'What's your top pick? Share below!').\n\n"
        "Tone: Friendly, approachable—like chatting with "
        "colleagues. Use emojis sparingly for energy.\n\n"
        "Length: 200-400 words max. Be concise, paraphrase "
        "everything, quote sparingly.\n\n"
        "Add value: Emphasize impacts (e.g., 'This tool "
        "could speed up your workflow!').\n\n"
        f"End with 3-5 hashtags like {topic_info['hashtags']}.\n\n"
        "Output only the final LinkedIn post text, ready to "
        "copy-paste."
    )
    
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    
    post = response.choices[0].message.content
    return post

def post_to_linkedin(post, topic):
    """
    Post to LinkedIn using OAuth 2.0
    """
    try:
        result = linkedin_oauth.create_post(
            post,
            visibility='PUBLIC',  # Make posts public
            person_id=linkedin_person_id
        )
        
        print(f"\n✓ Posted {topic} summary to LinkedIn!")
        print(f"Post ID: {result.get('id', 'N/A')}")
        return True
        
    except Exception as e:
        print(f"\n✗ Error posting {topic} summary: {e}")
        return False

# Topics (rotate weekly)
topics = [
    {
        'name': 'Full Stack',
        'feeds': [
            'https://dev.to/feed/tag/fullstack',
            'https://www.freecodecamp.org/news/rss/',
            'https://javascriptweekly.com/rss',
            'https://www.smashingmagazine.com/feed/',
            'https://web.dev/feed.xml',
            'https://css-tricks.com/feed/',
            'https://hacks.mozilla.org/feed/',
            'https://stackoverflow.blog/feed/',
            'https://techcrunch.com/tag/web-development/feed/',
            'https://news.ycombinator.com/rss'
        ]
    },
    {
        'name': 'AI/LLM',
        'feeds': [
            'https://openai.com/blog/rss/',
            'https://huggingface.co/blog/feed.xml',
            'https://www.anthropic.com/index.xml',
            'https://ai.googleblog.com/feeds/posts/default',
            'https://www.microsoft.com/en-us/research/feed/',
            'https://deepmind.google/discover/blog/rss.xml',
            'https://venturebeat.com/ai/feed/',
            'https://www.theverge.com/ai-artificial-intelligence/rss/index.xml',
            'https://techcrunch.com/tag/artificial-intelligence/feed/',
            'https://www.mit.edu/~bcroy/blxmlrss.xml'
        ]
    },
    {
        'name': 'Crypto/Web3',
        'feeds': [
            'https://www.coindesk.com/arc/outboundfeeds/rss/',
            'https://cointelegraph.com/rss',
            'https://decrypt.co/feed',
            'https://www.theblock.co/rss.xml',
            'https://cryptoslate.com/feed/',
            'https://blog.ethereum.org/feed.xml',
            'https://bitcoinmagazine.com/.rss/full/',
            'https://defipulse.com/blog/rss.xml',
            'https://techcrunch.com/tag/cryptocurrency/feed/'
        ]
    }
]

def run_workflow(topic_name=None):
    """
    Run the complete workflow: fetch RSS, generate content, post to LinkedIn
    
    Args:
        topic_name: Optional topic name ('Full Stack', 'AI/LLM', 'Crypto/Web3')
                   If None, picks based on current day of week:
                   - Monday (0): Full Stack
                   - Wednesday (2): Crypto/Web3
                   - Friday (4): AI/LLM
    """
    current_day = None
    topic = None
    post = None
    
    print("\n" + "="*60)
    print("LinkedIn Poster - Complete Workflow")
    print("="*60 + "\n")
    
    # Select topic based on day of week
    if topic_name:
        topic = next((t for t in topics if t['name'] == topic_name), None)
        if not topic:
            print(f"Error: Topic '{topic_name}' not found.")
            print(f"Available topics: {', '.join([t['name'] for t in topics])}")
            return
    else:
        # Use UTC time to match GitHub Actions timezone
        # This ensures consistency between local runs and cloud runs
        current_day = datetime.now(timezone.utc).weekday()
        day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 
                     'Friday', 'Saturday', 'Sunday']
        
        print(f"Current UTC day: {day_names[current_day]} "
              f"(weekday={current_day})")
        
        # Monday (0) -> Full Stack, Wednesday (2) -> Crypto/Web3, 
        # Friday (4) -> AI/LLM
        if current_day == 0:  # Monday
            topic = next((t for t in topics 
                         if t['name'] == 'Full Stack'), None)
        elif current_day == 2:  # Wednesday
            topic = next((t for t in topics 
                         if t['name'] == 'Crypto/Web3'), None)
        elif current_day == 4:  # Friday
            topic = next((t for t in topics 
                         if t['name'] == 'AI/LLM'), None)
        else:
            print(f"Today is {day_names[current_day]} (UTC)")
            print("No scheduled post for today. Run with topic "
                  "argument to post manually.")
            return
    
    print(f"Selected topic: {topic['name']}")
    print(f"Feeds to check: {len(topic['feeds'])}")
    print("\nStep 1: Fetching articles from RSS feeds...")
    print("-" * 60)
    
    # Fetch and summarize
    post = fetch_and_summarize(topic['feeds'], topic['name'])
    
    if not post:
        print(f"\n⚠ Skipping post for {topic['name']} - no recent articles found")
        return
    
    print("\n" + "="*60)
    print("Step 2: Generated LinkedIn post content")
    print("="*60)
    print(f"\n{post}\n")
    print("="*60)
    
    # Post to LinkedIn
    print("\nStep 3: Posting to LinkedIn...")
    print("-" * 60)
    
    success = post_to_linkedin(post, topic['name'])
    
    if success:
        print("\n" + "="*60)
        print("✓ Workflow completed successfully!")
        print("="*60 + "\n")
    else:
        print("\n" + "="*60)
        print("✗ Workflow completed with errors")
        print("="*60 + "\n")

if __name__ == "__main__":
    import sys
    
    # Allow running with topic argument
    topic_arg = sys.argv[1] if len(sys.argv) > 1 else None
    run_workflow(topic_arg)
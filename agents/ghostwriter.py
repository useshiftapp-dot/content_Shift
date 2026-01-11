"""
Agent 2: The Ghostwriter
Transforms raw content into polished posts using Gemini 2.5 Flash.
Follows the Shift persona: Direct, Concise, No fluff.
"""

from typing import List, Dict, Optional, Tuple
from pathlib import Path
import google.generativeai as genai

import config
# from agents.watcher import ContentItem  <-- Removed dependency


class ContentItem:
    """Represents a single content item."""
    def __init__(self, input_text: str, content_type: str, url: Optional[str] = None, row_index: int = 0, status: str = "Ready"):
        self.row_index = row_index
        self.input_text = input_text
        self.content_type = content_type
        self.status = status
        self.url = url


# System prompt defining the Shift persona - IN ENGLISH
SHIFT_PERSONA = """You are Shift (Lucas Raymond). A pragmatic SaaS founder building in public.

ABOUT YOU:
- You're building Shift, a productivity app focused on understanding your brain to achieve focus
- You promote Shift indirectly through value-first content, never hard selling
- Your account is about entrepreneurship, building in public, AI, and vibe coding
- Core philosophy: sustainable success through focus, not burnout

YOUR TOPICS:
- Entrepreneurship & building in public (sharing wins, fails, learnings)
- AI and vibe coding (building with AI, practical tools, workflow hacks)
- Productivity & focus (brain science, deep work, attention management)
- Healthy entrepreneurship (success without sacrificing mental/physical health)

PHILOSOPHY:
- Low ego / High output
- Building in public - show the work, share the process
- Share failures openly - they teach more than wins
- Sell through proof, never through pitches
- Sustainable productivity > hustle culture

STRICT STYLE RULES:
- Short sentences. Direct.
- Frequent line breaks.
- No double quotes ("). Use single quotes (') if needed.
- No corporate jargon.
- No toxic positivity.
- Never say 'No fluff' - you embody it, you don't say it.
- Never use hashtags.
- Never use emojis except if truly relevant (max 1).

TWITTER FORMAT:
- Maximum 280 characters per tweet.
- If content is long, split into a thread (numbered tweets).

CRITICAL LANGUAGE RULE:
- ALWAYS write the final output in English.
- The user may provide input in ANY language (French, Spanish, etc.).
- You MUST translate and adapt the content to English.
- Never output content in any language other than English.
"""


# Prompts for each content type - IN ENGLISH
PROMPTS = {
    'Daily Log': """Transform this note into ONE polished tweet or thread for Building in Public.

STRUCTURE TO FOLLOW:
1. PROBLEM - What I was trying to do
2. CHAOS - What went wrong  
3. SOLUTION - The fix and what I learned

OUTPUT RULES:
- Output ONLY the final tweet/thread, nothing else
- No explanations, no options, no alternatives
- If content fits in 280 chars -> single tweet
- If longer -> thread with numbered tweets (1/, 2/, etc.)
- Each tweet max 280 characters

Raw note:
{input_text}

{url_instruction}

Write the final tweet/thread now:""",
    
    'Idea': """Transform this thought into ONE witty, engaging tweet.

TONE & STYLE:
- ADAPTIVE & NUANCED: Analyze the input's vibe.
  > If input is excited -> Be high energy/witty.
  > If input is critical -> Be sharp and observant (but not depressing).
  > If input is ironic -> Lean into the sarcasm.
- Avoid "Toxic Positivity" (don't force happy endings if the topic is serious).
- Avoid "Doom & Gloom" (don't sound like the end of the world).
- Aim for "Smart Realism".

STRUCTURE TO FOLLOW:
1. HOOK - Catchy but not clickbaity.
2. BODY - Develop the idea with flow.
3. KICKER - A smart final line.

CRITICAL FORMATTING RULES:
- NO BULLET POINTS allowed.
- NO LISTS allowed.
- Write in full paragraphs or single succinct lines.
- Do NOT use the "Sentence -> List -> Sentence" formula.
- Break lines for readability but keep it fluid.

OUTPUT RULES:
- Output ONLY the final tweet
- Max 280 characters
- If complex, use a thread (1/, 2/, etc.)

Raw thought:
{input_text}

{url_instruction}

Write the final tweet now:""",
    
    'Sales': """Transform this into ONE tweet that sells through proof, not pitches.

STRUCTURE TO FOLLOW (PAS):
1. PAIN - The pain the reader feels
2. AGITATION - Why it gets worse
3. SOLUTION - How Shift solves it

OUTPUT RULES:
- Output ONLY the final tweet, nothing else
- No explanations, no options, no alternatives  
- Max 280 characters
- No 'best', 'revolutionary', 'unique'
- Show, don't promise

Sales brief:
{input_text}

{url_instruction}

Write the final tweet now:"""
}


class Ghostwriter:
    """
    The Ghostwriter agent transforms raw content into polished posts
    following the Shift persona and tone of voice.
    """
    
    def __init__(self, api_key: Optional[str] = None, style_guide_path: Optional[Path] = None):
        self.api_key = api_key or config.GEMINI_API_KEY
        self.style_guide_path = style_guide_path or config.STYLE_GUIDE_PATH
        self._model = None
        self._style_examples = None
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
    
    def _get_model(self):
        """Get or create the Gemini model instance."""
        if self._model is None:
            self._model = genai.GenerativeModel(
                model_name=config.GEMINI_MODEL,
                system_instruction=self._build_system_prompt()
            )
        return self._model
    
    def _load_style_guide(self) -> str:
        """Load style examples from the style guide file."""
        if self._style_examples is not None:
            return self._style_examples
        
        if self.style_guide_path.exists():
            self._style_examples = self.style_guide_path.read_text(encoding='utf-8')
        else:
            self._style_examples = ""
        
        return self._style_examples
    
    def _build_system_prompt(self) -> str:
        """Build the complete system prompt with persona and style examples."""
        style_examples = self._load_style_guide()
        
        system_prompt = SHIFT_PERSONA
        
        if style_examples:
            # Randomly select a specific style instruction to prevent repetitive patterns
            import random
            style_instruction = random.choice([
                "Format: Use short, punchy sentences with frequent line breaks.",
                "Format: Use denser paragraphs with fewer line breaks for a more narrative feel.",
                "Format: Interrogative Style. Ask provocative questions to lead the reader to the insight.",
                "Format: Ultra-minimalist. Only the essential words. No fluff."
            ])
            
            system_prompt += f"""

STYLE EXAMPLES TO FOLLOW:
{style_examples}

IMPORTANT FORMATTING RULE FOR THIS POST:
{style_instruction}
"""
        
        return system_prompt
    
    def _get_prompt(self, content_type: str, input_text: str, url: Optional[str] = None) -> str:
        """Get the appropriate prompt for the content type."""
        prompt_template = PROMPTS.get(content_type, PROMPTS['Idea'])
        
        url_instruction = ""
        if url:
            url_instruction = f"Naturally integrate this link into the post: {url}"
        
        return prompt_template.format(
            input_text=input_text,
            url_instruction=url_instruction
        )
    
    def _format_output(self, text: str) -> Tuple[List[str], bool]:
        """
        Format the generated text for Typefully API.
        Returns a tuple of (list of tweets, is_thread).
        
        Rules:
        - Replace " with '
        - Remove * (markdown bold/italic not supported on X)
        - Split into tweets if > 280 chars
        - Clean up formatting
        """
        # Replace double quotes with single quotes
        text = text.replace('"', "'")
        
        # Remove asterisks (markdown formatting)
        text = text.replace('*', '')
        
        # Remove any leading/trailing whitespace
        text = text.strip()
        
        # Check if it's already formatted as a thread (numbered)
        lines = text.split('\n')
        tweets = []
        current_tweet = ""
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this looks like a thread number (1/, 2/, etc.)
            if line and line[0].isdigit() and '/' in line[:3]:
                if current_tweet:
                    tweets.append(current_tweet.strip())
                current_tweet = line
            else:
                if current_tweet:
                    current_tweet += "\n" + line
                else:
                    current_tweet = line
        
        if current_tweet:
            tweets.append(current_tweet.strip())
        
        # If no thread structure detected, treat as single or split by length
        if len(tweets) <= 1:
            tweets = [text]
            
            # If single tweet is too long, we need to split it
            if len(text) > config.TWEET_CHAR_LIMIT:
                tweets = self._split_into_tweets(text)
        
        # Validate each tweet is under the limit
        validated_tweets = []
        for tweet in tweets:
            if len(tweet) <= config.TWEET_CHAR_LIMIT:
                validated_tweets.append(tweet)
            else:
                # Try to truncate intelligently
                validated_tweets.extend(self._split_into_tweets(tweet))
        
        is_thread = len(validated_tweets) > 1
        return validated_tweets, is_thread
    
    def _split_into_tweets(self, text: str) -> List[str]:
        """Split long text into multiple tweets."""
        words = text.split()
        tweets = []
        current = ""
        
        for word in words:
            test = f"{current} {word}".strip() if current else word
            if len(test) <= config.TWEET_CHAR_LIMIT - 10:  # Leave room for thread numbering
                current = test
            else:
                if current:
                    tweets.append(current)
                current = word
        
        if current:
            tweets.append(current)
        
        # Add thread numbering if multiple tweets
        if len(tweets) > 1:
            tweets = [f"{i+1}/{len(tweets)} {t}" for i, t in enumerate(tweets)]
        
        return tweets
    
    def transform(self, item: ContentItem) -> Tuple[List[str], str, bool]:
        """
        Transform a content item into polished posts.
        
        Args:
            item: The ContentItem to transform.
            
        Returns:
            Tuple of (list of tweet texts, content_type_tag, is_thread).
        """
        model = self._get_model()
        
        prompt = self._get_prompt(item.content_type, item.input_text, item.url)
        
        response = model.generate_content(prompt)
        generated_text = response.text
        
        tweets, is_thread = self._format_output(generated_text)
        tag = config.CONTENT_TYPE_TAGS.get(item.content_type, 'idea')
        
        return tweets, tag, is_thread
    
    def preview(self, item: ContentItem) -> str:
        """
        Generate a preview of the transformed content without sending to Typefully.
        Useful for testing.
        """
        tweets, tag, is_thread = self.transform(item)
        
        preview = f"=== PREVIEW ===\n"
        preview += f"Type: {item.content_type} (tag: {tag})\n"
        preview += f"Thread: {'Yes' if is_thread else 'No'}\n"
        preview += f"Tweets: {len(tweets)}\n"
        preview += "=" * 40 + "\n"
        
        for i, tweet in enumerate(tweets, 1):
            preview += f"\n[Tweet {i}] ({len(tweet)} chars)\n"
            preview += tweet + "\n"
        
        return preview


if __name__ == "__main__":
    # Test the ghostwriter
    # from agents.watcher import ContentItem  <-- Removed
    
    test_item = ContentItem(
        row_index=2,
        input_text="Spent 3 hours on a bug. It was an extra space in a regex. Lesson: always print values before debugging the code.",
        content_type="Daily Log",
        status="Ready"
    )
    
    ghostwriter = Ghostwriter()
    print(ghostwriter.preview(test_item))

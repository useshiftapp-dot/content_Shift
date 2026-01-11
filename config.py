"""
Shift Content Automation - Configuration Module
Centralized configuration management using environment variables.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).parent.absolute()

# Typefully API Configuration
TYPEFULLY_API_KEY = os.getenv('TYPEFULLY_API_KEY', '')
TYPEFULLY_SOCIAL_SET_ID = os.getenv('TYPEFULLY_SOCIAL_SET_ID', '')
TYPEFULLY_API_BASE_URL = 'https://api.typefully.com/v2'

# Gemini API Configuration
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
GEMINI_MODEL = 'gemini-2.0-flash'

# File paths
STYLE_GUIDE_PATH = BASE_DIR / os.getenv('STYLE_GUIDE_PATH', 'style_guide.txt')

# Content type mapping to Typefully tags
CONTENT_TYPE_TAGS = {
    'Daily Log': 'daily-log',
    'Idea': 'idea',
    'Sales': 'sales'
}

# Twitter character limit
TWEET_CHAR_LIMIT = 280

def validate_config():
    """Validate that all required configuration is present."""
    errors = []
    
    if not TYPEFULLY_API_KEY:
        errors.append('TYPEFULLY_API_KEY is not set')
    
    if not TYPEFULLY_SOCIAL_SET_ID:
        errors.append('TYPEFULLY_SOCIAL_SET_ID is not set')
    
    if not GEMINI_API_KEY:
        errors.append('GEMINI_API_KEY is not set')
    
    return errors

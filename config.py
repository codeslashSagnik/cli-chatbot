"""Configuration management for API keys and settings."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found in .env file. "
        "Please create .env with: GEMINI_API_KEY=your_key_here"
    )

# Model settings
MODEL_NAME = "gemini-3.5-flash"  # Latest stable free tier model

# API endpoint
API_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"

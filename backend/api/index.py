"""
Vercel serverless function entry point for FastAPI application
"""
import sys
import os

# Add src directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_dir = os.path.join(backend_dir, 'src')
sys.path.insert(0, src_dir)

# Set Vercel environment variable for configuration
os.environ['VERCEL'] = '1'

# Import the FastAPI app
from app import app

# Vercel will automatically detect the 'app' variable
# No need to export handler, Vercel uses 'app' directly

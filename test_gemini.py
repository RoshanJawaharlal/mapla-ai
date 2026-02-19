"""
Test Google Gemini API - NEW VERSION
"""

import asyncio
from google import genai

# Your Gemini API Key
API_KEY = "AIzaSyBtzPJW3WeRMk0hD_4U6xu79G56wA5zgU4"  # Replace with your actual key

async def test_gemini():
    """Test Gemini API connection"""
    
    print("🧪 Testing Google Gemini API (New Version)")
    print("="*50)
    
    try:
        # Configure Gemini - NEW WAY
        client = genai.Client(api_key=API_KEY)
        
        # List available models
        print("\n📋 Available Models:")
        for model in client.models.list():
            print(f"  - {model.name}")
        
        # Test simple prompt
        print("\n🤖 Testing generation...")
        
        # Use gemini-2.0-flash (works with new API)
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents='Explain what an AI assistant is in one sentence.'
        )
        
        print(f"\n✅ Response: {response.text}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_gemini())
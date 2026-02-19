"""
Test OpenRouter API - Confirmed Working!
"""

import requests
import json

url = "https://openrouter.ai/api/v1/chat/completions"
headers = {
    "Authorization": "Bearer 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",
    "Content-Type": "application/json"
}
data = {
    "model": "deepseek/deepseek-chat",
    "messages": [{"role": "user", "content": "Say hello in 5 words"}]
}

response = requests.post(url, headers=headers, json=data)
print(f"Status Code: {response.status_code}")
print(f"Response JSON: {json.dumps(response.json(), indent=2)}")
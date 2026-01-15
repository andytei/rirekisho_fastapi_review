import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"

r = requests.get(url)
if r.status_code == 200:
    models = r.json().get("models", [])
    for m in models:
        print(m.get("name"))
else:
    print(f"Error {r.status_code}: {r.text}")

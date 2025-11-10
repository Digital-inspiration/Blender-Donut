import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()


def ollama_query(prompt):
    """
    This is a basic Herllo world application where we call the
    local ollama model to run a basic prompt to test the setting
    """
    url = "http://localhost:11434/api/generate"
    model_name = "llama3.2:1b"
    ollama_headers = {"Content-Type": "application/json"}
    data = {"model": model_name, "prompt": prompt, "stream": False}
    try:
        resp = requests.post(url, headers=ollama_headers, data=json.dumps(data), timeout=30)
        resp.raise_for_status()
        full_response = ""
        # print(resp.json())
        for line in resp.iter_lines():
            if line:
                decoded_line = line.decode("utf-8")
                json_line = json.loads(decoded_line)
                full_response += json_line.get("response", "")
        return full_response
    except requests.RequestException as e:
        return f"Request failed: {e}"


if __name__ == "__main__":

    # my_prompt = "why is the sky blue?"
    # response = ollama_query(my_prompt)
    # print(f"My Prompt: {my_prompt}")
    # print(f"Response: {response}")

    SERPER_API_KEY = os.getenv("SERPER_API_KEY")
    print(f"SERPER_API_KEY: {SERPER_API_KEY}")
    query = "What is the capital of France?"

    payload = json.dumps({"q": query})
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}

    try:
        response = requests.post(
            "https://google.serper.dev/search",
            headers=headers,
            data=payload,
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()
        print(f"My Prompt: {query}")
        print(f"Response data: {json.dumps(result, indent=2)}")
    except requests.RequestException as e:
        print(f"Error: {e}")
        if hasattr(e.response, "text"):
            print(f"Response text: {e.response.text}")

import json
import os
import smtplib
from email.message import EmailMessage
from bs4 import BeautifulSoup
import requests
from dotenv import load_dotenv

load_dotenv()
# ****** Configuration *********
SERPER_API_KEY = os.getenv("SERPER_API_KEY")

# Ollama Configuration
OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL_NAME = "llama3.2:1b"

# Email Configuration
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 465))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
print("----DEBUG : Loaded configuration variables -----")
print(f"SMTP_SERVER: {SMTP_SERVER}")
print(f"SMTP_PORT: {SMTP_PORT}")
print(f"SMTP_USERNAME: {SMTP_USERNAME}")
print(f"SERPER_API_KEY: {SERPER_API_KEY}")


def search_web(query: str) -> str:
    # Use Serper API to search the web
    if not SERPER_API_KEY:
        raise ValueError(
            "SERPER_API_KEY is not set in environment variables. Cannot do web search"
        )

    payload = json.dumps({"q": query})
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}

    try:
        response = requests.post(
            "http://google.serper.dev/search", headers=headers, data=payload, timeout=25
        )
        print("----DEBUG: Serper API status code:{response.status_code}")
        print("-----DEBUG: Serper API response text:{response.text}")
        response.raise_for_status()
        search_results = response.json()

        if not search_results.get("organic"):
            return "No organic search results found."

        output = "Search Results:\n"
        for item in search_results["organic"][:5]:
            output += f"- Title: {item.get('title', 'N/A')}\n"
            output += f"- Link: {item.get('link', 'N/A')}\n"
            output += f"- Snippet: {item.get('snippet', 'N/A')}\n\n"

        return output
    except requests.RequestException as e:
        return f"Web search failed: {e}"


def browse_website(url: str) -> str:
    print("----DEBUG : Browse the website and extract relevant information-----")
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.google.com/",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "DNT": "1",
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = "\n".join(chunk for chunk in chunks if chunk)
        if not text:
            return f"Error: No text found at {url}"
        print(f"Successfully browsed text from {url}")
        return text[:8000]  # Limit to first 8000 characters

    except requests.RequestException as e:
        return f"Failed to browse {url}: {e}"


def send_email(to_address: str, subject: str, body: str) -> bool:
    # Send an email using SMTP or an email-sending service
    print(f"----DEBUG : Sending email to {to_address} -----")
    if not (SMTP_SERVER and SMTP_PORT and SMTP_USERNAME and SMTP_PASSWORD):
        print("Email configuration is incomplete. Cannot send email.")
        return False
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = SMTP_USERNAME
    msg["To"] = to_address
    msg.set_content(body)

    try:
        with smtplib.SMTP_SSL(SMTP_PORT, SMTP_SERVER) as server:
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
        return f"Email sent successfully to {to_address}."
    except (smtplib.SMTPException, OSError) as e:
        return f"Failed to send email: {e}"


def call_ollama_model(prompt: str, output_format: str) -> str:
    """A helper function to call the Ollama model API and get a response."""
    print(f"Thinking with Ollama model: {OLLAMA_MODEL_NAME}...")

    payload = {
        "model": OLLAMA_MODEL_NAME,
        "prompt": prompt,
        "stream": False,
    }
    if output_format == "json":
        payload["format"] = "json"
    try:
        # Added 60 sec timeout to avoid hanging requests
        response = requests.post(OLLAMA_API_URL, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()
        # the actual response from the model is in "response" field of the result
        return result.get("response", "{}")
    except requests.Timeout:
        return (
            "Error: Ollama API request timed out. Ollama is taking too long to respond."
        )
    except requests.RequestException as e:
        return f"Error calling Ollama API: {e}. Is Ollama running locally?"
    except (KeyError, IndexError) as e:
        return f"Error: in parsing response format {e}. Response: {response.text}"


def run_concierge_agent(goal: str, history: list) -> str:
    # 1. Extract the email from the goal if it exists
    prompt_extract_email = f"""
    You are an  expert in finding email addresses from text.
    Analyze the following user request and extract any email address if it exists.
    If you find an email address, respond with ONLY with the email address.
    If no email address is found, respond with the word "none".

    User request: "{goal}"
    """
    recipient_email_from_goal = call_ollama_model(
        prompt_extract_email, output_format="text"
    ).strip()
    if "@" not in recipient_email_from_goal:
        recipient_email_from_goal = "none"
    print(f"\n Goal : {goal} \n")
    formatted_history = "\n".join(history)

    # 2. Decide what to search for in 3-5 words
    prompt_decide_search = f"""
    You are an expert concierge agent that helps users by searching the web and browsing websites to find relevant information.
    Your task is to understand users request and generate a concise search query in 5-10 words that captures the essence of the user's request.
    Conversation History: 
    ---
    {formatted_history}
    ---
    User's latest request: "{goal}"

    Based on the request, what is the best simple search query for google?
    Respond with ONLY the search query itself
    """
    search_query = (
        call_ollama_model(prompt_decide_search, output_format="text")
        .strip()
        .replace('"', "")
    )
    print(f"----DEBUG : Search Query: {search_query} -----")
    # 3. search the web using the Serper API
    search_results = search_web(search_query)
    print(search_results)
    # 4. Choose which sites to browse
    prompt_choose_sites = f"""
    You are an smart web  navigator. Your task is to analyze the search results and
    choose the most relevant promising URLs to browse for more information.
    Avoid generic homepages like Yelp or google and prefer specific articles, lists or maps about the goal

    User's Goal: "{goal}"

    Search Results:
    ---
    {search_results}
    ---
    Based on the user's goal and the search results, which top 2-3 websites should be browsed for more information?
    Respond with ONLY the list of website URLs, one per line.
    """
    browser_url_str = (
        call_ollama_model(prompt_choose_sites, output_format="text").strip().split("\n")
    )

    browse_url = [
        url.strip() for url in browser_url_str if url.strip().startswith("http")
    ]
    if not browse_url:
        print(
            f"Could not find any valid URLs to browse: {browse_url} , trying to summarize from the search results directly"
        )

        # If no URLs are chosen then summarize it from the snippets in search results
        prompt_summarize_snippets = f"""
        You are an expert concierge agent that helps users by searching the web but you have search result snippets
        User's Goal: "{goal}"
        Search Results:
        ---
        {search_results}
        ---
        Only based on the user's goal and the search results, summarize the information from the snippets in a concise manner. Do not suggest browsing URLs.
        """
        final_summary = call_ollama_model(
            prompt_summarize_snippets, output_format="text"
        ).strip()
        print(f"----Here is your Summary from snippets: -----\n {final_summary} \n\n")
        return final_summary

    # 5. Browse the sites and extract relevant information
    all_website_texts = []
    for url in browse_url:
        text = browse_website(url)
        if not text.startswith("Error") and not text.startswith("Failed"):
            all_website_texts.append(f"Content from {url}:\n{text}\n\n")
        else:
            print(f"Skipping URL: {url} due to error: {text}")

    if not all_website_texts:
        return "I tried to browse several websites but could not retrieve any information. Please try again."

    aggregated_text = "\n".join(all_website_texts)

    # 6. Summarize the results
    prompt_summarize = f"""
    You are a meticulous, trustworthy concierge agent that helps users get clear concise and above all accurate information
    by synthesizing information from multiple sources.

    User's Goal: "{goal}"
    You've gathered the text from one or more websites:
    ---
    {aggregated_text}
    ---

    Fct check and synthesize:
    Based on the information above, provide a comprehensive summary that directly answers the user's request.
    before including any business or item in your summary you MUST verify that
    it meets all of the user's criteria as specified in the goal such as hours of business, location, etc.
    If you cannot find explicit confirmation that the business meets a criterion , do not include it in your summary.
    It is better to provide fewer accurate results that more inaccurate ones.
    Ensure that your summary is accurate and avoids any assumptions or fabrications.

    Format your response clearly for the user. If listing places, use bullet points.
    """

    final_summary = call_ollama_model(
        prompt_summarize_snippets, output_format="text"
    ).strip()
    print(
        f"----Here is your Summary from snippets: -----\n {final_summary} \n---------------------\n"
    )

    # 7. Decide if an email should be sent and draft a concise email response based on the summary
    prompt_decide_email = f"""
    You are a highly capable assistant responsible for drafting clear and detailed emails based on a research summary.
        User's  Original Goal: "{goal}
        Here is the final summary of the research, which has been fact-checked to meet the user's criteria.
        ---
        {final_summary}
        ---

        Here is a reminder of the raw text gathered from the websites, which you can use to find more details like reservation links:
        ---
        {aggregated_text}
        ---

        Your task is to determine if an email should be sent to the user based on the original goal.
        If it is then you must draft the email

        - If the summary contains useful, actionable information like a list of places then an email should be sent.
        - If the information is short, conversational or indicates that no results were found then do not send an email.

        Instructions for email draft:
        1. Create a clear subject line that summarizes the content.
        2. The email body should be a list of places mentioned in the final summary
        3. For each place, provide a brief summary of what the place offers and, if you can find one in the raw text, include the direct link for reservation
        4. Ensure that ONLY information that strictly matches the user's request (e.g. open on a specific day) is included.

        Respond in JSON format.
        If sending the email. JSON should be:
        {{
            "send_email": true,
            "subject": "Your requested information",
            "body": "Your email body here"
        }}
        If NOT sending the email. JSON should be:
        {{
            "send_email": false
        }} 
        Example for sending:
        {{
            "send_email": true,
            "subject": "Your requested list of Sushi Restaurants open on Sunday in San Francisco",
            "body": "Hello,\n\n Here are the sushi restaurents that match your criteria:\n\n
            - **Shiro Sushi**: A classic spot for edamae sushi.\n Reservation link: http://...\n\n
            - **Restaurant B**: This is a hotspot for tourists...\n Reservation link: http://...\n"
        }}
        """
    email_decision_str = call_ollama_model(
        prompt_decide_email, output_format="json"
    ).strip()
    try:
        email_decision = json.loads(email_decision_str)
        if email_decision.get("send_email"):
            subject = email_decision.get("subject")
            body = email_decision.get("body")
            if all([subject, body]):
                print("----I have drafted the folllowing email summary for you-----")
                print(f"Subject: {subject}\n\nBody:\n{body}\n\n")
                print("------------------------------------------------\n")

                if recipient_email_from_goal != "none":
                    confirm = input(
                        f"Should I send this email to {recipient_email_from_goal}? (yes/no): "
                    ).lower()
                    if confirm == "yes":
                        email_status = send_email(
                            recipient_email_from_goal, subject, body
                        )
                    else:
                        confirm = input(
                            "Would you like me to send an email summary to you? (yes/no): "
                        ).lower()
                        if confirm == "yes":
                            user_email = input(
                                "Please provide your email address: "
                            ).strip()
                            email_status = send_email(user_email, subject, body)
                        else:
                            print("No email will be sent as per your request.")

            return f"An email has been sent to {recipient_email_from_goal} with the requested information."
        else:
            return "No email was sent as per the decision logic."
    except json.JSONDecodeError:
        return "Error: Failed to parse email decision JSON."
    return final_summary


# Part 4 --- The Terminal interface
def main():
    """Main function to run the concierge agent in terminal."""
    if not SERPER_API_KEY:
        print(
            "Error: SERPER_API_KEY is not set in environment variables. Cannot do web search. "
            "Please get a free Serper API key from https://serper.dev/ and set it in your environment variables."
        )
    print(
        "Welcome to the Concierge Agent!"
        " I can browse multiple websites to find information for you and email you the results."
        " Type 'quit' or 'exit' to end the session."
    )

    conversation_history = []
    while True:
        user_goal = input("\nWhat would you like to find today?:\n ").strip()
        if user_goal.lower() in ["quit", "exit"]:
            print("Thank you for using the Concierge Agent. Goodbye!")
            break
        agent_summary = run_concierge_agent(user_goal, conversation_history)
        conversation_history.append(f"User: {user_goal}")
        conversation_history.append(f"Concierge Agent: {agent_summary}")
        print(f"\nConcierge Agent Response:\n{agent_summary}\n")


if __name__ == "__main__":
    main()

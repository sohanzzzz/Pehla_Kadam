import pandas as pd
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
import json
load_dotenv()
API_KEY=os.getenv("API_KEY")
MODEL=os.getenv("MODEL")
client = genai.Client(
    api_key=API_KEY
)
df=pd.read_csv("support_messages_200.csv")

with open("reply_policy.txt", "r") as file:
    policy = file.read()

Intents = [
    "payment_failed",
    "refund_request",
    "certificate_not_received",
    "login_issue",
    "course_access",
    "price_question",
    "job_guarantee_question",
    "stop_messages"
]

system_prompt= """
You are an expert student support intent classifier.

Classify each student message into exactly ONE of
the eight allowed intents.

Allowed intents:
payment_failed
refund_request
certificate_not_received
login_issue
course_access
price_question
job_guarantee_question
stop_messages

Rules:
- Understand English and Hinglish.
- Understand informal language and abbreviations.
- Classify based on the actual problem.
- Do not create new categories.
- Do not classify based on urgency words alone.
- Return exactly one allowed intent.

Return valid JSON only:
{
  "message_id": "ID",
  "intent": "allowed_intent"
}
"""
message_id = df["message_id"].tolist()
message = df["message"].tolist()

def classify_message(message_id, message):
    prompt = f"""
        Message ID: {message_id}
        Student Message: {message}
        """
    response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json"
            )
        )
    result = json.loads(response.text)
    intent = result.get("intent")
    if intent not in Intents:
        raise ValueError(f"Invalid intent: {intent}")
    if result.get("message_id") != str(message_id):
        raise ValueError("Message ID mismatch")

    return intent
test_result = classify_message(
    df.loc[0, "message_id"],
    df.loc[0, "message"]
)

print(test_result)
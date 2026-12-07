import pandas as pd
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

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
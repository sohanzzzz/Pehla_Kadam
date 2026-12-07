import pandas as pd
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai import errors
import json
import time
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

#Classification function
def classify_message(message_id, message):
    prompt = f"""
        Message ID: {message_id}
        Student Message: {message}
        """
    #rate limiting and failure retry in gemini client 
    for attempt in range(5):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json"
                )
            )
            break

        except errors.APIError as e:
            if e.code not in [429, 503]:
                raise

            wait_time = min(10 * (2 ** attempt), 60)

            print(f"Error {e.code}. Retrying in {wait_time} seconds...")
            time.sleep(wait_time)

    else:
        raise RuntimeError("Gemini failed after 5 attempts")
    result = json.loads(response.text)
    intent = result.get("intent")
    if intent not in Intents:
        raise ValueError(f"Invalid intent: {intent}")
    if result.get("message_id") != str(message_id):
        raise ValueError("Message ID mismatch")

    return intent
#Exporting the classified msgs with intent in the CSV file
results = []
if os.path.exists("classified_messages.csv"):
    output_df = pd.read_csv(
        "classified_messages.csv",
        dtype={"message_id": str}
    )
else:
    output_df = pd.DataFrame(
        columns=["message_id", "intent"]
    )

completed_ids = set(output_df["message_id"].astype(str))

for msg_id, msg in zip(df["message_id"], df["message"]):

    if str(msg_id) in completed_ids:
        continue

    intent = classify_message(msg_id, msg)

    new_row = pd.DataFrame([{
        "message_id": str(msg_id),
        "intent": intent
    }])

    output_df = pd.concat(
        [output_df, new_row],
        ignore_index=True
    )

    output_df.to_csv("classified_messages.csv", index=False)

    completed_ids.add(str(msg_id))

    print(f"{msg_id}: {intent}")

    time.sleep(5)

print("Classification completed!")
print("Total classified:", len(output_df))

#Selevting msgs for each intent for draft replies

output_df = pd.read_csv("classified_messages.csv")
selected_messages = []

for intent in Intents:
    matching = output_df[output_df["intent"] == intent]
    if not matching.empty:
        selected_messages.append(matching.iloc[0]["message_id"])
#Selecting remaining msgs
remaining = []

for msg_id in output_df["message_id"]:
    if msg_id not in selected_messages:
        remaining.append(msg_id)

for msg_id in remaining:
    if len(selected_messages) == 10:
        break
    selected_messages.append(msg_id)
print(selected_messages)
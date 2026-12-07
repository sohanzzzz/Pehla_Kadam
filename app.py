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

selected_df = df.merge(
    output_df,
    on="message_id"
)

selected_df = selected_df[
    selected_df["message_id"].isin(selected_messages)
]

print(selected_df[["message_id", "message", "intent"]])\

reply_system_prompt = f"""
You are a professional customer support agent
for Pehla Kadam.

Follow these support policies strictly:

{policy}

Instructions:
- Respond to the customer's actual problem.
- Follow the policy corresponding to the given intent.
- Never invent information or make unsupported promises.
- Keep every reply under 60 words.
- Use Hinglish if the customer writes in Hinglish.
- Be polite and professional.
- Do not use emojis.
- If information required to resolve an issue is missing,
  politely ask the customer for it.
- For stop_messages, confirm unsubscription in one line
  and say nothing else.

Return only the customer-facing reply.
Do not include the intent, explanation or quotation marks.
"""

def generate_reply(message_id, message, intent):

    prompt = f"""
    Message ID: {message_id}

    Customer Message:
    {message}

    Predicted Intent:
    {intent}

    Draft an appropriate customer support reply.
    """

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=reply_system_prompt
        )
    )

    reply = (response.text or "").strip()
    return reply 
    #return print(reply)
#reply1=generate_reply(selected_df["message_id"][0],selected_df["message"][0],selected_df["intent"][0])
draft_replies = {}

for msg_id, msg, intent in zip(
    selected_df["message_id"],
    selected_df["message"],
    selected_df["intent"]
):
    reply = generate_reply(msg_id, msg, intent)
    draft_replies[msg_id] = reply
    time.sleep(5)

final_df = df[["message_id"]].merge(
    output_df[["message_id", "intent"]],
    on="message_id",
    how="left"
)

final_df["draft_reply"] = ""

for msg_id, reply in draft_replies.items():
    final_df.loc[
        final_df["message_id"] == msg_id,
        "draft_reply"
    ] = reply

final_df = final_df[
    ["message_id", "intent", "draft_reply"]
]

final_df.to_csv("final_output.csv", index=False)
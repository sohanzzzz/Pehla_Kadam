# Pehla Kadam - Support Inbox Automation

## Overview

A Python-based support inbox automation system that uses the Gemini API to classify customer support messages and generate draft replies based on predefined support policies.

## Features

- Classifies 200 customer messages into 8 predefined intents.
- Understands English and Hinglish messages.
- Uses Gemini API for intent classification.
- Generates draft replies for 10 selected messages.
- Follows the provided support policy.
- Exports results to CSV format.

## Supported Intents

1. `payment_failed`
2. `refund_request`
3. `certificate_not_received`
4. `login_issue`
5. `course_access`
6. `price_question`
7. `job_guarantee_question`
8. `stop_messages`

## Tech Stack

- Python
- Pandas
- Google Gemini API
- Google GenAI SDK
- python-dotenv

## Project Structure

```text
Pehla-Kadam/
│
├── app.py
├── support_messages_200.csv
├── reply_policy.txt
├── requirements.txt
├── classified_messages.csv
├── final_output.csv
├── .env
├── .gitignore
└── README.md
```

## Workflow

1. Load customer messages and support policies.
2. Classify all 200 messages using Gemini API.
3. Validate the predicted intents.
4. Select 10 messages, covering all 8 intents.
5. Generate policy-compliant draft replies.
6. Combine classifications and replies.
7. Export the results to `final_output.csv`.

## Setup and Execution

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd Pehla-Kadam
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file:

```env
API_KEY=your_gemini_api_key
MODEL=your_gemini_model
```

### 4. Run the application

```bash
python app.py
```

## Output

The final output is `final_output.csv`, containing:

| Column      | Description                           |
| ----------- | ------------------------------------- |
| message_id  | Unique customer message ID            |
| intent      | Predicted support intent              |
| draft_reply | Generated reply for selected messages |

All 200 messages are classified. Only 10 rows contain draft replies; the remaining 190 are blank.

## Cost Estimation

Google AI Studio reported:

- Input tokens: 48,039
- Output tokens: 6,683
- API requests: 249

At the provided token rates, the estimated total cost was approximately **$0.03112**. This is based on project-level dashboard usage over 28 days, not isolated usage for this assignment.

## Project Output

[View the Google Sheets Output](https://docs.google.com/spreadsheets/d/1G3pONtz5VIuUTtJUICUaE1bBP0CMbMoGYk-QbDQbNQI/edit?usp=sharing)

**Note:** This project generates draft replies for human review. It does not automatically send messages to customers.

import os
import smtplib
from email.mime.text import MIMEText
from google import genai
from google.genai import types

client = genai.Client()

def send_email(to: str, subject: str, body: str) -> str:
    """Sends an email via Gmail SMTP to a recipient.

    Args:
        to: Recipient's email address
        subject: The email's subject line
        body: The plain text content of the email
    """
    sender = os.environ["GMAIL_ADDRESS"]
    password = os.environ["GMAIL_PASSWORD"]

    # Build the email message with proper headers
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = "Anonymous"
    msg["To"] = to

    # Connect to Gmail's SMTP server over a secure connection and send
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, to, msg.as_string())

    return f"Email sent to {to} with subject '{subject}'"

# Same dispatch table pattern as before, just a different tool registered
available_tools = {
    "send_email": send_email,
}

config = types.GenerateContentConfig(
    tools=[send_email],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)

# The user's natural language request -- Gemini has to figure out
# the to/subject/body fields from this on its own
contents = []
u = input("How can I help you?\n")

contents.append(u)
#contents = [
#    "Send an email to friend@example.com telling them I'll be 10 minutes late to dinner tonight."
#]

while True:
    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=contents,
        config=config,
    )

    model_turn = response.candidates[0].content
    part = model_turn.parts[0]

    if part.function_call:
        call = part.function_call
        print(f"Model wants to call: {call.name}({call.args})")

        func = available_tools[call.name]
        result = func(**call.args)

        function_response_part = types.Part.from_function_response(
            name=call.name,
            response={"result": result},
        )

        contents.append(model_turn)
        contents.append(types.Content(role="user", parts=[function_response_part]))
    else:
        print("Final answer:", response.text)
        break

import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv()

# Initialize FastAPI
app = FastAPI(title="LLM API Integration")

# Initialize Groq client
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env file")

client = Groq(api_key=api_key)


# Request model
class PromptRequest(BaseModel):
    prompt: str


# API endpoint
@app.post("/generate")
def generate_response(request: PromptRequest):

    try:
        # Send request to LLM
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant."
                },
                {
                    "role": "user",
                    "content": request.prompt
                }
            ],
            temperature=0.7,
            max_completion_tokens=500
        )

        # Extract LLM response
        ai_response = completion.choices[0].message.content

        # Return response
        return {
            "success": True,
            "prompt": request.prompt,
            "response": ai_response
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"LLM request failed: {str(error)}"
        )

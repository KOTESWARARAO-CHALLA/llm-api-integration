
import os

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from groq import Groq

from database import engine, get_db
from models import Base, Conversation, Message


# Load environment variables
load_dotenv()

# Initialize FastAPI
app = FastAPI(title="Assistent_Role & Conversation History")
# Initialize Groq client
client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


# Create database tables
@app.on_event("startup")
def create_tables():
    Base.metadata.create_all(bind=engine)


# Request schema
class ChatRequest(BaseModel):

    conversation_id: str

    prompt: str = Field(
        min_length=1,
        description="User message"
    )


# Chat endpoint
@app.post("/chat")
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

    try:

        # 1. Retrieve conversation
        conversation = db.get(
            Conversation,
            request.conversation_id
        )

        # 2. Create new conversation if not exists
        if conversation is None:

            conversation = Conversation(
                id=request.conversation_id
            )

            db.add(conversation)
            db.flush()

        # 3. Retrieve previous messages
        previous_messages = (
            db.query(Message)
            .filter(
                Message.conversation_id ==
                request.conversation_id
            )
            .order_by(Message.id.asc())
            .all()
        )

        # 4. Prepare messages for LLM
        messages = [
            {
                "role": "system",
                "content": "You are a helpful AI assistant."
            }
        ]

        for message in previous_messages:

            messages.append({
                "role": message.role,
                "content": message.content
            })

        # 5. Add current user message
        messages.append({
            "role": "user",
            "content": request.prompt
        })

        # 6. Send request to Groq
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            temperature=0.7,
            max_completion_tokens=500
        )

        # 7. Extract assistant response
        assistant_response = (
            completion.choices[0].message.content
        )

        if assistant_response is None:
            raise ValueError("LLM returned an empty response")

        # 8. Store user message
        user_message = Message(
            conversation_id=request.conversation_id,
            role="user",
            content=request.prompt
        )

        db.add(user_message)

        # 9. Store assistant response
        assistant_message = Message(
            conversation_id=request.conversation_id,
            role="assistant",
            content=assistant_response
        )

        db.add(assistant_message)

        # 10. Save changes to PostgreSQL
        db.commit()

        return {
            "success": True,
            "conversation_id": request.conversation_id,
            "response": assistant_response
        }

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Chat generation failed: {str(error)}"
        )

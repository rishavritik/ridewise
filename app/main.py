
import os
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware

from app import database
from openai import OpenAIError
from pydantic import Field

from fastapi.responses import FileResponse
from pathlib import Path

from app.llm_service import generate_answer
from app.policy_retriever import search_policies


load_dotenv()

app = FastAPI(
    title="RideWise Assist",
    description="Conversational AI assistant for RideWise customers and support agents.",
    version="1.0.0",
)

secret = os.getenv("SESSION_SECRET")
if not secret:
    raise RuntimeError("SESSION_SECRET is missing. Add it to your .env file.")

app.add_middleware(
    SessionMiddleware,
    secret_key=secret,
    session_cookie="ridewise_session",
    max_age=60 * 60 * 2,
    same_site="lax",
    https_only=False,  # Local development only. Enable HTTPS in production.
)


class SessionRequest(BaseModel):
    role: Literal["customer", "agent"]
    customer_id: str | None = None

class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)

def require_role(request: Request, expected_role: str):
    """Reject requests that do not have the required session role."""
    session = request.session

    if session.get("role") != expected_role:
        raise HTTPException(
            status_code=403,
            detail=f"This endpoint requires the {expected_role} role.",
        )

    return session


@app.get("/")
def root():
    return {
        "application": "RideWise Assist",
        "message": "Welcome to RideWise Assist",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "ridewise-assist",
    }


@app.post("/session/start")
def start_session(payload: SessionRequest, request: Request):
    """Start a demo session for a customer or support agent."""
    request.session.clear()

    if payload.role == "customer":
        if not payload.customer_id:
            raise HTTPException(
                status_code=400,
                detail="customer_id is required for a customer session.",
            )

        customer_id = payload.customer_id.strip()
        customer = database.get_customer(customer_id)

        if not customer:
            raise HTTPException(
                status_code=404,
                detail="Customer ID was not found.",
            )

        request.session["role"] = "customer"
        request.session["customer_id"] = customer_id

        return {
            "message": "Customer session started.",
            "role": "customer",
            "customer": customer,
        }

    if payload.customer_id:
        raise HTTPException(
            status_code=400,
            detail="Do not provide customer_id for an agent session.",
        )

    request.session["role"] = "agent"

    return {
        "message": "Agent session started.",
        "role": "agent",
    }


@app.get("/session")
def get_session(request: Request):
    """Show the current session identity."""
    if not request.session.get("role"):
        return {"active": False}

    return {
        "active": True,
        "role": request.session["role"],
        "customer_id": request.session.get("customer_id"),
    }


@app.post("/session/end")
def end_session(request: Request):
    request.session.clear()
    return {"message": "Session ended."}


@app.get("/customer/profile")
def customer_profile(request: Request):
    session = require_role(request, "customer")
    customer_id = session["customer_id"]

    customer = database.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    return customer


@app.get("/customer/bookings")
def customer_bookings(request: Request):
    session = require_role(request, "customer")
    return database.get_customer_bookings(session["customer_id"])


@app.get("/customer/payments")
def customer_payments(request: Request):
    session = require_role(request, "customer")
    return database.get_customer_payments(session["customer_id"])


@app.get("/customer/damage-reports")
def customer_damage_reports(request: Request):
    session = require_role(request, "customer")
    return database.get_customer_damage_reports(session["customer_id"])


@app.get("/agent/summary")
def agent_summary(request: Request):
    require_role(request, "agent")
    return database.get_agent_summary()

@app.post("/chat")
def chat(payload: ChatRequest, request: Request):
    session = request.session
    role = session.get("role")

    if role not in ("customer", "agent"):
        raise HTTPException(
            status_code=403,
            detail="Start a customer or agent session first.",
        )

    question = payload.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty.",
        )

    # Retrieve only records authorized for the current role.
    if role == "customer":
        customer_id = session["customer_id"]

        records = {
            "profile": database.get_customer(customer_id),
            "bookings": database.get_customer_bookings(customer_id),
            "payments": database.get_customer_payments(customer_id),
            "damage_reports": database.get_customer_damage_reports(
                customer_id
            ),
        }

    else:
        records = database.get_agent_summary()

    # Retrieve relevant policy passages.
    try:
        policy_passages = search_policies(question, top_k=5)
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Policy documents are not available.",
        )

    # Generate an answer using the authorized context.
    try:
        answer = generate_answer(
            role=role,
            question=question,
            records=records,
            policy_passages=policy_passages,
        )
    except OpenAIError as exc:
        print("OPENAI ERROR:", type(exc).__name__, str(exc))
        raise HTTPException(
            status_code=502,
            detail="The AI service is temporarily unavailable."
        )

    return {
        "role": role,
        "question": question,
        "answer": answer,
        "policy_sources": [
            {
                "document": item["source"],
                "page": item["page"],
            }
            for item in policy_passages
        ],
    }

@app.get("/ui", include_in_schema=False)
def frontend():
    return FileResponse(
        Path(__file__).parent / "static" / "index.html"
    )
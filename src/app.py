"""Support ticket workflow built with OpenRouter, LangChain, and LangGraph."""

import os
from typing import Literal, TypedDict

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openrouter import ChatOpenRouter
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field


load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL_ID = os.getenv("OPENROUTER_MODEL_ID", "openai/gpt-4o-mini")
MAX_REVISIONS = 1


if not OPENROUTER_API_KEY:
    raise ValueError(
        "OPENROUTER_API_KEY was not found. Add it to your .env file."
    )


class TicketState(TypedDict):
    ticket: str
    category: str
    urgency: str
    summary: str
    draft_response: str
    review_feedback: str
    approved: bool
    revision_count: int
    final_response: str


class TicketClassification(BaseModel):
    category: Literal["technical", "billing", "general"] = Field(
        description="The support team that should handle the ticket."
    )
    urgency: Literal["low", "medium", "high"] = Field(
        description="The operational urgency of the ticket."
    )
    summary: str = Field(
        description="A factual one-sentence summary of the customer's problem."
    )


class ReviewResult(BaseModel):
    approved: bool = Field(
        description="True only when the response is accurate, safe, and useful."
    )
    feedback: str = Field(
        description="A short improvement instruction, or 'Approved' when accepted."
    )


llm = ChatOpenRouter(
    model=MODEL_ID,
    api_key=OPENROUTER_API_KEY,
    temperature=0,
    max_tokens=350,
    max_retries=2,
)


classification_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You classify customer support tickets. Use only the allowed "
            "categories and urgency values. Do not invent facts.",
        ),
        ("human", "Ticket:\n{ticket}"),
    ]
)

classifier = classification_prompt | llm.with_structured_output(
    TicketClassification
)


specialist_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are the {category} support specialist. Draft a concise, polite "
            "response. Acknowledge the issue, give safe next steps, and state "
            "what information is needed. Never claim an action was completed "
            "when you cannot verify it. Do not request passwords, full card "
            "numbers, access keys, or other secrets.",
        ),
        (
            "human",
            "Urgency: {urgency}\nSummary: {summary}\nOriginal ticket: {ticket}",
        ),
    ]
)

specialist_chain = specialist_prompt | llm


review_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Review the support response. Approve only if it addresses the "
            "ticket, avoids invented claims, does not request secrets, and "
            "provides a useful next step. Give one concise revision instruction "
            "when it is not approved.",
        ),
        (
            "human",
            "Ticket: {ticket}\nCategory: {category}\nDraft response: {draft}",
        ),
    ]
)

reviewer = review_prompt | llm.with_structured_output(ReviewResult)


revision_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Revise the response using the review feedback. Keep it concise, "
            "factual, and safe. Do not claim unverified actions or request secrets.",
        ),
        (
            "human",
            "Ticket: {ticket}\nCurrent response: {draft}\nFeedback: {feedback}",
        ),
    ]
)

revision_chain = revision_prompt | llm


def _message_text(message: object) -> str:
    """Normalize common LangChain message content formats to plain text."""
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(parts).strip()
    return str(content).strip()


def classify_ticket(state: TicketState) -> dict:
    result = classifier.invoke({"ticket": state["ticket"]})
    return {
        "category": result.category,
        "urgency": result.urgency,
        "summary": result.summary,
    }


def route_by_category(
    state: TicketState,
) -> Literal["technical", "billing", "general"]:
    return state["category"]  # type: ignore[return-value]


def _draft_for(state: TicketState, category: str) -> dict:
    message = specialist_chain.invoke(
        {
            "category": category,
            "urgency": state["urgency"],
            "summary": state["summary"],
            "ticket": state["ticket"],
        }
    )
    return {"draft_response": _message_text(message)}


def technical_specialist(state: TicketState) -> dict:
    return _draft_for(state, "technical")


def billing_specialist(state: TicketState) -> dict:
    return _draft_for(state, "billing")


def general_specialist(state: TicketState) -> dict:
    return _draft_for(state, "general")


def review_response(state: TicketState) -> dict:
    result = reviewer.invoke(
        {
            "ticket": state["ticket"],
            "category": state["category"],
            "draft": state["draft_response"],
        }
    )
    return {"approved": result.approved, "review_feedback": result.feedback}


def route_after_review(state: TicketState) -> Literal["finalize", "revise"]:
    if state["approved"] or state["revision_count"] >= MAX_REVISIONS:
        return "finalize"
    return "revise"


def revise_response(state: TicketState) -> dict:
    message = revision_chain.invoke(
        {
            "ticket": state["ticket"],
            "draft": state["draft_response"],
            "feedback": state["review_feedback"],
        }
    )
    return {
        "draft_response": _message_text(message),
        "revision_count": state["revision_count"] + 1,
    }


def finalize_response(state: TicketState) -> dict:
    return {"final_response": state["draft_response"]}


def build_graph():
    builder = StateGraph(TicketState)
    builder.add_node("classify", classify_ticket)
    builder.add_node("technical", technical_specialist)
    builder.add_node("billing", billing_specialist)
    builder.add_node("general", general_specialist)
    builder.add_node("review", review_response)
    builder.add_node("revise", revise_response)
    builder.add_node("finalize", finalize_response)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges(
        "classify",
        route_by_category,
        {
            "technical": "technical",
            "billing": "billing",
            "general": "general",
        },
    )
    builder.add_edge("technical", "review")
    builder.add_edge("billing", "review")
    builder.add_edge("general", "review")
    builder.add_conditional_edges(
        "review",
        route_after_review,
        {"finalize": "finalize", "revise": "revise"},
    )
    builder.add_edge("revise", "review")
    builder.add_edge("finalize", END)
    return builder.compile()


def initial_state(ticket: str) -> TicketState:
    return {
        "ticket": ticket,
        "category": "",
        "urgency": "",
        "summary": "",
        "draft_response": "",
        "review_feedback": "",
        "approved": False,
        "revision_count": 0,
        "final_response": "",
    }


def main() -> None:
    print("AWS Bedrock Support Ticket Agent")
    print("Enter a support ticket. Do not include passwords or other secrets.\n")
    ticket = input("Ticket: ").strip()
    if not ticket:
        raise SystemExit("A ticket is required.")

    graph = build_graph()
    current_state = dict(initial_state(ticket))

    print("\nGraph execution:")
    for update in graph.stream(initial_state(ticket), stream_mode="updates"):
        for node, values in update.items():
            current_state.update(values)
            print(f"  completed node: {node}")

    final_state = current_state

    print("\nResult")
    print(f"Category: {final_state['category']}")
    print(f"Urgency: {final_state['urgency']}")
    print(f"Summary: {final_state['summary']}")
    print(f"Revisions: {final_state['revision_count']}")
    print("\nFinal response:")
    print(final_state["final_response"])


if __name__ == "__main__":
    main()

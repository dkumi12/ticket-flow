"""HTTP interface connecting the browser frontend to the LangGraph workflow."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.app import build_graph, initial_state


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

api = FastAPI(title="TicketFlow AI", version="1.0.0")
graph = build_graph()


class TicketRequest(BaseModel):
    ticket: str = Field(min_length=10, max_length=2000)


class TicketResponse(BaseModel):
    category: str
    urgency: str
    summary: str
    revisions: int
    final_response: str


@api.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@api.post("/api/tickets", response_model=TicketResponse)
async def process_ticket(request: TicketRequest) -> TicketResponse:
    try:
        result = await run_in_threadpool(
            graph.invoke,
            initial_state(request.ticket.strip()),
        )
    except Exception as exc:
        print(f"Workflow error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=502,
            detail="The AI workflow could not complete. Check the model configuration.",
        ) from exc

    return TicketResponse(
        category=result["category"],
        urgency=result["urgency"],
        summary=result["summary"],
        revisions=result["revision_count"],
        final_response=result["final_response"],
    )


@api.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


api.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


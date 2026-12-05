from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.models import (
    AddExpenseRequest,
    CreateGroupRequest,
    GroupSummary,
    SettlementRequest,
)
from app.service import service

app = FastAPI(
    title="Expense Splitter API",
    description="Сервис распределения общих расходов и автоматического расчёта взаиморасчётов.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def allow_private_network(request: Request, call_next):
    response = await call_next(request)
    response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response


STATIC_INDEX = Path(__file__).resolve().parent.parent / "static" / "index.html"


@app.get("/", include_in_schema=False)
def serve_ui() -> FileResponse:
    return FileResponse(STATIC_INDEX)


@app.get("/health", tags=["System"])
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/groups", response_model=list[GroupSummary], tags=["Groups"])
def list_groups() -> list[GroupSummary]:
    return service.list_groups()


@app.post("/api/groups", response_model=GroupSummary, status_code=201, tags=["Groups"])
def create_group(payload: CreateGroupRequest) -> GroupSummary:
    return service.create_group(payload)


@app.get("/api/groups/{group_id}", response_model=GroupSummary, tags=["Groups"])
def get_group(group_id: int) -> GroupSummary:
    try:
        return service.get_group(group_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/groups/{group_id}/expenses", response_model=GroupSummary, status_code=201, tags=["Expenses"])
def add_expense(group_id: int, payload: AddExpenseRequest) -> GroupSummary:
    try:
        return service.add_expense(group_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/groups/{group_id}/settlements", response_model=GroupSummary, status_code=201, tags=["Settlements"])
def add_settlement(group_id: int, payload: SettlementRequest) -> GroupSummary:
    try:
        return service.add_settlement(group_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
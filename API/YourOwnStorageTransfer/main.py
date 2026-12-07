
import logging
from datetime import datetime, timezone
from typing import Literal

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import database
from config import (
    SERVICE_NAME,
    API_VERSION,
    CORS_ORIGINS,
    MAX_FILES_PER_BATCH,
    validate_settings,
)
from security import require_user
from transfer_service import prepare_transfer, execute_transfer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title=SERVICE_NAME, version=API_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-App-ID",
    ],
)


@app.on_event("startup")
def startup_check():
    validate_settings()


@app.get("/")
def home():
    return {
        "service": SERVICE_NAME,
        "version": API_VERSION,
        "docs": "/docs",
    }


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "service": SERVICE_NAME,
        "version": API_VERSION,
    }


class TransferRequest(BaseModel):
    app_id: str = Field(min_length=2, max_length=80)
    source_provider: Literal["dropbox", "google", "onedrive"]
    destination_provider: Literal["dropbox", "google", "onedrive"]
    source_paths: list[str] = Field(
        min_length=1,
        max_length=MAX_FILES_PER_BATCH,
    )
    destination_folder: str = ""


@app.post("/api/transfers")
def create_transfers(
    data: TransferRequest,
    background_tasks: BackgroundTasks,
    auth=Depends(require_user),
):
    user = auth["user"]
    access_token = auth["access_token"]

    if data.source_provider == data.destination_provider:
        raise HTTPException(
            400,
            "Choisis deux fournisseurs différents",
        )

    created = []

    try:
        prepared = [
            prepare_transfer(
                data.app_id,
                data.source_provider,
                data.destination_provider,
                raw_path,
                data.destination_folder,
            )
            for raw_path in data.source_paths
        ]

        for source_path, destination_path, filename in prepared:
            row = database.create_transfer({
                "user_id": str(user.id),
                "app_id": data.app_id,
                "source_provider": data.source_provider,
                "destination_provider": data.destination_provider,
                "source_path": source_path,
                "destination_path": destination_path,
                "file_name": filename,
                "status": "queued",
                "progress": 0,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })

            created.append(row)

            background_tasks.add_task(
                execute_transfer,
                str(row["id"]),
                str(user.id),
                access_token,
                data.app_id,
                data.source_provider,
                data.destination_provider,
                source_path,
                destination_path,
            )

    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    except Exception as exc:
        logger.exception("Unable to queue transfer batch")
        raise HTTPException(
            500,
            "Impossible de préparer le transfert",
        ) from exc

    return {"ok": True, "transfers": created}


@app.get("/api/transfers")
def get_transfers(
    limit: int = Query(default=50, ge=1, le=100),
    auth=Depends(require_user),
):
    try:
        return {
            "transfers": database.list_transfers(
                str(auth["user"].id),
                limit,
            )
        }

    except Exception as exc:
        logger.exception("Unable to read transfer history")
        raise HTTPException(
            500,
            "Impossible de lire l'historique des transferts",
        ) from exc


@app.get("/api/transfers/{transfer_id}")
def get_transfer(
    transfer_id: str,
    auth=Depends(require_user),
):
    try:
        row = database.get_transfer(
            transfer_id,
            str(auth["user"].id),
        )

        if not row:
            raise HTTPException(404, "Transfert introuvable")

        return {"transfer": row}

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception("Unable to read transfer")
        raise HTTPException(
            500,
            "Impossible de lire ce transfert",
        ) from exc

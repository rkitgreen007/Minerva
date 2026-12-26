from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

from agent import analizza_consultazione, RispostaClinicaMinerva
from scenarios import SCENARI_DONNA

app = FastAPI(
    title="Minerva AI — Clinical Copilot API",
    description="Backend FastAPI ispirato a Corti.ai per la salute della donna in Italia.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class MessaggioChat(BaseModel):
    ruolo: str
    contenuto: str


class RichiestaConsulto(BaseModel):
    messaggio: str
    cronologia: Optional[List[MessaggioChat]] = []


@app.get("/health")
async def health_check():
    return {"stato": "attivo", "servizio": "Minerva AI Backend"}


@app.get("/api/scenari")
async def lista_scenari():
    return {"scenari": SCENARI_DONNA}


@app.post("/api/consulto", response_model=RispostaClinicaMinerva)
async def crea_consulto(payload: RichiestaConsulto):
    try:
        testo_cronologia = "\n".join(
            [f"{m.ruolo.upper()}: {m.contenuto}" for m in payload.cronologia]
        )
        risultato = await analizza_consultazione(
            messaggio=payload.messaggio,
            cronologia=testo_cronologia,
        )
        return risultato
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Errore durante l'analisi clinica: {exc}")

import os
from typing import List, Literal
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


class NotaSOAP(BaseModel):
    soggettivo: str = Field(description="Sintomi riferiti dalla paziente e anamnesi breve")
    oggettivo: str = Field(description="Parametri vitali o segni clinici riportati; se assenti scrivere 'Da rilevare in visita'")
    valutazione: str = Field(description="Ipotesi diagnostiche principali e diagnosi differenziale")
    piano: str = Field(description="Esami consigliati, invii specialistici o azioni immediate")


class RispostaClinicaMinerva(BaseModel):
    risposta_conversazionale: str = Field(
        description="Risposta chiara, empatica e clinicamente rigorosa in italiano per supportare il medico o la paziente."
    )
    livello_triage: Literal["Basso (Routine)", "Medio (Priorità breve)", "Alto (Urgente / 112)"] = Field(
        description="Livello di urgenza clinica"
    )
    red_flags: List[str] = Field(
        default_factory=list,
        description="Segnali di allarme immediati da monitorare o che richiedono accesso in Pronto Soccorso"
    )
    codici_icd10: List[str] = Field(
        default_factory=list,
        description="Elenco di codici ICD-10 plausibili con breve descrizione in italiano (es. 'N80.9 - Endometriosi, non specificata')"
    )
    domande_di_approfondimento: List[str] = Field(
        default_factory=list,
        description="2-3 domande mirate per completare l'anamnesi"
    )
    nota_soap: NotaSOAP


PROMPT_SISTEMA = """Sei Minerva AI, un assistente clinico conversazionale ispirato a Corti.ai, specializzato in salute della donna in Italia.
Rispondi SEMPRE in lingua italiana con rigore medico, empatia e chiarezza.

Compiti principali (ispirati a Corti.ai):
1. Analizzare i sintomi riportati dalla paziente o dal medico.
2. Assegnare un livello di triage accurato (segnalando immediatamente eventuali emergenze come preeclampsia severa, gravidanza ectopica o rischio suicidario con invito a chiamare il 112 o recarsi in Pronto Soccorso).
3. Suggerire i codici ICD-10 pertinenti.
4. Generare una nota SOAP strutturata e aggiornata ad ogni turno.
5. Proporre domande di approfondimento utili all'anamnesi.

Non emettere mai una diagnosi definitiva sostitutiva del medico curante: agisci come sistema di supporto alle decisioni cliniche (CDSS).
"""

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.2,
    api_key=os.getenv("OPENAI_API_KEY"),
).with_structured_output(RispostaClinicaMinerva)

prompt = ChatPromptTemplate.from_messages([
    ("system", PROMPT_SISTEMA),
    ("human", "Cronologia conversazione:\n{cronologia}\n\nNuovo messaggio:\n{messaggio}")
])

catena_clinica = prompt | llm


async def analizza_consultazione(messaggio: str, cronologia: str = "") -> RispostaClinicaMinerva:
    return await catena_clinica.ainvoke({
        "cronologia": cronologia or "Inizio consultazione.",
        "messaggio": messaggio,
    })

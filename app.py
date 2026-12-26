import os
import httpx
import chainlit as cl
from dotenv import load_dotenv
from scenarios import SCENARI_DONNA

load_dotenv()
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


@cl.set_starters
async def imposta_scenari():
    """Mostra i 5 scenari clinici della donna come pulsanti rapidi in Chainlit."""
    return [
        cl.Starter(
            label=dati["titolo"],
            message=dati["messaggio_iniziale"],
        )
        for dati in SCENARI_DONNA.values()
    ]


@cl.on_chat_start
async def avvia_chat():
    cl.user_session.set("cronologia", [])
    await cl.Message(
        content=(
            "### Benvenuto in **Minerva AI** (Copilota Clinico)\n"
            "Seleziona uno dei **5 scenari clinici di salute della donna** qui sotto "
            "oppure descrivi liberamente i sintomi della paziente per ricevere triage, "
            "codici ICD-10, *red flags* e nota **SOAP** in tempo reale."
        )
    ).send()


@cl.on_message
async def gestisci_messaggio(message: cl.Message):
    cronologia = cl.user_session.get("cronologia", [])

    async with cl.Step(name="Analisi clinica Minerva AI (LangChain + OpenAI)") as step:
        async with httpx.AsyncClient(timeout=60.0) as client:
            risposta = await client.post(
                f"{BACKEND_URL}/api/consulto",
                json={
                    "messaggio": message.content,
                    "cronologia": cronologia,
                },
            )
            risposta.raise_for_status()
            dati = risposta.json()
        step.output = f"Triage assegnato: {dati['livello_triage']}"

    # Aggiorna la memoria della conversazione
    cronologia.append({"ruolo": "paziente", "contenuto": message.content})
    cronologia.append({"ruolo": "minerva", "contenuto": dati["risposta_conversazionale"]})
    cl.user_session.set("cronologia", cronologia)

    # Formattazione Red Flags e ICD-10
    red_flags_md = (
        "\n".join([f"- ⚠️ {rf}" for rf in dati["red_flags"]])
        if dati["red_flags"]
        else "- Nessun segnale di allarme immediato rilevato."
    )
    icd10_md = (
        "\n".join([f"- `{cod}`" for cod in dati["codici_icd10"]])
        if dati["codici_icd10"]
        else "- Da definire dopo ulteriore anamnesi."
    )
    domande_md = "\n".join([f"- {d}" for d in dati["domande_di_approfondimento"]])
    soap = dati["nota_soap"]

    # Messaggio principale + pannello strutturato stile Corti.ai
    testo_finale = (
        f"{dati['risposta_conversazionale']}\n\n"
        f"---\n"
        f"**Triage:** `{dati['livello_triage']}`\n\n"
        f"**Red Flags:**\n{red_flags_md}\n\n"
        f"**Codici ICD-10 suggeriti:**\n{icd10_md}\n\n"
        f"**Domande consigliate per l'anamnesi:**\n{domande_md}\n\n"
        f"### Nota SOAP strutturata\n"
        f"- **S (Soggettivo):** {soap['soggettivo']}\n"
        f"- **O (Oggettivo):** {soap['oggettivo']}\n"
        f"- **A (Valutazione):** {soap['valutazione']}\n"
        f"- **P (Piano):** {soap['piano']}\n"
    )

    await cl.Message(content=testo_finale).send()

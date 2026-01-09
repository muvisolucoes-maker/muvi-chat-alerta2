import os
import hashlib
from typing import List, Optional, Literal
import requests
from fastapi import FastAPI
from pydantic import BaseModel

# ======================================================
# CONFIGURAÇÃO INICIAL
# ======================================================

app = FastAPI()

Platform = Literal["bll", "bbmnet", "comprasbr"]

# Essas 3 variáveis você vai preencher DEPOIS
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_TO = os.getenv("WHATSAPP_TO", "")  # Exemplo: 5511999999999

# Palavras importantes que geram alerta
KEYWORDS = [
    "reabr", "reabert", "suspens", "retom", "prazo", "hor",
    "dilig", "catálogo", "catalogo", "document", "ônus", "onus",
    "habilit", "amostra", "convoc"
]

# Controle simples para não mandar mensagem repetida
SEEN_MESSAGES = set()

# ======================================================
# MODELOS DE DADOS
# ======================================================

class MsgIn(BaseModel):
    sender: str
    text: str
    message_ts: Optional[str] = None  # data/hora da mensagem

class IngestIn(BaseModel):
    platform: Platform
    external_key: str
    process_title: Optional[str] = None
    process_url: Optional[str] = None
    captured_at: str
    messages: List[MsgIn]

# ======================================================
# FUNÇÕES AUXILIARES
# ======================================================

def gerar_hash(payload: IngestIn, msg: MsgIn) -> str:
    base = f"{payload.platform}|{payload.external_key}|{msg.sender}|{msg.text}|{msg.message_ts}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()

def mensagem_importante(sender: str, text: str) -> bool:
    texto = (text or "").lower()
    if "pregoeiro" in (sender or "").lower():
        return True
    return any(palavra in texto for palavra in KEYWORDS)

def enviar_whatsapp(texto: str):
    if not (WHATSAPP_TOKEN and WHATSAPP_PHONE_NUMBER_ID and WHATSAPP_TO):
        return

    url = f"https://graph.facebook.com/v20.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": WHATSAPP_TO,
        "type": "text",
        "text": {"body": texto[:3800]}
    }

    requests.post(url, headers=headers, json=data, timeout=15)

# ======================================================
# ROTAS DA API
# ===================================

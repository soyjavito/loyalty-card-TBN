from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response, UploadFile, File, Form
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException as BrevoApiException
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import json
from google.oauth2.service_account import Credentials as GoogleCredentials
from googleapiclient.discovery import build as google_build
from googleapiclient.errors import HttpError as GoogleHttpError

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Config
JWT_SECRET = os.environ.get('JWT_SECRET')
if not JWT_SECRET:
    raise ValueError("JWT_SECRET environment variable is required")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 168  # 7 days

# Brevo (Email) Config
BREVO_API_KEY = os.environ.get('BREVO_API_KEY')
BREVO_SENDER_EMAIL = os.environ.get('BREVO_SENDER_EMAIL', 'noreply@thebalancenation.mx')
BREVO_SENDER_NAME = os.environ.get('BREVO_SENDER_NAME', 'The Balance Nation')

brevo_configuration = sib_api_v3_sdk.Configuration()
if BREVO_API_KEY:
    brevo_configuration.api_key['api-key'] = BREVO_API_KEY
brevo_api_client = sib_api_v3_sdk.ApiClient(brevo_configuration)
brevo_email_api = sib_api_v3_sdk.TransactionalEmailsApi(brevo_api_client)

# Google Wallet Config
GOOGLE_WALLET_ISSUER_ID = os.environ.get('GOOGLE_WALLET_ISSUER_ID')
GOOGLE_WALLET_KEY_PATH = os.environ.get('GOOGLE_WALLET_KEY_PATH')
GOOGLE_WALLET_CLASS_SUFFIX = "tbn_loyalty"

google_wallet_client = None
google_wallet_credentials = None
google_wallet_sa_info = None

if GOOGLE_WALLET_KEY_PATH and os.path.exists(GOOGLE_WALLET_KEY_PATH):
    try:
        with open(GOOGLE_WALLET_KEY_PATH, 'r') as f:
            google_wallet_sa_info = json.load(f)
        google_wallet_credentials = GoogleCredentials.from_service_account_info(
            google_wallet_sa_info,
            scopes=['https://www.googleapis.com/auth/wallet_object.issuer']
        )
        google_wallet_client = google_build('walletobjects', 'v1', credentials=google_wallet_credentials, cache_discovery=False)
        logging.getLogger(__name__).info("Google Wallet API client initialized")
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to init Google Wallet client: {e}")

# Create the main app
app = FastAPI(title="The Balance Nation Loyalty App")

# Mount static files
static_dir = ROOT_DIR / 'static'
if static_dir.exists():
    app.mount("/api/static", StaticFiles(directory=str(static_dir)), name="static")

# Create routers
api_router = APIRouter(prefix="/api")
auth_router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])
checkins_router = APIRouter(prefix="/checkins", tags=["checkins"])
levels_router = APIRouter(prefix="/levels", tags=["levels"])
badges_router = APIRouter(prefix="/badges", tags=["badges"])
config_router = APIRouter(prefix="/config", tags=["config"])
notifications_router = APIRouter(prefix="/notifications", tags=["notifications"])
stats_router = APIRouter(prefix="/stats", tags=["stats"])
sucursales_router = APIRouter(prefix="/sucursales", tags=["sucursales"])
wallet_router = APIRouter(prefix="/wallet", tags=["wallet"])

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== EMAIL SERVICE (BREVO) ====================

LOGO_URL = "https://customer-assets.emergentagent.com/job_70acfec1-837c-406b-bc22-f1c9335896b0/artifacts/mcnxwkex_Variacio%CC%81n_Negro.png"

def _email_base_style():
    return """
    <style>
        body { font-family: 'Helvetica Neue', Arial, sans-serif; margin: 0; padding: 0; background: #f7f7f7; color: #1a1a2e; -webkit-font-smoothing: antialiased; }
        .wrapper { max-width: 600px; margin: 0 auto; padding: 40px 20px; }
        .card { background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }
        .logo-bar { padding: 32px 32px 0; text-align: center; }
        .divider { width: 40px; height: 2px; background: #1a1a2e; margin: 20px auto; }
        .content { padding: 0 32px 32px; }
        .content h2 { font-size: 22px; font-weight: 700; color: #1a1a2e; margin: 0 0 8px; line-height: 1.3; }
        .content .subtitle { font-size: 14px; color: #888; margin: 0 0 24px; }
        .content p { font-size: 15px; line-height: 1.7; color: #444; margin: 0 0 16px; }
        .info-card { background: #fafafa; border: 1px solid #f0f0f0; border-radius: 12px; padding: 20px; margin: 24px 0; }
        .info-row { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; }
        .info-label { font-size: 13px; color: #999; }
        .info-value { font-size: 15px; font-weight: 600; color: #1a1a2e; }
        .cta-btn { display: inline-block; background: #1a1a2e; color: #ffffff; text-decoration: none; padding: 14px 36px; border-radius: 50px; font-size: 14px; font-weight: 600; letter-spacing: 0.5px; }
        .footer-text { text-align: center; padding: 24px 32px; font-size: 12px; color: #bbb; line-height: 1.5; }
    </style>
    """

def _extract_solid_color(gradient_str: str) -> str:
    """Extract the first hex color from a CSS gradient string."""
    if not gradient_str:
        return "#1a1a2e"
    import re
    match = re.search(r'#[0-9a-fA-F]{6}', gradient_str)
    return match.group(0) if match else "#1a1a2e"

def _logo_html():
    return f'<img src="{LOGO_URL}" alt="The Balance Nation" style="height:140px;width:auto;" />'

def _level_pill(level_name: str, bg_color: str = "#1a1a2e", text_color: str = "#ffffff"):
    return f'<span style="display:inline-block;background:{bg_color};color:{text_color};padding:8px 24px;border-radius:24px;font-size:14px;font-weight:600;letter-spacing:0.5px;">{level_name}</span>'

def build_welcome_email(nombre: str, level_name: str = "TBN Club", level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = "Bienvenido/a a The Balance Nation"
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{_email_base_style()}</head><body>
    <div class="wrapper">
      <div class="card">
        <div class="logo-bar">
          {_logo_html()}
          <div class="divider"></div>
        </div>
        <div class="content">
          <h2>Bienvenido/a, {nombre}</h2>
          <p class="subtitle">Tu cuenta ha sido creada exitosamente</p>
          <p>A partir de ahora, cada vez que asistas a una clase el equipo validara tu visita. Acumula visitas para subir de nivel y desbloquear logros exclusivos.</p>
          <div class="info-card">
            <div class="info-row">
              <span class="info-label">Tu nivel inicial</span>
              {_level_pill(level_name, level_bg, level_text)}
            </div>
          </div>
          <p>Nos vemos en el estudio.</p>
          <p style="text-align:center;margin-top:28px;">
            <a href="https://badge-tracker-12.preview.emergentagent.com" class="cta-btn" style="color:#ffffff;">Ir a mi cuenta</a>
          </p>
        </div>
        <div class="footer-text">
          <p>The Balance Nation &middot; Pilates &amp; Fitness</p>
        </div>
      </div>
    </div>
    </body></html>"""
    return subject, html

def build_level_up_email(nombre: str, new_level_name: str, checkins_periodo: int, level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = f"Subiste de nivel: {new_level_name}"
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{_email_base_style()}</head><body>
    <div class="wrapper">
      <div class="card">
        <div class="logo-bar">
          {_logo_html()}
          <div class="divider"></div>
        </div>
        <div class="content">
          <h2>Felicidades, {nombre}</h2>
          <p class="subtitle">Tu dedicacion tiene recompensa</p>
          <p>Has alcanzado un nuevo nivel en tu programa de fidelizacion.</p>
          <div style="text-align:center;margin:28px 0;">
            {_level_pill(new_level_name, level_bg, level_text)}
          </div>
          <div class="info-card">
            <div class="info-row">
              <span class="info-label">Visitas en este periodo</span>
              <span class="info-value">{checkins_periodo}</span>
            </div>
          </div>
          <p>Sigue asi y alcanza el siguiente nivel.</p>
          <p style="text-align:center;margin-top:28px;">
            <a href="https://badge-tracker-12.preview.emergentagent.com/dashboard" class="cta-btn" style="color:#ffffff;">Ver mi tarjeta</a>
          </p>
        </div>
        <div class="footer-text">
          <p>The Balance Nation &middot; Pilates &amp; Fitness</p>
        </div>
      </div>
    </div>
    </body></html>"""
    return subject, html

def build_level_down_email(nombre: str, new_level_name: str, checkins_periodo: int, checkins_required: int, level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = f"Tu nivel ha cambiado a {new_level_name}"
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{_email_base_style()}</head><body>
    <div class="wrapper">
      <div class="card">
        <div class="logo-bar">
          {_logo_html()}
          <div class="divider"></div>
        </div>
        <div class="content">
          <h2>Hola, {nombre}</h2>
          <p class="subtitle">Tu periodo de evaluacion ha finalizado</p>
          <p>Tu nivel ha sido ajustado de acuerdo a tus visitas durante el ciclo anterior.</p>
          <div style="text-align:center;margin:28px 0;">
            {_level_pill(new_level_name, level_bg, level_text)}
          </div>
          <div class="info-card">
            <div class="info-row">
              <span class="info-label">Visitas registradas</span>
              <span class="info-value">{checkins_periodo}</span>
            </div>
            <div style="border-top:1px solid #f0f0f0;margin:8px 0;"></div>
            <div class="info-row">
              <span class="info-label">Visitas necesarias</span>
              <span class="info-value">{checkins_required}</span>
            </div>
          </div>
          <p>Un nuevo ciclo comienza hoy. Es un buen momento para retomar tu ritmo y recuperar tu nivel.</p>
          <p style="text-align:center;margin-top:28px;">
            <a href="https://badge-tracker-12.preview.emergentagent.com/dashboard" class="cta-btn" style="color:#ffffff;">Ver mi progreso</a>
          </p>
        </div>
        <div class="footer-text">
          <p>The Balance Nation &middot; Pilates &amp; Fitness</p>
        </div>
      </div>
    </div>
    </body></html>"""
    return subject, html

def build_weekly_summary_email(nombre: str, checkins_semana: int, checkins_periodo: int, nivel_nombre: str, dias_restantes: int, badges_recientes: list, level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = "Tu resumen semanal - The Balance Nation"

    config_days = 30
    days_elapsed = max(0, config_days - dias_restantes)
    cycle_pct = min(100, round(days_elapsed / config_days * 100)) if config_days > 0 else 0

    badges_html = ""
    if badges_recientes:
        badge_items = ""
        for b in badges_recientes:
            badge_items += f'<div style="display:inline-block;background:#1a1a2e;color:#fff;padding:6px 16px;border-radius:20px;font-size:12px;font-weight:600;margin:4px 4px 4px 0;">{b}</div>'
        badges_html = f"""
        <div style="margin-top:24px;">
          <h3 style="font-size:13px;text-transform:uppercase;letter-spacing:2px;color:#999;margin:0 0 12px;font-weight:600;">Logros recientes</h3>
          {badge_items}
        </div>"""
    else:
        badges_html = """
        <div style="margin-top:24px;">
          <h3 style="font-size:13px;text-transform:uppercase;letter-spacing:2px;color:#999;margin:0 0 8px;font-weight:600;">Logros recientes</h3>
          <p style="font-size:14px;color:#bbb;margin:0;">Sin logros nuevos esta semana</p>
        </div>"""

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <style>
        body {{ font-family: 'Helvetica Neue', Arial, sans-serif; margin: 0; padding: 0; background: #f2f2f2; color: #1a1a2e; -webkit-font-smoothing: antialiased; }}
        .wrapper {{ max-width: 600px; margin: 0 auto; padding: 40px 20px; }}
    </style>
    </head><body>
    <div class="wrapper">
      <!-- Header -->
      <div style="text-align:center;margin-bottom:32px;">
        <img src="{LOGO_URL}" alt="The Balance Nation" style="height:140px;width:auto;" />
        <p style="font-size:11px;color:#999;margin:10px 0 0;text-transform:uppercase;letter-spacing:2px;">Resumen Semanal</p>
      </div>

      <!-- Hero Card with level color -->
      <div style="background:{level_bg};border-radius:16px;padding:32px;margin-bottom:16px;text-align:center;">
        <p style="font-size:12px;text-transform:uppercase;letter-spacing:2px;color:{level_text};opacity:0.6;margin:0 0 8px;">Tu nivel actual</p>
        <h2 style="font-size:28px;color:{level_text};margin:0 0 4px;font-weight:700;">{nivel_nombre}</h2>
        <p style="font-size:13px;color:{level_text};opacity:0.5;margin:0;">Hola, {nombre}</p>
      </div>

      <!-- Stats Grid -->
      <div style="display:flex;gap:12px;margin-bottom:16px;">
        <div style="flex:1;background:#ffffff;border-radius:12px;padding:20px;text-align:center;">
          <p style="font-size:28px;font-weight:700;color:#1a1a2e;margin:0;">{checkins_semana}</p>
          <p style="font-size:12px;color:#999;margin:4px 0 0;text-transform:uppercase;letter-spacing:1px;">Esta semana</p>
        </div>
        <div style="flex:1;background:#ffffff;border-radius:12px;padding:20px;text-align:center;">
          <p style="font-size:28px;font-weight:700;color:#1a1a2e;margin:0;">{checkins_periodo}</p>
          <p style="font-size:12px;color:#999;margin:4px 0 0;text-transform:uppercase;letter-spacing:1px;">Del periodo</p>
        </div>
        <div style="flex:1;background:#ffffff;border-radius:12px;padding:20px;text-align:center;">
          <p style="font-size:28px;font-weight:700;color:#1a1a2e;margin:0;">{dias_restantes}</p>
          <p style="font-size:12px;color:#999;margin:4px 0 0;text-transform:uppercase;letter-spacing:1px;">Dias restantes</p>
        </div>
      </div>

      <!-- Cycle Progress -->
      <div style="background:#ffffff;border-radius:12px;padding:20px;margin-bottom:16px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <span style="font-size:13px;font-weight:600;color:#1a1a2e;">Progreso del ciclo</span>
          <span style="font-size:13px;color:#999;">{cycle_pct}%</span>
        </div>
        <div style="background:#f0f0f0;border-radius:6px;height:8px;overflow:hidden;">
          <div style="background:{level_bg};height:100%;border-radius:6px;width:{cycle_pct}%;"></div>
        </div>
        <p style="font-size:12px;color:#bbb;margin:8px 0 0;">Dia {days_elapsed} de {config_days}</p>
      </div>

      <!-- Badges Section -->
      <div style="background:#ffffff;border-radius:12px;padding:20px;margin-bottom:16px;">
        {badges_html}
      </div>

      <!-- CTA -->
      <div style="text-align:center;margin:28px 0;">
        <a href="https://badge-tracker-12.preview.emergentagent.com/dashboard" style="display:inline-block;background:#1a1a2e;color:#ffffff;text-decoration:none;padding:14px 36px;border-radius:50px;font-size:14px;font-weight:600;letter-spacing:0.5px;">Ver mi dashboard</a>
      </div>

      <!-- Footer -->
      <div style="text-align:center;padding:16px 0;">
        <p style="font-size:11px;color:#ccc;margin:0;">The Balance Nation &middot; Pilates &amp; Fitness</p>
      </div>
    </div>
    </body></html>"""
    return subject, html

def send_brevo_email(to_email: str, to_name: str, subject: str, html_content: str):
    """Send a transactional email via Brevo. Fire-and-forget, logs errors."""
    if not BREVO_API_KEY:
        logger.warning("BREVO_API_KEY not set, skipping email send")
        return None
    try:
        email = sib_api_v3_sdk.SendSmtpEmail(
            sender={"email": BREVO_SENDER_EMAIL, "name": BREVO_SENDER_NAME},
            to=[{"email": to_email, "name": to_name}],
            subject=subject,
            html_content=html_content
        )
        response = brevo_email_api.send_transac_email(email)
        logger.info(f"Brevo email sent to {to_email}: {subject} (id={response.message_id})")
        return response
    except BrevoApiException as e:
        logger.error(f"Brevo API error sending to {to_email}: {e.status} {e.body}")
        return None
    except Exception as e:
        logger.error(f"Error sending Brevo email to {to_email}: {e}")
        return None

# ==================== GOOGLE WALLET SERVICE ====================

def ensure_wallet_class():
    """Create or update the loyalty pass class."""
    if not google_wallet_client or not GOOGLE_WALLET_ISSUER_ID:
        return None
    class_id = f"{GOOGLE_WALLET_ISSUER_ID}.{GOOGLE_WALLET_CLASS_SUFFIX}"
    
    new_class_data = {
        'id': class_id,
        'issuerName': 'The Balance Nation',
        'programName': 'TBN Rewards',
        'reviewStatus': 'UNDER_REVIEW',
        'hexBackgroundColor': '#1a1a2e',
        'programLogo': {
            'sourceUri': {'uri': 'https://customer-assets.emergentagent.com/job_70acfec1-837c-406b-bc22-f1c9335896b0/artifacts/0fm40gxy_Variacio%CC%81n_Negro.png'},
            'contentDescription': {'defaultValue': {'language': 'es', 'value': 'The Balance Nation Logo'}}
        },
        'localizedIssuerName': {'defaultValue': {'language': 'es', 'value': 'The Balance Nation'}},
        'localizedProgramName': {'defaultValue': {'language': 'es', 'value': 'Programa de Fidelizacion'}},
    }
    
    try:
        existing = google_wallet_client.loyaltyclass().get(resourceId=class_id).execute()
        # Update existing class with latest data
        existing.update(new_class_data)
        result = google_wallet_client.loyaltyclass().update(resourceId=class_id, body=existing).execute()
        logger.info(f"Updated wallet class: {class_id}")
        return result
    except GoogleHttpError as e:
        if e.resp.status != 404:
            logger.error(f"Wallet class check error: {e}")
            return None
    # Create new class
    try:
        result = google_wallet_client.loyaltyclass().insert(body=new_class_data).execute()
        logger.info(f"Created wallet class: {class_id}")
        return result
    except GoogleHttpError as e:
        logger.error(f"Failed to create wallet class: {e}")
        return None

def create_or_update_wallet_object(user: dict, nivel_nombre: str, checkins_periodo: int, total_checkins: int):
    """Create or update a wallet pass object for a user."""
    if not google_wallet_client or not GOOGLE_WALLET_ISSUER_ID:
        return None
    class_id = f"{GOOGLE_WALLET_ISSUER_ID}.{GOOGLE_WALLET_CLASS_SUFFIX}"
    user_id = user["user_id"]
    object_id = f"{GOOGLE_WALLET_ISSUER_ID}.{user_id.replace('-', '_')}_pass"
    nombre = f"{user.get('nombre', '')} {user.get('apellido', '')}".strip()

    pass_object = {
        'id': object_id,
        'classId': class_id,
        'state': 'ACTIVE',
        'accountId': user_id,
        'accountName': nombre,
        'loyaltyPoints': {
            'label': 'Visitas Periodo',
            'balance': {'int': checkins_periodo}
        },
        'secondaryLoyaltyPoints': {
            'label': 'Total Historico',
            'balance': {'int': total_checkins}
        },
        'textModulesData': [
            {'header': 'Nivel', 'body': nivel_nombre, 'id': 'nivel'},
            {'header': 'Visitas del Periodo', 'body': str(checkins_periodo), 'id': 'visitas_periodo'},
        ],
        'barcode': {
            'type': 'QR_CODE',
            'value': user_id,
            'alternateText': user.get('numero_socio', '')
        }
    }

    # Try update first, then create
    try:
        existing = google_wallet_client.loyaltyobject().get(resourceId=object_id).execute()
        # Update existing
        existing['accountName'] = nombre
        existing['loyaltyPoints'] = pass_object['loyaltyPoints']
        existing['secondaryLoyaltyPoints'] = pass_object['secondaryLoyaltyPoints']
        existing['textModulesData'] = pass_object['textModulesData']
        result = google_wallet_client.loyaltyobject().update(resourceId=object_id, body=existing).execute()
        logger.info(f"Updated wallet object: {object_id}")
        return result
    except GoogleHttpError as e:
        if e.resp.status != 404:
            logger.error(f"Wallet object update error: {e}")
            return None
    # Create new
    try:
        result = google_wallet_client.loyaltyobject().insert(body=pass_object).execute()
        logger.info(f"Created wallet object: {object_id}")
        return result
    except GoogleHttpError as e:
        logger.error(f"Failed to create wallet object: {e}")
        return None

def generate_wallet_link(user: dict, nivel_nombre: str, checkins_periodo: int, total_checkins: int) -> str:
    """Generate an 'Add to Google Wallet' JWT link for a user."""
    if not google_wallet_sa_info or not GOOGLE_WALLET_ISSUER_ID:
        return None
    class_id = f"{GOOGLE_WALLET_ISSUER_ID}.{GOOGLE_WALLET_CLASS_SUFFIX}"
    user_id = user["user_id"]
    object_id = f"{GOOGLE_WALLET_ISSUER_ID}.{user_id.replace('-', '_')}_pass"
    nombre = f"{user.get('nombre', '')} {user.get('apellido', '')}".strip()

    payload = {
        'loyaltyObjects': [{
            'id': object_id,
            'classId': class_id,
            'state': 'ACTIVE',
            'accountId': user_id,
            'accountName': nombre,
            'loyaltyPoints': {
                'label': 'Visitas Periodo',
                'balance': {'int': checkins_periodo}
            },
            'secondaryLoyaltyPoints': {
                'label': 'Total Historico',
                'balance': {'int': total_checkins}
            },
            'textModulesData': [
                {'header': 'Nivel', 'body': nivel_nombre, 'id': 'nivel'},
                {'header': 'Visitas del Periodo', 'body': str(checkins_periodo), 'id': 'visitas_periodo'},
            ],
            'barcode': {
                'type': 'QR_CODE',
                'value': user_id,
                'alternateText': user.get('numero_socio', '')
            }
        }]
    }

    claims = {
        'iss': google_wallet_sa_info['client_email'],
        'aud': 'google',
        'typ': 'savetowallet',
        'iat': int(datetime.now(timezone.utc).timestamp()),
        'payload': payload
    }

    try:
        token = jwt.encode(claims, google_wallet_sa_info['private_key'], algorithm='RS256')
        return f"https://pay.google.com/gp/v/save/{token}"
    except Exception as e:
        logger.error(f"Failed to generate wallet link: {e}")
        return None

# ==================== MODELS ====================

class UserCreate(BaseModel):
    nombre: str
    apellido: str
    email: EmailStr
    telefono: Optional[str] = None
    password: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    user_id: str
    nombre: str
    apellido: str
    numero_socio: str
    email: str
    telefono: str
    role: str
    nivel_actual: int
    total_checkins: int
    checkins_periodo: int
    picture: Optional[str] = None
    created_at: str

class CheckInCreate(BaseModel):
    user_id: str

class CheckInResponse(BaseModel):
    checkin_id: str
    user_id: str
    validated: bool
    validated_by: Optional[str] = None
    created_at: str
    validated_at: Optional[str] = None

class LevelCreate(BaseModel):
    nombre: str
    color_bg: str
    color_text: str
    color_border: str
    min_checkins: int
    orden: int
    checkins_requeridos: int = 4
    descripcion_tarjeta: str = ""
    beneficios: str = ""

class LevelResponse(BaseModel):
    level_id: str
    nombre: str
    color_bg: str
    color_text: str
    color_border: str
    min_checkins: int
    orden: int
    checkins_requeridos: Optional[int] = 4
    descripcion_tarjeta: Optional[str] = ""
    beneficios: Optional[str] = ""

class BadgeCreate(BaseModel):
    nombre: str
    descripcion: str
    condicion: str = ""
    categoria_id: Optional[str] = None
    familia_id: Optional[str] = None
    icono: str
    icono_tipo: str = "lucide"
    requisito_tipo: str  # "checkins", "racha", "individual", "progresivo", "acumulativo"
    requisito_valor: int = 0
    dificultad: str = "1"  # "1"=Facil, "2"=Medio, "3"=Dificil, "4"=Elite
    orden_familia: int = 0
    activo: bool = True

class BadgeResponse(BaseModel):
    badge_id: str
    nombre: str
    descripcion: str
    condicion: str = ""
    categoria_id: Optional[str] = None
    familia_id: Optional[str] = None
    icono: str
    icono_tipo: str = "lucide"
    requisito_tipo: str
    requisito_valor: int = 0
    dificultad: str = "1"
    orden_familia: int = 0
    activo: bool
    created_at: str

class SucursalCreate(BaseModel):
    nombre: str
    direccion: str
    activa: bool = True

class SucursalResponse(BaseModel):
    sucursal_id: str
    nombre: str
    direccion: str
    activa: bool
    created_at: str

class StaffCreate(BaseModel):
    nombre: str
    apellido: str
    email: EmailStr
    telefono: str
    password: str
    role: str = "staff"  # "staff"
    sucursal_id: Optional[str] = None
    permisos: List[str] = []  # ["checkins", "usuarios", "badges", "niveles", "config"]

class UserBadgeResponse(BaseModel):
    user_badge_id: str
    user_id: str
    badge_id: str
    badge_nombre: str
    badge_icono: str
    earned_at: str
    validated_by: Optional[str] = None

class ConfigUpdate(BaseModel):
    retention_period_days: Optional[int] = None
    checkins_required_retention: Optional[int] = None
    card_description: Optional[str] = None
    terminos_condiciones: Optional[str] = None

class ConfigResponse(BaseModel):
    config_id: str
    retention_period_days: int
    checkins_required_retention: int
    card_description: str
    terminos_condiciones: str = ""

class NotificationResponse(BaseModel):
    notification_id: str
    user_id: str
    tipo: str
    mensaje: str
    leido: bool
    created_at: str

# ==================== HELPERS ====================

def generate_socio_number():
    return f"PIL-{uuid.uuid4().hex[:8].upper()}"

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

def create_jwt_token(user_id: str, email: str, role: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request) -> dict:
    # Check cookie first
    session_token = request.cookies.get("session_token")
    
    # Then check Authorization header
    if not session_token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_token = auth_header.split(" ")[1]
    
    if not session_token:
        raise HTTPException(status_code=401, detail="No autenticado")
    
    # Check if it's a Google OAuth session
    session_doc = await db.user_sessions.find_one({"session_token": session_token}, {"_id": 0})
    if session_doc:
        expires_at = session_doc.get("expires_at")
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=401, detail="Sesión expirada")
        
        user = await db.users.find_one({"user_id": session_doc["user_id"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        return user
    
    # Try JWT token
    try:
        payload = jwt.decode(session_token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"user_id": payload["user_id"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")

async def require_admin(request: Request) -> dict:
    """Require superadmin or staff role."""
    user = await get_current_user(request)
    if user.get("role") not in ["superadmin", "staff"]:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    return user

async def require_superadmin(request: Request) -> dict:
    """Require superadmin role only."""
    user = await get_current_user(request)
    if user.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Solo superadmin puede realizar esta acción")
    return user

async def get_user_level(total_checkins: int) -> dict:
    levels = await db.levels.find({}, {"_id": 0}).sort("min_checkins", -1).to_list(100)
    for level in levels:
        if total_checkins >= level["min_checkins"]:
            return level
    # Return first level if no match
    if levels:
        return min(levels, key=lambda x: x["orden"])
    return {"orden": 1, "nombre": "Sin nivel", "checkins_requeridos": 4}

async def check_user_cycle_and_level(user: dict) -> dict:
    """
    Check and update user's level based on their individual cycle.
    Returns updated user data and any level changes.
    
    Logic:
    1. Check if the user's evaluation period has ended
    2. If period ended:
       - If checkins_periodo < required to maintain level -> Degrade
       - Reset checkins_periodo and periodo_inicio for new cycle
    3. During active period:
       - If checkins_periodo >= required for next level -> Level up immediately
    """
    config = await db.app_config.find_one({}, {"_id": 0})
    retention_days = config.get("retention_period_days", 30) if config else 30
    
    # Get all levels
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    if not levels:
        return {"changed": False, "user": user}
    
    level_by_orden = {l["orden"]: l for l in levels}
    min_orden = min(l["orden"] for l in levels)
    max_orden = max(l["orden"] for l in levels)
    
    user_id = user["user_id"]
    current_nivel = user.get("nivel_actual", 1)
    checkins_periodo = user.get("checkins_periodo", 0)
    
    # Parse periodo_inicio
    periodo_inicio_str = user.get("periodo_inicio")
    if periodo_inicio_str:
        try:
            periodo_inicio = datetime.fromisoformat(periodo_inicio_str.replace('Z', '+00:00'))
            if periodo_inicio.tzinfo is None:
                periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
        except:
            periodo_inicio = datetime.now(timezone.utc)
    else:
        # Use created_at as initial periodo_inicio
        created_at_str = user.get("created_at", datetime.now(timezone.utc).isoformat())
        try:
            periodo_inicio = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
            if periodo_inicio.tzinfo is None:
                periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
        except:
            periodo_inicio = datetime.now(timezone.utc)
    
    now = datetime.now(timezone.utc)
    days_in_cycle = (now - periodo_inicio).days
    
    changes = {"changed": False, "level_up": False, "level_down": False, "cycle_reset": False}
    new_nivel = current_nivel
    new_checkins_periodo = checkins_periodo
    new_periodo_inicio = periodo_inicio
    notifications = []
    
    # Check if evaluation period has ended
    if days_in_cycle >= retention_days:
        changes["cycle_reset"] = True
        
        # Check if user met requirements to maintain current level
        current_level = level_by_orden.get(current_nivel)
        if current_level and current_nivel > min_orden:
            checkins_required = current_level.get("checkins_requeridos", 4)
            
            if checkins_periodo < checkins_required:
                # Degrade level
                new_nivel = current_nivel - 1
                changes["level_down"] = True
                changes["changed"] = True
                
                new_level_name = level_by_orden.get(new_nivel, {}).get("nombre", f"Nivel {new_nivel}")
                notifications.append({
                    "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                    "user_id": user_id,
                    "tipo": "nivel_down",
                    "mensaje": f"Tu nivel ha bajado a {new_level_name}. Necesitabas {checkins_required} visitas para mantener tu nivel, tuviste {checkins_periodo}.",
                    "leido": False,
                    "created_at": now.isoformat()
                })
                
                # Send level down email
                try:
                    user_email = user.get("email", "")
                    user_name = user.get("nombre", "")
                    if user_email:
                        new_level_info = level_by_orden.get(new_nivel, {})
                        lv_bg = _extract_solid_color(new_level_info.get("color_bg"))
                        lv_text = new_level_info.get("color_text", "#ffffff")
                        subj, html = build_level_down_email(user_name, new_level_name, checkins_periodo, checkins_required, lv_bg, lv_text)
                        send_brevo_email(user_email, user_name, subj, html)
                except Exception as e:
                    logger.error(f"Failed to send level down email: {e}")
        
        # Reset cycle
        new_checkins_periodo = 0
        new_periodo_inicio = now
        
        if not changes["level_down"]:
            # Maintained level - send notification
            current_level_name = level_by_orden.get(current_nivel, {}).get("nombre", f"Nivel {current_nivel}")
            notifications.append({
                "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                "user_id": user_id,
                "tipo": "ciclo_reset",
                "mensaje": f"Tu período de evaluación ha terminado. ¡Mantuviste tu nivel {current_level_name}! Nuevo ciclo iniciado.",
                "leido": False,
                "created_at": now.isoformat()
            })
    
    # Update database
    update_data = {
        "nivel_actual": new_nivel,
        "checkins_periodo": new_checkins_periodo,
        "periodo_inicio": new_periodo_inicio.isoformat()
    }
    
    await db.users.update_one({"user_id": user_id}, {"$set": update_data})
    
    # Insert notifications
    for notif in notifications:
        await db.notifications.insert_one(notif)
    
    # Return updated user
    updated_user = {**user, **update_data}
    changes["user"] = updated_user
    changes["notifications"] = notifications
    changes["days_in_cycle"] = days_in_cycle if days_in_cycle < retention_days else 0
    changes["days_remaining"] = max(0, retention_days - days_in_cycle) if days_in_cycle < retention_days else retention_days
    
    return changes

async def process_checkin_level_update(user: dict, new_checkins_periodo: int) -> dict:
    """
    Check if user should level up after a check-in.
    Level up happens immediately when checkins_periodo reaches the requirement for the next level.
    """
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    if not levels:
        return {"level_up": False}
    
    level_by_orden = {l["orden"]: l for l in levels}
    max_orden = max(l["orden"] for l in levels)
    
    current_nivel = user.get("nivel_actual", 1)
    user_id = user["user_id"]
    
    # Check if there's a next level
    if current_nivel >= max_orden:
        return {"level_up": False}
    
    next_level = level_by_orden.get(current_nivel + 1)
    if not next_level:
        return {"level_up": False}
    
    # Check if user reached the check-ins required for next level
    checkins_for_next = next_level.get("min_checkins", 999)
    
    if new_checkins_periodo >= checkins_for_next:
        # Level up!
        new_nivel = current_nivel + 1
        
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {"nivel_actual": new_nivel}}
        )
        
        # Create notification
        notification = {
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "tipo": "nivel",
            "mensaje": f"¡Felicidades! Has subido al nivel {next_level['nombre']}",
            "leido": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
        
        # Send level up email
        try:
            user_email = user.get("email", "")
            user_name = user.get("nombre", "")
            if user_email:
                lv_bg = _extract_solid_color(next_level.get("color_bg"))
                lv_text = next_level.get("color_text", "#ffffff")
                subj, html = build_level_up_email(user_name, next_level['nombre'], new_checkins_periodo, lv_bg, lv_text)
                send_brevo_email(user_email, user_name, subj, html)
        except Exception as e:
            logger.error(f"Failed to send level up email: {e}")
        
        return {
            "level_up": True,
            "new_nivel": new_nivel,
            "new_level_name": next_level["nombre"]
        }
    
    return {"level_up": False}
    if levels:
        return levels[-1]
    return {"level_id": "default", "nombre": "Bronce", "color_bg": "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)", "color_text": "#5C4D3C", "color_border": "#C7B299", "orden": 1}

async def calculate_user_streak(user_id: str) -> int:
    """Calculate consecutive daily check-in streak for a user"""
    checkins = await db.checkins.find(
        {"user_id": user_id},
        {"_id": 0, "created_at": 1}
    ).sort("created_at", -1).to_list(1000)
    
    if not checkins:
        return 0
    
    checkin_dates = set()
    for c in checkins:
        try:
            dt = datetime.fromisoformat(c["created_at"].replace('Z', '+00:00'))
            checkin_dates.add(dt.date())
        except Exception:
            pass
    
    today = datetime.now(timezone.utc).date()
    current_date = today
    if current_date not in checkin_dates:
        current_date = today - timedelta(days=1)
        if current_date not in checkin_dates:
            return 0
    
    streak = 0
    while current_date in checkin_dates:
        streak += 1
        current_date -= timedelta(days=1)
    
    return streak


async def check_category_daily_limit(user_id: str, categoria_id: str) -> bool:
    """Check if user already had a badge validated in this category today (Mexico City time)"""
    if not categoria_id:
        return False
    from zoneinfo import ZoneInfo
    mexico_tz = ZoneInfo("America/Mexico_City")
    now_mx = datetime.now(mexico_tz)
    today_start_mx = now_mx.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end_mx = today_start_mx + timedelta(days=1)
    # Convert to UTC for comparison with stored ISO strings
    today_start_utc = today_start_mx.astimezone(timezone.utc).isoformat()
    today_end_utc = today_end_mx.astimezone(timezone.utc).isoformat()
    existing = await db.badge_validations.find_one({
        "user_id": user_id,
        "categoria_id": categoria_id,
        "validated_at": {"$gte": today_start_utc, "$lt": today_end_utc}
    })
    return existing is not None


async def record_badge_validation(user_id: str, badge_id: str, categoria_id: str, validated_by: str):
    """Record a badge validation for daily category tracking"""
    doc = {
        "validation_id": f"bv_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "badge_id": badge_id,
        "categoria_id": categoria_id,
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "validated_by": validated_by
    }
    await db.badge_validations.insert_one(doc)


async def check_and_award_badges(user_id: str):
    """Check if user qualifies for any new badges (auto-awarded types: checkins, racha)"""
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        return
    
    active_badges = await db.badges.find({"activo": True}, {"_id": 0}).to_list(100)
    earned_badges = await db.user_badges.find({"user_id": user_id}, {"_id": 0}).to_list(100)
    earned_badge_ids = [b["badge_id"] for b in earned_badges]
    
    streak = None  # lazy compute
    
    for badge in active_badges:
        if badge["badge_id"] in earned_badge_ids:
            continue
        
        qualified = False
        if badge["requisito_tipo"] == "checkins" and user.get("total_checkins", 0) >= badge.get("requisito_valor", 0):
            qualified = True
        elif badge["requisito_tipo"] == "nivel" and user.get("nivel_actual", 1) >= badge.get("requisito_valor", 0):
            qualified = True
        elif badge["requisito_tipo"] == "racha":
            if streak is None:
                streak = await calculate_user_streak(user_id)
            if streak >= badge.get("requisito_valor", 0):
                qualified = True
        
        if qualified:
            user_badge = {
                "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
                "user_id": user_id,
                "badge_id": badge["badge_id"],
                "earned_at": datetime.now(timezone.utc).isoformat(),
                "validated_by": None
            }
            await db.user_badges.insert_one(user_badge)
            
            # Create notification
            notification = {
                "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                "user_id": user_id,
                "tipo": "badge",
                "mensaje": f"¡Felicidades! Has obtenido el badge '{badge['nombre']}'",
                "leido": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)

    # Retroactive cascade: if user earned a progresivo badge, auto-award lower-difficulty siblings
    earned_badges = await db.user_badges.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    earned_badge_ids = set(b["badge_id"] for b in earned_badges)
    
    for earned_ub in earned_badges:
        eb = await db.badges.find_one({"badge_id": earned_ub["badge_id"], "activo": True}, {"_id": 0})
        if not eb or eb.get("requisito_tipo") != "progresivo" or not eb.get("familia_id"):
            continue
        eb_dif = int(eb.get("dificultad", "1"))
        if eb_dif <= 1:
            continue
        siblings = await db.badges.find(
            {"familia_id": eb["familia_id"], "activo": True, "requisito_tipo": "progresivo"},
            {"_id": 0}
        ).to_list(100)
        for sib in siblings:
            if sib["badge_id"] in earned_badge_ids:
                continue
            if int(sib.get("dificultad", "1")) >= eb_dif:
                continue
            now_iso = datetime.now(timezone.utc).isoformat()
            await db.user_badges.insert_one({
                "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
                "user_id": user_id, "badge_id": sib["badge_id"],
                "earned_at": now_iso, "validated_by": None
            })
            await db.notifications.insert_one({
                "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                "user_id": user_id, "tipo": "badge",
                "mensaje": f"¡Badge '{sib['nombre']}' otorgado automaticamente!",
                "leido": False, "created_at": now_iso
            })
            earned_badge_ids.add(sib["badge_id"])

# ==================== AUTH ROUTES ====================

@auth_router.post("/register")
async def register(user: UserCreate, response: Response):
    existing = await db.users.find_one({"email": user.email}, {"_id": 0})
    if existing:
        raise HTTPException(
            status_code=400, 
            detail="Este correo ya está registrado. ¿Quizás quieres iniciar sesión?"
        )
    
    if not user.password:
        raise HTTPException(status_code=400, detail="La contraseña es requerida.")
    
    if len(user.password) < 6:
        raise HTTPException(
            status_code=400, 
            detail="La contraseña debe tener al menos 6 caracteres."
        )
    
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    numero_socio = generate_socio_number()
    
    user_doc = {
        "user_id": user_id,
        "nombre": user.nombre,
        "apellido": user.apellido,
        "numero_socio": numero_socio,
        "email": user.email,
        "telefono": user.telefono,
        "password_hash": hash_password(user.password),
        "role": "alumno",
        "nivel_actual": 1,
        "total_checkins": 0,
        "checkins_periodo": 0,
        "periodo_inicio": datetime.now(timezone.utc).isoformat(),
        "picture": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    # Remove _id added by MongoDB
    if "_id" in user_doc:
        del user_doc["_id"]
    
    token = create_jwt_token(user_id, user.email, "alumno")
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=JWT_EXPIRATION_HOURS * 3600
    )
    
    del user_doc["password_hash"]
    
    # Send welcome email (fire-and-forget)
    try:
        # Get first level colors
        first_level = await db.levels.find_one({"orden": 1}, {"_id": 0})
        lv_name = first_level["nombre"] if first_level else "TBN Club"
        lv_bg = _extract_solid_color(first_level.get("color_bg")) if first_level else "#1a1a2e"
        lv_text = first_level.get("color_text", "#ffffff") if first_level else "#ffffff"
        subj, html = build_welcome_email(user.nombre, lv_name, lv_bg, lv_text)
        send_brevo_email(user.email, user.nombre, subj, html)
    except Exception as e:
        logger.error(f"Failed to send welcome email: {e}")
    
    return {"user": user_doc, "token": token}

@auth_router.post("/login")
async def login(credentials: UserLogin, response: Response):
    # Check if user exists
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user:
        raise HTTPException(
            status_code=401, 
            detail="Usuario no registrado. Verifica que el correo sea correcto."
        )
    
    # Check if user has password (might be Google OAuth user)
    if not user.get("password_hash"):
        raise HTTPException(
            status_code=401, 
            detail="Esta cuenta fue creada con Google. Usa 'Iniciar con Google' para acceder."
        )
    
    # Verify password
    if not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(
            status_code=401, 
            detail="Contraseña incorrecta. Verifica e intenta de nuevo."
        )
    
    token = create_jwt_token(user["user_id"], user["email"], user["role"])
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=JWT_EXPIRATION_HOURS * 3600
    )
    
    user_response = {k: v for k, v in user.items() if k != "password_hash"}
    return {"user": user_response, "token": token}

@auth_router.get("/session")
async def get_session(request: Request):
    """Exchange Google OAuth session_id for user data"""
    session_id = request.headers.get("X-Session-ID")
    if not session_id:
        raise HTTPException(status_code=400, detail="Session ID requerido")
    
    import requests
    try:
        resp = requests.get(
            "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
            headers={"X-Session-ID": session_id}
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=401, detail="Sesión inválida")
        
        oauth_data = resp.json()
    except Exception as e:
        logger.error(f"Error fetching OAuth data: {e}")
        raise HTTPException(status_code=500, detail="Error de autenticación")
    
    # Check if user exists
    user = await db.users.find_one({"email": oauth_data["email"]}, {"_id": 0})
    
    if not user:
        # Create new user
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        numero_socio = generate_socio_number()
        
        name_parts = oauth_data.get("name", "Usuario").split(" ", 1)
        nombre = name_parts[0]
        apellido = name_parts[1] if len(name_parts) > 1 else ""
        
        user = {
            "user_id": user_id,
            "nombre": nombre,
            "apellido": apellido,
            "numero_socio": numero_socio,
            "email": oauth_data["email"],
            "telefono": "",
            "password_hash": None,
            "role": "alumno",
            "nivel_actual": 1,
            "total_checkins": 0,
            "checkins_periodo": 0,
            "periodo_inicio": datetime.now(timezone.utc).isoformat(),
            "picture": oauth_data.get("picture"),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(user)
        
        # Send welcome email for new OAuth user
        try:
            first_level = await db.levels.find_one({"orden": 1}, {"_id": 0})
            lv_name = first_level["nombre"] if first_level else "TBN Club"
            lv_bg = _extract_solid_color(first_level.get("color_bg")) if first_level else "#1a1a2e"
            lv_text = first_level.get("color_text", "#ffffff") if first_level else "#ffffff"
            subj, html = build_welcome_email(nombre, lv_name, lv_bg, lv_text)
            send_brevo_email(oauth_data["email"], nombre, subj, html)
        except Exception as e:
            logger.error(f"Failed to send welcome email (OAuth): {e}")
    else:
        user_id = user["user_id"]
        # Update picture if changed
        if oauth_data.get("picture") and oauth_data["picture"] != user.get("picture"):
            await db.users.update_one({"user_id": user_id}, {"$set": {"picture": oauth_data["picture"]}})
            user["picture"] = oauth_data["picture"]
    
    # Store session
    session_token = oauth_data.get("session_token", f"sess_{uuid.uuid4().hex}")
    session_doc = {
        "session_id": f"session_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "session_token": session_token,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.user_sessions.insert_one(session_doc)
    
    user_response = {k: v for k, v in user.items() if k != "password_hash"}
    return {"user": user_response, "session_token": session_token}

@auth_router.get("/me")
async def get_me(request: Request):
    user = await get_current_user(request)
    
    # For alumnos, check and update cycle/level automatically
    if user.get("role") == "alumno":
        cycle_check = await check_user_cycle_and_level(user)
        if cycle_check.get("changed"):
            user = cycle_check["user"]
    
    user_response = {k: v for k, v in user.items() if k != "password_hash"}
    
    # Get current level info
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_by_orden = {l["orden"]: l for l in levels}
    current_level = level_by_orden.get(user.get("nivel_actual", 1), {})
    user_response["nivel_info"] = current_level
    
    # Add cycle info for alumnos
    if user.get("role") == "alumno":
        config = await db.app_config.find_one({}, {"_id": 0})
        retention_days = config.get("retention_period_days", 30) if config else 30
        
        periodo_inicio_str = user.get("periodo_inicio")
        if periodo_inicio_str:
            try:
                periodo_inicio = datetime.fromisoformat(periodo_inicio_str.replace('Z', '+00:00'))
                if periodo_inicio.tzinfo is None:
                    periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
            except:
                periodo_inicio = datetime.now(timezone.utc)
        else:
            periodo_inicio = datetime.now(timezone.utc)
        
        now = datetime.now(timezone.utc)
        days_in_cycle = (now - periodo_inicio).days
        days_remaining = max(0, retention_days - days_in_cycle)
        
        # Get next level requirements
        next_nivel = user.get("nivel_actual", 1) + 1
        next_level = level_by_orden.get(next_nivel)
        
        user_response["cycle_info"] = {
            "periodo_inicio": periodo_inicio.isoformat(),
            "days_in_cycle": days_in_cycle,
            "days_remaining": days_remaining,
            "retention_period_days": retention_days,
            "checkins_periodo": user.get("checkins_periodo", 0),
            "checkins_to_maintain": current_level.get("checkins_requeridos", 4),
            "checkins_to_level_up": next_level.get("min_checkins") if next_level else None,
            "next_level_name": next_level.get("nombre") if next_level else None
        }
    
    return user_response

@auth_router.post("/logout")
async def logout(request: Request, response: Response):
    session_token = request.cookies.get("session_token")
    if session_token:
        await db.user_sessions.delete_one({"session_token": session_token})
    
    response.delete_cookie(key="session_token", path="/", samesite="none", secure=True)
    return {"message": "Sesión cerrada"}

# ==================== USERS ROUTES ====================

# Staff routes must be defined BEFORE /{user_id} routes to avoid route conflicts
@users_router.post("/staff")
async def create_staff(staff: StaffCreate, request: Request):
    """Create a staff member (superadmin only)"""
    current_user = await get_current_user(request)
    if current_user["role"] != "superadmin":
        raise HTTPException(status_code=403, detail="Solo superadmin puede crear staff")
    
    existing = await db.users.find_one({"email": staff.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="El email ya está registrado")
    
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    
    staff_doc = {
        "user_id": user_id,
        "nombre": staff.nombre,
        "apellido": staff.apellido,
        "numero_socio": f"STAFF-{uuid.uuid4().hex[:6].upper()}",
        "email": staff.email,
        "telefono": staff.telefono,
        "password_hash": hash_password(staff.password),
        "role": "staff",
        "sucursal_id": staff.sucursal_id,
        "permisos": staff.permisos if staff.permisos else ["checkins"],
        "nivel_actual": 0,
        "total_checkins": 0,
        "checkins_periodo": 0,
        "periodo_inicio": datetime.now(timezone.utc).isoformat(),
        "picture": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(staff_doc)
    if "_id" in staff_doc:
        del staff_doc["_id"]
    del staff_doc["password_hash"]
    
    # Send welcome email to new staff
    try:
        app_url = os.environ.get("APP_PUBLIC_URL", "https://badge-tracker-12.preview.emergentagent.com")
        subj = "Bienvenido al equipo - The Balance Nation"
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{_email_base_style()}</head><body>
        <div class="wrapper">
          <div class="card">
            <div class="logo-bar">
              {_logo_html()}
              <div class="divider"></div>
            </div>
            <div class="content">
              <h2>Bienvenido al equipo, {staff.nombre}</h2>
              <p class="subtitle">Tu cuenta de Staff ha sido creada</p>
              <p>A partir de ahora podras registrar check-ins, validar badges y dar de alta alumnos en The Balance Nation.</p>
              <div class="info-card">
                <div class="info-row">
                  <span class="info-label">Tu email</span>
                  <span class="info-value">{staff.email}</span>
                </div>
                <div style="border-top:1px solid #f0f0f0;margin:8px 0;"></div>
                <div class="info-row">
                  <span class="info-label">Contrasena</span>
                  <span class="info-value">La que te proporcionaron</span>
                </div>
              </div>
              <p style="text-align:center;margin-top:28px;">
                <a href="{app_url}" class="cta-btn" style="color:#ffffff;">Iniciar Sesion</a>
              </p>
            </div>
            <div class="footer-text">
              <p>The Balance Nation &middot; Pilates &amp; Fitness</p>
            </div>
          </div>
        </div>
        </body></html>"""
        send_brevo_email(staff.email, staff.nombre, subj, html)
    except Exception as e:
        logger.error(f"Failed to send staff welcome email: {e}")
    
    return staff_doc

@users_router.get("/staff")
async def list_staff(request: Request):
    """List all staff members (superadmin only)"""
    current_user = await get_current_user(request)
    if current_user["role"] != "superadmin":
        raise HTTPException(status_code=403, detail="Solo superadmin puede ver staff")
    
    staff = await db.users.find({"role": "staff"}, {"_id": 0, "password_hash": 0}).to_list(1000)
    return staff

@users_router.delete("/staff/{user_id}")
async def delete_staff(user_id: str, request: Request):
    """Delete a staff member (superadmin only)"""
    current_user = await get_current_user(request)
    if current_user["role"] != "superadmin":
        raise HTTPException(status_code=403, detail="Solo superadmin puede eliminar staff")
    
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if user["role"] != "staff":
        raise HTTPException(status_code=400, detail="Solo se pueden eliminar usuarios staff")
    
    await db.users.delete_one({"user_id": user_id})
    return {"message": "Staff eliminado"}

@users_router.put("/staff/{user_id}")
async def update_staff(user_id: str, request: Request):
    """Update a staff member (superadmin only)"""
    current_user = await get_current_user(request)
    if current_user["role"] != "superadmin":
        raise HTTPException(status_code=403, detail="Solo superadmin puede editar staff")
    
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if user["role"] != "staff":
        raise HTTPException(status_code=400, detail="Solo se pueden editar usuarios staff")
    
    body = await request.json()
    updates = {}
    for field in ["nombre", "apellido", "email", "telefono"]:
        if field in body and body[field]:
            updates[field] = body[field]
    if "password" in body and body["password"]:
        updates["password_hash"] = hash_password(body["password"])
    
    if not updates:
        raise HTTPException(status_code=400, detail="No hay campos para actualizar")
    
    # Check email uniqueness if changing email
    if "email" in updates and updates["email"] != user.get("email"):
        existing = await db.users.find_one({"email": updates["email"]}, {"_id": 0})
        if existing:
            raise HTTPException(status_code=400, detail="El email ya está registrado")
    
    await db.users.update_one({"user_id": user_id}, {"$set": updates})
    updated = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    return updated

@users_router.get("/")
async def get_users(request: Request, tipo: str = "alumnos", include_badges: bool = False):
    """Get users - defaults to alumnos only for admin view"""
    await require_admin(request)
    
    if tipo == "alumnos":
        # Only return alumnos (for main user management)
        users = await db.users.find({"role": "alumno"}, {"_id": 0, "password_hash": 0}).to_list(1000)
    elif tipo == "staff":
        # Return admin/staff users (for config section)
        users = await db.users.find({"role": {"$in": ["superadmin", "staff"]}}, {"_id": 0, "password_hash": 0}).to_list(1000)
    else:
        # Return all
        users = await db.users.find({}, {"_id": 0, "password_hash": 0}).to_list(1000)
    
    # Enrich with badge count and level name if requested
    if include_badges or tipo == "alumnos":
        levels = await db.levels.find({}, {"_id": 0}).to_list(100)
        level_map = {l["orden"]: l["nombre"] for l in levels}
        # Get all active badge IDs for filtering
        active_badge_ids = [b["badge_id"] for b in await db.badges.find({"activo": True}, {"_id": 0, "badge_id": 1}).to_list(1000)]
        
        for user in users:
            # Count only badges that still exist and are active
            badge_count = await db.user_badges.count_documents({
                "user_id": user["user_id"],
                "badge_id": {"$in": active_badge_ids}
            })
            user["badges_count"] = badge_count
            # Add level name
            user["nivel_nombre"] = level_map.get(user.get("nivel_actual", 1), "Sin nivel")
    
    return users

@users_router.get("/{user_id}")
async def get_user(user_id: str, request: Request):
    current_user = await get_current_user(request)
    if current_user["user_id"] != user_id and current_user["role"] == "alumno":
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    level = await get_user_level(user.get("total_checkins", 0))
    user["nivel_info"] = level
    
    return user

@users_router.put("/{user_id}")
async def update_user(user_id: str, updates: dict, request: Request):
    current_user = await get_current_user(request)
    if current_user["user_id"] != user_id and current_user["role"] == "alumno":
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    # Prevent changing sensitive fields
    safe_updates = {k: v for k, v in updates.items() if k not in ["user_id", "password_hash", "role", "numero_socio"]}
    
    if current_user["role"] in ["superadmin"] and "role" in updates:
        safe_updates["role"] = updates["role"]
    
    await db.users.update_one({"user_id": user_id}, {"$set": safe_updates})
    
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    return user

@users_router.delete("/{user_id}")
async def delete_user(user_id: str, request: Request):
    await require_superadmin(request)
    result = await db.users.delete_one({"user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # Clean up related data
    await db.checkins.delete_many({"user_id": user_id})
    await db.user_badges.delete_many({"user_id": user_id})
    await db.notifications.delete_many({"user_id": user_id})
    
    return {"message": "Usuario eliminado"}

# ==================== CHECKINS ROUTES ====================

@checkins_router.post("/")
async def create_checkin(checkin: CheckInCreate, request: Request):
    admin = await require_admin(request)
    
    user = await db.users.find_one({"user_id": checkin.user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # Check if user already has a check-in today (limit 1 per day)
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    existing_checkin_today = await db.checkins.find_one({
        "user_id": checkin.user_id,
        "created_at": {
            "$gte": today_start.isoformat(),
            "$lt": today_end.isoformat()
        }
    })
    
    if existing_checkin_today:
        raise HTTPException(
            status_code=400, 
            detail="Este usuario ya tiene un check-in registrado hoy. Solo se permite 1 check-in por día."
        )
    
    # First check if user's cycle needs to be evaluated/reset
    cycle_check = await check_user_cycle_and_level(user)
    if cycle_check["changed"]:
        user = cycle_check["user"]
    
    checkin_doc = {
        "checkin_id": f"chk_{uuid.uuid4().hex[:12]}",
        "user_id": checkin.user_id,
        "validated": True,
        "validated_by": admin["user_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "method": "manual"
    }
    
    await db.checkins.insert_one(checkin_doc)
    
    # Update user stats
    new_total = user.get("total_checkins", 0) + 1
    new_checkins_periodo = user.get("checkins_periodo", 0) + 1
    
    await db.users.update_one(
        {"user_id": checkin.user_id},
        {"$set": {
            "total_checkins": new_total,
            "checkins_periodo": new_checkins_periodo
        }}
    )
    
    # Check for immediate level up based on checkins_periodo
    user["checkins_periodo"] = new_checkins_periodo
    level_result = await process_checkin_level_update(user, new_checkins_periodo)
    
    # Check for badges
    await check_and_award_badges(checkin.user_id)
    
    # Get level name for notification
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_by_orden = {l["orden"]: l for l in levels}
    final_nivel = level_result.get("new_nivel", user.get("nivel_actual", 1))
    nivel_nombre = level_by_orden.get(final_nivel, {}).get("nombre", f"Nivel {final_nivel}")
    
    # Create checkin_validado notification for real-time display on alumno dashboard
    checkin_notification = {
        "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
        "user_id": checkin.user_id,
        "tipo": "checkin_validado",
        "mensaje": f"¡Check-in validado! Total visitas: {new_total}",
        "leido": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "extra_data": {
            "checkin_id": checkin_doc["checkin_id"],
            "total_checkins": new_total,
            "nivel_nombre": nivel_nombre,
            "level_up": level_result.get("level_up", False),
            "new_level": level_result.get("new_level_name") if level_result.get("level_up") else None
        }
    }
    await db.notifications.insert_one(checkin_notification)
    
    # Update Google Wallet pass in background
    try:
        if google_wallet_client:
            create_or_update_wallet_object(user, nivel_nombre, new_checkins_periodo, new_total)
    except Exception as e:
        logger.error(f"Failed to update wallet on checkin: {e}")
    
    if "_id" in checkin_doc:
        del checkin_doc["_id"]
    
    checkin_doc["level_up"] = level_result.get("level_up", False)
    if level_result.get("level_up"):
        checkin_doc["new_level"] = level_result.get("new_level_name")
    
    return checkin_doc

@checkins_router.get("/")
async def get_checkins(request: Request, user_id: Optional[str] = None):
    current_user = await get_current_user(request)
    
    query = {}
    if user_id:
        if current_user["role"] == "alumno" and current_user["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="Acceso denegado")
        query["user_id"] = user_id
    elif current_user["role"] == "alumno":
        query["user_id"] = current_user["user_id"]
    
    checkins = await db.checkins.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return checkins

@checkins_router.get("/pending")
async def get_pending_checkins(request: Request):
    await require_admin(request)
    checkins = await db.checkins.find({"validated": False}, {"_id": 0}).to_list(1000)
    return checkins

@checkins_router.post("/qr")
async def checkin_by_qr(data: dict, request: Request):
    """
    Create a check-in by scanning a QR code.
    The QR code contains either user_id or numero_socio.
    """
    admin = await require_admin(request)
    
    qr_data = data.get("qr_data", "")
    
    if not qr_data:
        raise HTTPException(status_code=400, detail="Código QR vacío")
    
    # Try to find user by user_id or numero_socio
    user = await db.users.find_one(
        {"$or": [{"user_id": qr_data}, {"numero_socio": qr_data}]},
        {"_id": 0}
    )
    
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado con este código QR")
    
    if user.get("role") != "alumno":
        raise HTTPException(status_code=400, detail="El código QR no corresponde a un alumno")
    
    # Check if user already has a check-in today (limit 1 per day)
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    existing_checkin_today = await db.checkins.find_one({
        "user_id": user["user_id"],
        "created_at": {
            "$gte": today_start.isoformat(),
            "$lt": today_end.isoformat()
        }
    })
    
    if existing_checkin_today:
        raise HTTPException(
            status_code=400, 
            detail="Este usuario ya tiene un check-in registrado hoy. Solo se permite 1 check-in por día."
        )
    
    # First check if user's cycle needs to be evaluated/reset
    cycle_check = await check_user_cycle_and_level(user)
    if cycle_check["changed"]:
        user = cycle_check["user"]
    
    # Create check-in
    checkin_doc = {
        "checkin_id": f"chk_{uuid.uuid4().hex[:12]}",
        "user_id": user["user_id"],
        "validated": True,
        "validated_by": admin["user_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "method": "qr"
    }
    
    await db.checkins.insert_one(checkin_doc)
    
    # Update user stats
    new_total = user.get("total_checkins", 0) + 1
    new_checkins_periodo = user.get("checkins_periodo", 0) + 1
    
    await db.users.update_one(
        {"user_id": user["user_id"]},
        {"$set": {
            "total_checkins": new_total,
            "checkins_periodo": new_checkins_periodo
        }}
    )
    
    # Check for immediate level up based on checkins_periodo
    user["checkins_periodo"] = new_checkins_periodo
    level_result = await process_checkin_level_update(user, new_checkins_periodo)
    
    # Check for badges
    await check_and_award_badges(user["user_id"])
    
    if "_id" in checkin_doc:
        del checkin_doc["_id"]
    
    # Get updated nivel_actual
    final_nivel = level_result.get("new_nivel", user.get("nivel_actual", 1))
    
    # Get level name for notification
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_by_orden = {l["orden"]: l for l in levels}
    nivel_nombre = level_by_orden.get(final_nivel, {}).get("nombre", f"Nivel {final_nivel}")
    
    # Create checkin_validado notification for real-time display on alumno dashboard
    checkin_notification = {
        "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
        "user_id": user["user_id"],
        "tipo": "checkin_validado",
        "mensaje": f"¡Check-in validado! Total visitas: {new_total}",
        "leido": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "extra_data": {
            "checkin_id": checkin_doc["checkin_id"],
            "total_checkins": new_total,
            "nivel_nombre": nivel_nombre,
            "level_up": level_result.get("level_up", False),
            "new_level": level_result.get("new_level_name") if level_result.get("level_up") else None
        }
    }
    await db.notifications.insert_one(checkin_notification)
    
    # Update Google Wallet pass in background
    try:
        if google_wallet_client:
            create_or_update_wallet_object(user, nivel_nombre, new_checkins_periodo, new_total)
    except Exception as e:
        logger.error(f"Failed to update wallet on QR checkin: {e}")
    
    return {
        **checkin_doc,
        "user": {
            "user_id": user["user_id"],
            "nombre": user["nombre"],
            "apellido": user["apellido"],
            "numero_socio": user["numero_socio"],
            "nivel_actual": final_nivel,
            "total_checkins": new_total,
            "checkins_periodo": new_checkins_periodo
        },
        "level_up": level_result.get("level_up", False),
        "new_level": level_result.get("new_level_name") if level_result.get("level_up") else None,
        "cycle_info": {
            "days_in_cycle": cycle_check.get("days_in_cycle", 0),
            "days_remaining": cycle_check.get("days_remaining", 30)
        }
    }

@api_router.get("/qr/user/{user_id}")
async def get_user_qr_data(user_id: str, request: Request):
    """
    Get the QR code data for a user's loyalty card.
    """
    current_user = await get_current_user(request)
    
    # Only allow user to get their own QR or admin to get any
    if current_user["role"] == "alumno" and current_user["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    # Return the data to be encoded in QR
    return {
        "qr_data": user["user_id"],
        "display_id": user["numero_socio"],
        "user_name": f"{user['nombre']} {user['apellido']}"
    }

# ==================== LEVELS ROUTES ====================

@levels_router.get("/", response_model=List[LevelResponse])
async def get_levels():
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    return levels

@levels_router.post("/", response_model=LevelResponse)
async def create_level(level: LevelCreate, request: Request):
    await require_superadmin(request)
    
    level_doc = {
        "level_id": f"lvl_{uuid.uuid4().hex[:12]}",
        **level.model_dump()
    }
    
    await db.levels.insert_one(level_doc)
    if "_id" in level_doc:
        del level_doc["_id"]
    return level_doc

@levels_router.put("/{level_id}/", response_model=LevelResponse)
async def update_level(level_id: str, updates: LevelCreate, request: Request):
    await require_superadmin(request)
    
    await db.levels.update_one({"level_id": level_id}, {"$set": updates.model_dump()})
    level = await db.levels.find_one({"level_id": level_id}, {"_id": 0})
    if not level:
        raise HTTPException(status_code=404, detail="Nivel no encontrado")
    return level

@levels_router.delete("/{level_id}/")
async def delete_level(level_id: str, request: Request):
    await require_superadmin(request)
    
    # Get the level to be deleted
    level_to_delete = await db.levels.find_one({"level_id": level_id}, {"_id": 0})
    if not level_to_delete:
        raise HTTPException(status_code=404, detail="Nivel no encontrado")
    
    deleted_orden = level_to_delete["orden"]
    
    # Delete the level
    result = await db.levels.delete_one({"level_id": level_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Nivel no encontrado")
    
    # Reorder remaining levels: decrease orden for all levels with orden > deleted_orden
    await db.levels.update_many(
        {"orden": {"$gt": deleted_orden}},
        {"$inc": {"orden": -1}}
    )
    
    # Get updated levels for recalculation
    updated_levels = await db.levels.find({}, {"_id": 0}).sort("min_checkins", -1).to_list(100)
    
    # Recalculate level for all alumnos based on their checkins_periodo
    alumnos = await db.users.find({"role": "alumno"}, {"_id": 0}).to_list(1000)
    
    for alumno in alumnos:
        checkins_periodo = alumno.get("checkins_periodo", 0)
        new_nivel = 1  # Default to first level
        
        # Find appropriate level based on checkins_periodo
        for level in updated_levels:
            if checkins_periodo >= level.get("min_checkins", 0):
                new_nivel = level["orden"]
                break
        
        # If no level found, assign to the lowest level
        if updated_levels and new_nivel == 1:
            min_level = min(updated_levels, key=lambda x: x["orden"])
            new_nivel = min_level["orden"]
        
        # Update user's level
        await db.users.update_one(
            {"user_id": alumno["user_id"]},
            {"$set": {"nivel_actual": new_nivel}}
        )
    
    return {"message": "Nivel eliminado y niveles recalculados para todos los alumnos"}

# ==================== BADGES ROUTES ====================

# --- Categories & Families ---

@badges_router.get("/categories")
async def get_badge_categories():
    cats = await db.badge_categories.find({}, {"_id": 0}).to_list(100)
    return cats

@badges_router.post("/categories")
async def create_badge_category(data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    existing = await db.badge_categories.find_one({"nombre": name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Categoría ya existe")
    cat = {"category_id": f"cat_{uuid.uuid4().hex[:8]}", "nombre": name, "created_at": datetime.now(timezone.utc).isoformat()}
    await db.badge_categories.insert_one(cat)
    if "_id" in cat: del cat["_id"]
    return cat

@badges_router.put("/categories/{category_id}")
async def update_badge_category(category_id: str, data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    result = await db.badge_categories.update_one({"category_id": category_id}, {"$set": {"nombre": name}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    return {"message": "Categoría actualizada"}

@badges_router.delete("/categories/{category_id}")
async def delete_badge_category(category_id: str, request: Request):
    await require_superadmin(request)
    await db.badge_categories.delete_one({"category_id": category_id})
    await db.badges.update_many({"categoria_id": category_id}, {"$set": {"categoria_id": None}})
    return {"message": "Categoría eliminada"}

@badges_router.get("/families")
async def get_badge_families():
    fams = await db.badge_families.find({}, {"_id": 0}).to_list(100)
    return fams

@badges_router.post("/families")
async def create_badge_family(data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    existing = await db.badge_families.find_one({"nombre": name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Familia ya existe")
    fam = {"family_id": f"fam_{uuid.uuid4().hex[:8]}", "nombre": name, "created_at": datetime.now(timezone.utc).isoformat()}
    await db.badge_families.insert_one(fam)
    if "_id" in fam: del fam["_id"]
    return fam

@badges_router.put("/families/{family_id}")
async def update_badge_family(family_id: str, data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    result = await db.badge_families.update_one({"family_id": family_id}, {"$set": {"nombre": name}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Familia no encontrada")
    return {"message": "Familia actualizada"}

@badges_router.delete("/families/{family_id}")
async def delete_badge_family(family_id: str, request: Request):
    await require_superadmin(request)
    await db.badge_families.delete_one({"family_id": family_id})
    await db.badges.update_many({"familia_id": family_id}, {"$set": {"familia_id": None}})
    return {"message": "Familia eliminada"}

# --- Badge CRUD ---

@badges_router.get("/")
async def get_badges():
    badges = await db.badges.find({}, {"_id": 0}).to_list(100)
    # Enrich with category/family names
    categories = {c["category_id"]: c["nombre"] for c in await db.badge_categories.find({}, {"_id": 0}).to_list(100)}
    families = {f["family_id"]: f["nombre"] for f in await db.badge_families.find({}, {"_id": 0}).to_list(100)}
    for badge in badges:
        if "icono_tipo" not in badge:
            badge["icono_tipo"] = "lucide"
        if "dificultad" not in badge:
            badge["dificultad"] = "1"
        if "condicion" not in badge:
            badge["condicion"] = ""
        badge["categoria_nombre"] = categories.get(badge.get("categoria_id"), "")
        badge["familia_nombre"] = families.get(badge.get("familia_id"), "")
    return badges

@badges_router.post("/", response_model=BadgeResponse)
async def create_badge(badge: BadgeCreate, request: Request):
    await require_superadmin(request)
    
    badge_doc = {
        "badge_id": f"badge_{uuid.uuid4().hex[:12]}",
        **badge.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.badges.insert_one(badge_doc)
    if "_id" in badge_doc:
        del badge_doc["_id"]
    return badge_doc

@badges_router.put("/{badge_id}/", response_model=BadgeResponse)
async def update_badge(badge_id: str, updates: BadgeCreate, request: Request):
    await require_superadmin(request)
    
    update_dict = updates.model_dump()
    await db.badges.update_one({"badge_id": badge_id}, {"$set": update_dict})
    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    return badge

@badges_router.delete("/{badge_id}/")
async def delete_badge(badge_id: str, request: Request):
    await require_superadmin(request)
    result = await db.badges.delete_one({"badge_id": badge_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    # Cleanup: remove orphaned user_badges, progress and validations
    await db.user_badges.delete_many({"badge_id": badge_id})
    await db.badge_progress.delete_many({"badge_id": badge_id})
    await db.badge_validations.delete_many({"badge_id": badge_id})
    return {"message": "Badge eliminado"}

# ==================== BULK UPLOAD & IMAGE ENDPOINTS ====================

IMAGE_MAX_SIZE_KB = 500
IMAGE_MAX_WIDTH = 512
IMAGE_MAX_HEIGHT = 512
IMAGE_SPECS = f"PNG, máx {IMAGE_MAX_SIZE_KB}KB, máx {IMAGE_MAX_WIDTH}x{IMAGE_MAX_HEIGHT}px"

DIFICULTAD_NAMES = {"fácil": "1", "facil": "1", "medio": "2", "difícil": "3", "dificil": "3", "extremo": "4"}
REQUISITO_NAMES = {"checkins": "checkins", "check-ins": "checkins", "racha": "racha", "individual": "individual", "progresivo": "progresivo", "acumulativo": "acumulativo"}

@badges_router.get("/template")
async def download_badge_template(request: Request):
    """Download Excel template for bulk badge upload"""
    await require_superadmin(request)
    import openpyxl
    from io import BytesIO

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Retos"

    headers = ["nombre", "descripcion", "condicion", "dificultad", "tipo_requisito", "valor_requisito", "categoria", "familia", "orden_familia", "imagen", "activo"]
    header_descriptions = [
        "Nombre del reto (obligatorio)",
        "Descripción del reto (obligatorio)",
        "Condición adicional (opcional)",
        "Fácil, Medio, Difícil o Extremo",
        "checkins, racha, individual, progresivo o acumulativo",
        "Valor numérico (ej: 10)",
        "Nombre de la categoría (opcional)",
        "Nombre de la familia (opcional)",
        "Orden dentro de la familia (número)",
        "Nombre del archivo PNG (ej: reto1.png)",
        "SI o NO"
    ]

    for col, (h, desc) in enumerate(zip(headers, header_descriptions), 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = openpyxl.styles.Font(bold=True)
        ws.cell(row=2, column=col, value=desc)
        ws.cell(row=2, column=col).font = openpyxl.styles.Font(italic=True, color="888888")

    # Example row
    example = ["Primer Paso", "Completa tu primer check-in", "", "Fácil", "checkins", 1, "Asistencia", "", 0, "primer_paso.png", "SI"]
    for col, val in enumerate(example, 1):
        ws.cell(row=3, column=col, value=val)

    # Instructions sheet
    ws2 = wb.create_sheet("Instrucciones")
    instructions = [
        "INSTRUCCIONES DE CARGA MASIVA DE RETOS",
        "",
        "1. Llena los datos en la hoja 'Retos' a partir de la fila 3 (la fila 2 son descripciones).",
        "2. Campos obligatorios: nombre, descripcion, dificultad, tipo_requisito.",
        "3. Dificultad: Fácil, Medio, Difícil o Extremo.",
        "4. Tipo de requisito: checkins, racha, individual, progresivo o acumulativo.",
        "5. Si incluyes imágenes, sube un archivo ZIP con las imágenes PNG.",
        f"6. Especificaciones de imagen: {IMAGE_SPECS}",
        "7. El nombre en la columna 'imagen' debe coincidir exactamente con el archivo en el ZIP.",
        "8. Si la categoría o familia no existe, se reportará como error.",
        "9. Activo: escribe SI o NO. Si se deja vacío se asume SI.",
        "",
        "Si hay errores, se descargará automáticamente un Excel con una columna de errores.",
        "Todos los errores deben corregirse antes de poder cargar los retos."
    ]
    for i, line in enumerate(instructions, 1):
        ws2.cell(row=i, column=1, value=line)

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": "attachment; filename=plantilla_retos.xlsx"})


@badges_router.post("/bulk-upload")
async def bulk_upload_badges(request: Request, file: UploadFile = File(...), images: Optional[UploadFile] = File(None)):
    """Bulk upload badges from Excel with optional ZIP of images"""
    await require_superadmin(request)
    import openpyxl
    from io import BytesIO
    import zipfile
    from PIL import Image

    # Read Excel
    excel_data = await file.read()
    try:
        wb = openpyxl.load_workbook(BytesIO(excel_data))
        ws = wb["Retos"] if "Retos" in wb.sheetnames else wb.active
    except Exception:
        raise HTTPException(status_code=400, detail="No se pudo leer el archivo Excel. Asegúrate de usar la plantilla oficial.")

    # Read images ZIP if provided
    image_files = {}
    if images and images.filename:
        zip_data = await images.read()
        try:
            with zipfile.ZipFile(BytesIO(zip_data)) as zf:
                for name in zf.namelist():
                    if name.lower().endswith(".png") and not name.startswith("__MACOSX"):
                        basename = os.path.basename(name)
                        image_files[basename.lower()] = zf.read(name)
        except Exception:
            raise HTTPException(status_code=400, detail="No se pudo leer el archivo ZIP de imágenes.")

    # Load categories and families for validation
    categories = {c["nombre"].lower(): c["category_id"] for c in await db.badge_categories.find({}, {"_id": 0}).to_list(100)}
    families = {f["nombre"].lower(): f["family_id"] for f in await db.badge_families.find({}, {"_id": 0}).to_list(100)}

    # Parse rows (skip header row 1 and description row 2)
    rows = []
    errors = []
    for row_idx, row in enumerate(ws.iter_rows(min_row=3, values_only=False), start=3):
        vals = [cell.value for cell in row[:11]]
        nombre, descripcion, condicion, dificultad, tipo_req, valor_req, categoria, familia, orden_fam, imagen, activo = (list(vals) + [None]*11)[:11]

        # Skip empty rows
        if not nombre and not descripcion:
            continue

        row_errors = []

        # Validate required fields
        if not nombre or not str(nombre).strip():
            row_errors.append("nombre es obligatorio")
        if not descripcion or not str(descripcion).strip():
            row_errors.append("descripcion es obligatoria")

        # Validate dificultad
        dif_val = "1"
        if dificultad:
            dif_key = str(dificultad).strip().lower()
            if dif_key in DIFICULTAD_NAMES:
                dif_val = DIFICULTAD_NAMES[dif_key]
            elif dif_key in ["1", "2", "3", "4"]:
                dif_val = dif_key
            else:
                row_errors.append(f"dificultad '{dificultad}' no válida (usa: Fácil, Medio, Difícil, Extremo)")
        else:
            row_errors.append("dificultad es obligatoria")

        # Validate tipo_requisito
        req_tipo = "checkins"
        if tipo_req:
            req_key = str(tipo_req).strip().lower()
            if req_key in REQUISITO_NAMES:
                req_tipo = REQUISITO_NAMES[req_key]
            else:
                row_errors.append(f"tipo_requisito '{tipo_req}' no válido (usa: checkins, racha, individual, progresivo, acumulativo)")
        else:
            row_errors.append("tipo_requisito es obligatorio")

        # Validate valor_requisito
        req_valor = 0
        if valor_req is not None:
            try:
                req_valor = int(valor_req)
            except (ValueError, TypeError):
                row_errors.append(f"valor_requisito '{valor_req}' debe ser un número")

        # Validate categoria
        cat_id = None
        if categoria and str(categoria).strip():
            cat_key = str(categoria).strip().lower()
            if cat_key in categories:
                cat_id = categories[cat_key]
            else:
                row_errors.append(f"categoría '{categoria}' no existe. Créala primero.")

        # Validate familia
        fam_id = None
        if familia and str(familia).strip():
            fam_key = str(familia).strip().lower()
            if fam_key in families:
                fam_id = families[fam_key]
            else:
                row_errors.append(f"familia '{familia}' no existe. Créala primero.")

        # Validate orden_familia
        orden = 0
        if orden_fam is not None:
            try:
                orden = int(orden_fam)
            except (ValueError, TypeError):
                row_errors.append(f"orden_familia '{orden_fam}' debe ser un número")

        # Validate imagen
        img_filename = None
        if imagen and str(imagen).strip():
            img_filename = str(imagen).strip()
            img_key = img_filename.lower()
            if image_files:
                if img_key not in image_files:
                    row_errors.append(f"imagen '{img_filename}' no encontrada en el ZIP")
                else:
                    # Validate image specs
                    try:
                        img_data = image_files[img_key]
                        size_kb = len(img_data) / 1024
                        if size_kb > IMAGE_MAX_SIZE_KB:
                            row_errors.append(f"imagen '{img_filename}' pesa {size_kb:.0f}KB (máx {IMAGE_MAX_SIZE_KB}KB)")
                        img_obj = Image.open(BytesIO(img_data))
                        w, h = img_obj.size
                        if w > IMAGE_MAX_WIDTH or h > IMAGE_MAX_HEIGHT:
                            row_errors.append(f"imagen '{img_filename}' es {w}x{h}px (máx {IMAGE_MAX_WIDTH}x{IMAGE_MAX_HEIGHT}px)")
                    except Exception:
                        row_errors.append(f"imagen '{img_filename}' no es un PNG válido")
            else:
                row_errors.append(f"imagen '{img_filename}' especificada pero no se subió archivo ZIP")

        # Validate activo
        is_activo = True
        if activo and str(activo).strip().upper() == "NO":
            is_activo = False

        rows.append({
            "row_idx": row_idx,
            "nombre": str(nombre).strip() if nombre else "",
            "descripcion": str(descripcion).strip() if descripcion else "",
            "condicion": str(condicion).strip() if condicion else "",
            "dificultad": dif_val,
            "requisito_tipo": req_tipo,
            "requisito_valor": req_valor,
            "categoria_id": cat_id,
            "familia_id": fam_id,
            "orden_familia": orden,
            "imagen": img_filename,
            "activo": is_activo,
            "errors": row_errors,
        })
        if row_errors:
            errors.append({"row": row_idx, "errors": row_errors})

    if not rows:
        raise HTTPException(status_code=400, detail="El archivo no contiene datos. Llena a partir de la fila 3.")

    # If there are errors, generate error report Excel
    if errors:
        err_wb = openpyxl.Workbook()
        err_ws = err_wb.active
        err_ws.title = "Retos"
        # Copy headers + add error column
        original_headers = ["nombre", "descripcion", "condicion", "dificultad", "tipo_requisito", "valor_requisito", "categoria", "familia", "orden_familia", "imagen", "activo", "ERRORES"]
        for col, h in enumerate(original_headers, 1):
            cell = err_ws.cell(row=1, column=col, value=h)
            cell.font = openpyxl.styles.Font(bold=True)
            if h == "ERRORES":
                cell.font = openpyxl.styles.Font(bold=True, color="FF0000")

        for i, r in enumerate(rows, 2):
            err_ws.cell(row=i, column=1, value=r["nombre"])
            err_ws.cell(row=i, column=2, value=r["descripcion"])
            err_ws.cell(row=i, column=3, value=r["condicion"])
            dif_labels = {"1": "Fácil", "2": "Medio", "3": "Difícil", "4": "Extremo"}
            err_ws.cell(row=i, column=4, value=dif_labels.get(r["dificultad"], r["dificultad"]))
            err_ws.cell(row=i, column=5, value=r["requisito_tipo"])
            err_ws.cell(row=i, column=6, value=r["requisito_valor"])
            err_ws.cell(row=i, column=7, value=r.get("categoria_id", ""))
            err_ws.cell(row=i, column=8, value=r.get("familia_id", ""))
            err_ws.cell(row=i, column=9, value=r["orden_familia"])
            err_ws.cell(row=i, column=10, value=r["imagen"] or "")
            err_ws.cell(row=i, column=11, value="SI" if r["activo"] else "NO")
            if r["errors"]:
                cell = err_ws.cell(row=i, column=12, value=" | ".join(r["errors"]))
                cell.font = openpyxl.styles.Font(color="FF0000")

        buf = BytesIO()
        err_wb.save(buf)
        buf.seek(0)
        return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                headers={"Content-Disposition": "attachment; filename=errores_retos.xlsx",
                                         "X-Has-Errors": "true"})

    # No errors - create badges
    created_count = 0
    for r in rows:
        badge_id = f"badge_{uuid.uuid4().hex[:12]}"
        icono = "Award"
        icono_tipo = "lucide"

        # Save image if provided
        if r["imagen"] and r["imagen"].lower() in image_files:
            img_data = image_files[r["imagen"].lower()]
            img_dir = Path(__file__).parent / "static" / "badge_images"
            img_dir.mkdir(parents=True, exist_ok=True)
            img_path = img_dir / f"{badge_id}.png"
            img_path.write_bytes(img_data)
            icono = f"/api/static/badge_images/{badge_id}.png"
            icono_tipo = "custom"

        badge_doc = {
            "badge_id": badge_id,
            "nombre": r["nombre"],
            "descripcion": r["descripcion"],
            "condicion": r["condicion"],
            "categoria_id": r["categoria_id"],
            "familia_id": r["familia_id"],
            "icono": icono,
            "icono_tipo": icono_tipo,
            "requisito_tipo": r["requisito_tipo"],
            "requisito_valor": r["requisito_valor"],
            "dificultad": r["dificultad"],
            "orden_familia": r["orden_familia"],
            "activo": r["activo"],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.badges.insert_one(badge_doc)
        created_count += 1

    return {"message": f"{created_count} retos creados exitosamente", "count": created_count}


@badges_router.post("/{badge_id}/image")
async def upload_badge_image(badge_id: str, request: Request, file: UploadFile = File(...)):
    """Upload a PNG image for a specific badge"""
    await require_superadmin(request)
    from PIL import Image
    from io import BytesIO

    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")

    img_data = await file.read()

    # Validate file type
    if not file.filename.lower().endswith(".png"):
        raise HTTPException(status_code=400, detail="Solo se permiten archivos PNG")

    # Validate size
    size_kb = len(img_data) / 1024
    if size_kb > IMAGE_MAX_SIZE_KB:
        raise HTTPException(status_code=400, detail=f"La imagen pesa {size_kb:.0f}KB. Máximo permitido: {IMAGE_MAX_SIZE_KB}KB")

    # Validate dimensions
    try:
        img = Image.open(BytesIO(img_data))
        w, h = img.size
        if w > IMAGE_MAX_WIDTH or h > IMAGE_MAX_HEIGHT:
            raise HTTPException(status_code=400, detail=f"La imagen es {w}x{h}px. Máximo permitido: {IMAGE_MAX_WIDTH}x{IMAGE_MAX_HEIGHT}px")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="El archivo no es una imagen PNG válida")

    # Save image
    img_dir = Path(__file__).parent / "static" / "badge_images"
    img_dir.mkdir(parents=True, exist_ok=True)
    img_path = img_dir / f"{badge_id}.png"
    img_path.write_bytes(img_data)

    icon_url = f"/api/static/badge_images/{badge_id}.png"
    await db.badges.update_one({"badge_id": badge_id}, {"$set": {"icono": icon_url, "icono_tipo": "custom"}})

    return {"message": "Imagen subida exitosamente", "icon_url": icon_url}

@badges_router.get("/image-specs")
async def get_image_specs():
    """Return image specifications for badge uploads"""
    return {
        "max_size_kb": IMAGE_MAX_SIZE_KB,
        "max_width": IMAGE_MAX_WIDTH,
        "max_height": IMAGE_MAX_HEIGHT,
        "format": "PNG",
        "description": IMAGE_SPECS
    }

@badges_router.get("/user/{user_id}")
async def get_user_badges(user_id: str, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] == "alumno" and current_user["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    # Auto-check pending badges whenever badges are queried
    await check_and_award_badges(user_id)
    
    user_badges = await db.user_badges.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    
    # Enrich and filter out badges that no longer exist
    result = []
    for ub in user_badges:
        badge = await db.badges.find_one({"badge_id": ub["badge_id"]}, {"_id": 0})
        if badge and badge.get("activo", True):
            ub["badge_nombre"] = badge["nombre"]
            ub["badge_descripcion"] = badge.get("descripcion", "")
            ub["badge_icono"] = badge.get("icono", "Award")
            ub["badge_icono_tipo"] = badge.get("icono_tipo", "lucide")
            result.append(ub)
    
    return result

@badges_router.post("/award")
async def award_badge(data: dict, request: Request):
    admin = await require_admin(request)
    
    user_id = data.get("user_id")
    badge_id = data.get("badge_id")
    
    if not user_id or not badge_id:
        raise HTTPException(status_code=400, detail="user_id y badge_id requeridos")
    
    # Check if already awarded
    existing = await db.user_badges.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Badge ya otorgado")
    
    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    
    user_badge = {
        "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "badge_id": badge_id,
        "earned_at": datetime.now(timezone.utc).isoformat(),
        "validated_by": admin["user_id"]
    }
    await db.user_badges.insert_one(user_badge)
    
    # Remove MongoDB _id before returning
    if "_id" in user_badge:
        del user_badge["_id"]
    
    # Create notification
    notification = {
        "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "tipo": "badge",
        "mensaje": f"¡Has recibido el badge '{badge['nombre']}'!",
        "leido": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notification)
    
    return user_badge

@badges_router.get("/user/{user_id}/progress")
async def get_user_badge_progress(user_id: str, request: Request):
    """
    Get badge progress for a user (for acciones_acumuladas type badges)
    """
    await require_admin(request)
    
    # Get all progress records for this user
    progress_list = await db.badge_progress.find(
        {"user_id": user_id},
        {"_id": 0}
    ).to_list(1000)
    
    return progress_list

@badges_router.get("/my-progress")
async def get_my_badge_progress(request: Request):
    """
    Get badge progress + current streak for current user
    """
    user = await get_current_user(request)
    
    progress_list = await db.badge_progress.find(
        {"user_id": user["user_id"]},
        {"_id": 0}
    ).to_list(1000)
    
    # Calculate current streak and include it
    streak = await calculate_user_streak(user["user_id"])
    
    return {
        "progress": progress_list,
        "streak": streak
    }

@badges_router.post("/add-progress")
async def add_badge_progress(data: dict, request: Request):
    """
    Add progress to a badge (for acciones_acumuladas type badges)
    """
    admin = await require_admin(request)
    
    user_id = data.get("user_id")
    badge_id = data.get("badge_id")
    amount = data.get("amount", 1)
    
    if not user_id or not badge_id:
        raise HTTPException(status_code=400, detail="user_id y badge_id requeridos")
    
    if amount < 1:
        raise HTTPException(status_code=400, detail="La cantidad debe ser al menos 1")
    
    # Check if badge exists and is acciones_acumuladas type
    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    
    if badge.get("requisito_tipo") != "acciones_acumuladas":
        raise HTTPException(status_code=400, detail="Este badge no es de tipo 'acciones acumuladas'")
    
    # Check if already earned
    existing_badge = await db.user_badges.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if existing_badge:
        raise HTTPException(status_code=400, detail="El usuario ya tiene este badge")
    
    # Get or create progress record
    progress = await db.badge_progress.find_one(
        {"user_id": user_id, "badge_id": badge_id},
        {"_id": 0}
    )
    
    if progress:
        new_progress = progress["current_progress"] + amount
        await db.badge_progress.update_one(
            {"user_id": user_id, "badge_id": badge_id},
            {"$set": {
                "current_progress": new_progress,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    else:
        new_progress = amount
        await db.badge_progress.insert_one({
            "progress_id": f"prog_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "badge_id": badge_id,
            "current_progress": new_progress,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    
    # Check if badge is now complete
    badge_earned = False
    if new_progress >= badge.get("requisito_valor", 1):
        # Award the badge
        user_badge = {
            "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "badge_id": badge_id,
            "earned_at": datetime.now(timezone.utc).isoformat(),
            "validated_by": admin["user_id"]
        }
        await db.user_badges.insert_one(user_badge)
        
        # Create notification
        notification = {
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "tipo": "badge",
            "mensaje": f"¡Has completado el badge '{badge['nombre']}'!",
            "leido": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
        badge_earned = True
    
    return {
        "user_id": user_id,
        "badge_id": badge_id,
        "current_progress": new_progress,
        "required": badge.get("requisito_valor", 1),
        "badge_earned": badge_earned
    }


@badges_router.post("/validate")
async def validate_badge_unified(data: dict, request: Request):
    """
    Unified badge validation endpoint for manual types: individual, progresivo, acumulativo.
    Enforces max 1 validation per category per day per student.
    """
    admin = await require_admin(request)

    user_id = data.get("user_id")
    badge_id = data.get("badge_id")
    amount = data.get("amount", 1)

    if not user_id or not badge_id:
        raise HTTPException(status_code=400, detail="user_id y badge_id requeridos")

    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")

    requisito_tipo = badge.get("requisito_tipo", "")
    if requisito_tipo not in ("individual", "progresivo", "acumulativo"):
        raise HTTPException(status_code=400, detail=f"Tipo '{requisito_tipo}' no soporta validación manual")

    # Check if already earned
    existing = await db.user_badges.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="El alumno ya tiene este badge")

    # Check category daily limit
    categoria_id = badge.get("categoria_id")
    if categoria_id:
        if await check_category_daily_limit(user_id, categoria_id):
            raise HTTPException(
                status_code=400,
                detail="Solo 1 reto por categoria al dia. Intenta mañana."
            )

    now_iso = datetime.now(timezone.utc).isoformat()

    if requisito_tipo == "individual":
        # Direct award
        user_badge = {
            "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "badge_id": badge_id,
            "earned_at": now_iso,
            "validated_by": admin["user_id"]
        }
        await db.user_badges.insert_one(user_badge)
        if categoria_id:
            await record_badge_validation(user_id, badge_id, categoria_id, admin["user_id"])

        await db.notifications.insert_one({
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "tipo": "badge",
            "mensaje": f"¡Has recibido el badge '{badge['nombre']}'!",
            "leido": False, "created_at": now_iso
        })
        return {"badge_earned": True, "current_progress": 1, "required": 1}

    # For progresivo / acumulativo: increment progress
    increment = 1 if requisito_tipo == "progresivo" else max(1, int(amount))

    # For acumulativo with family: shared progress across all family badges
    familia_id = badge.get("familia_id")
    badges_to_update = [badge]
    if requisito_tipo == "acumulativo" and familia_id:
        siblings = await db.badges.find(
            {"familia_id": familia_id, "activo": True, "requisito_tipo": "acumulativo"},
            {"_id": 0}
        ).to_list(100)
        badges_to_update = siblings

        # Find the max progress across all family badges to keep them in sync
        max_progress = 0
        for sib in siblings:
            prog = await db.badge_progress.find_one(
                {"user_id": user_id, "badge_id": sib["badge_id"]}, {"_id": 0}
            )
            if prog and prog["current_progress"] > max_progress:
                max_progress = prog["current_progress"]
        shared_new_progress = max_progress + increment

        # Set ALL family badges to the same shared progress
        earned_any = []
        for target_badge in badges_to_update:
            target_id = target_badge["badge_id"]
            already_earned = await db.user_badges.find_one(
                {"user_id": user_id, "badge_id": target_id}, {"_id": 0}
            )

            # Update/create progress for ALL (even already earned, to keep counter in sync)
            existing_prog = await db.badge_progress.find_one(
                {"user_id": user_id, "badge_id": target_id}, {"_id": 0}
            )
            if existing_prog:
                await db.badge_progress.update_one(
                    {"user_id": user_id, "badge_id": target_id},
                    {"$set": {"current_progress": shared_new_progress, "updated_at": now_iso}}
                )
            else:
                await db.badge_progress.insert_one({
                    "progress_id": f"prog_{uuid.uuid4().hex[:12]}",
                    "user_id": user_id, "badge_id": target_id,
                    "current_progress": shared_new_progress,
                    "created_at": now_iso, "updated_at": now_iso
                })

            # Award if not already earned and meets threshold
            if not already_earned:
                req_val = target_badge.get("requisito_valor", 1)
                if shared_new_progress >= req_val:
                    await db.user_badges.insert_one({
                        "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
                        "user_id": user_id, "badge_id": target_id,
                        "earned_at": now_iso, "validated_by": admin["user_id"]
                    })
                    await db.notifications.insert_one({
                        "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                        "user_id": user_id, "tipo": "badge",
                        "mensaje": f"¡Has completado el badge '{target_badge['nombre']}'!",
                        "leido": False, "created_at": now_iso
                    })
                    earned_any.append(target_badge["nombre"])

        if categoria_id:
            await record_badge_validation(user_id, badge_id, categoria_id, admin["user_id"])

        badge_earned = badge["nombre"] in earned_any
        return {
            "badge_earned": badge_earned,
            "current_progress": shared_new_progress,
            "required": badge.get("requisito_valor", 1),
            "family_earned": earned_any if earned_any else None
        }

    # For progresivo: individual increment + family cascade on completion
    progress = await db.badge_progress.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if progress:
        new_progress = progress["current_progress"] + increment
        await db.badge_progress.update_one(
            {"user_id": user_id, "badge_id": badge_id},
            {"$set": {"current_progress": new_progress, "updated_at": now_iso}}
        )
    else:
        new_progress = increment
        await db.badge_progress.insert_one({
            "progress_id": f"prog_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "badge_id": badge_id,
            "current_progress": new_progress,
            "created_at": now_iso, "updated_at": now_iso
        })

    if categoria_id:
        await record_badge_validation(user_id, badge_id, categoria_id, admin["user_id"])

    badge_earned = False
    auto_earned = []
    required = badge.get("requisito_valor", 1)
    if new_progress >= required:
        await db.user_badges.insert_one({
            "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "badge_id": badge_id,
            "earned_at": now_iso, "validated_by": admin["user_id"]
        })
        await db.notifications.insert_one({
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "tipo": "badge",
            "mensaje": f"¡Has completado el badge '{badge['nombre']}'!",
            "leido": False, "created_at": now_iso
        })
        badge_earned = True

        # Cascade: auto-award lower-difficulty progresivo badges in same family
        familia_id = badge.get("familia_id")
        badge_dif = int(badge.get("dificultad", "1"))
        if familia_id and badge_dif > 1:
            siblings = await db.badges.find(
                {"familia_id": familia_id, "activo": True, "requisito_tipo": "progresivo"},
                {"_id": 0}
            ).to_list(100)
            for sib in siblings:
                sib_dif = int(sib.get("dificultad", "1"))
                if sib_dif >= badge_dif:
                    continue  # skip same or higher difficulty
                sib_id = sib["badge_id"]
                already = await db.user_badges.find_one(
                    {"user_id": user_id, "badge_id": sib_id}, {"_id": 0}
                )
                if already:
                    continue
                await db.user_badges.insert_one({
                    "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
                    "user_id": user_id, "badge_id": sib_id,
                    "earned_at": now_iso, "validated_by": admin["user_id"]
                })
                await db.notifications.insert_one({
                    "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                    "user_id": user_id, "tipo": "badge",
                    "mensaje": f"¡Badge '{sib['nombre']}' otorgado automaticamente!",
                    "leido": False, "created_at": now_iso
                })
                auto_earned.append(sib["nombre"])

    return {
        "badge_earned": badge_earned,
        "current_progress": new_progress,
        "required": required,
        "auto_earned": auto_earned if auto_earned else None
    }

# ==================== CONFIG ROUTES ====================

@config_router.get("/", response_model=ConfigResponse)
async def get_config():
    config = await db.app_config.find_one({}, {"_id": 0})
    if not config:
        # Create default config
        config = {
            "config_id": f"cfg_{uuid.uuid4().hex[:12]}",
            "retention_period_days": 30,
            "checkins_required_retention": 4,
            "card_description": "Tu tarjeta de fidelización del estudio. Acumula visitas y sube de nivel.",
            "terminos_condiciones": ""
        }
        await db.app_config.insert_one(config)
    return config

@config_router.put("/")
async def update_config(updates: ConfigUpdate, request: Request):
    await require_superadmin(request)
    
    update_dict = {k: v for k, v in updates.model_dump().items() if v is not None}
    
    config = await db.app_config.find_one({}, {"_id": 0})
    if not config:
        config = {
            "config_id": f"cfg_{uuid.uuid4().hex[:12]}",
            "retention_period_days": 30,
            "checkins_required_retention": 4,
            "card_description": "Tu tarjeta de fidelización del estudio.",
            "terminos_condiciones": ""
        }
        config.update(update_dict)
        await db.app_config.insert_one(config)
    else:
        await db.app_config.update_one({}, {"$set": update_dict})
        config.update(update_dict)
    
    return config

# ==================== LEVEL DEGRADATION ====================

@config_router.post("/check-degradation")
async def check_and_apply_degradation(request: Request):
    """
    Check all users and degrade their level if they haven't met the required check-ins
    in the retention period. This endpoint should be called periodically (e.g., daily cron).
    """
    await require_superadmin(request)
    
    # Get config
    config = await db.app_config.find_one({}, {"_id": 0})
    retention_days = config.get("retention_period_days", 30) if config else 30
    
    # Get all levels sorted by orden
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    if not levels:
        return {"message": "No hay niveles configurados", "degraded_users": 0}
    
    # Create level lookup by orden
    level_by_orden = {l["orden"]: l for l in levels}
    min_orden = min(l["orden"] for l in levels)
    
    # Calculate the start date for the retention period
    retention_start = datetime.now(timezone.utc) - timedelta(days=retention_days)
    
    # Get all alumnos
    alumnos = await db.users.find({"role": "alumno"}, {"_id": 0}).to_list(1000)
    
    degraded_users = []
    
    for alumno in alumnos:
        user_id = alumno["user_id"]
        current_nivel = alumno.get("nivel_actual", 1)
        
        # Skip if already at minimum level
        if current_nivel <= min_orden:
            continue
        
        # Get current level config
        current_level = level_by_orden.get(current_nivel)
        if not current_level:
            continue
        
        checkins_required = current_level.get("checkins_requeridos", 4)
        
        # Count check-ins in the retention period
        checkins_count = await db.checkins.count_documents({
            "user_id": user_id,
            "validated": True,
            "created_at": {"$gte": retention_start.isoformat()}
        })
        
        # If not enough check-ins, degrade
        if checkins_count < checkins_required:
            new_nivel = current_nivel - 1
            new_level = level_by_orden.get(new_nivel)
            
            # Update user
            await db.users.update_one(
                {"user_id": user_id},
                {
                    "$set": {
                        "nivel_actual": new_nivel,
                        "checkins_periodo": 0,
                        "periodo_inicio": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            
            # Create notification
            notification = {
                "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                "user_id": user_id,
                "tipo": "nivel_down",
                "mensaje": f"Tu nivel ha bajado a {new_level['nombre'] if new_level else 'Nivel ' + str(new_nivel)}. ¡Visítanos más seguido para mantener tu nivel!",
                "leido": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
            
            degraded_users.append({
                "user_id": user_id,
                "nombre": f"{alumno['nombre']} {alumno['apellido']}",
                "from_level": current_nivel,
                "to_level": new_nivel,
                "checkins_in_period": checkins_count,
                "required": checkins_required
            })
    
    return {
        "message": f"Verificación completada. {len(degraded_users)} usuarios degradados.",
        "retention_period_days": retention_days,
        "degraded_users": degraded_users,
        "total_checked": len(alumnos)
    }

@config_router.get("/degradation-preview")
async def preview_degradation(request: Request):
    """
    Preview which users would be degraded without actually applying the changes.
    """
    await require_superadmin(request)
    
    # Get config
    config = await db.app_config.find_one({}, {"_id": 0})
    retention_days = config.get("retention_period_days", 30) if config else 30
    
    # Get all levels sorted by orden
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    if not levels:
        return {"message": "No hay niveles configurados", "at_risk_users": []}
    
    level_by_orden = {l["orden"]: l for l in levels}
    min_orden = min(l["orden"] for l in levels)
    
    retention_start = datetime.now(timezone.utc) - timedelta(days=retention_days)
    
    alumnos = await db.users.find({"role": "alumno"}, {"_id": 0}).to_list(1000)
    
    at_risk_users = []
    
    for alumno in alumnos:
        user_id = alumno["user_id"]
        current_nivel = alumno.get("nivel_actual", 1)
        
        if current_nivel <= min_orden:
            continue
        
        current_level = level_by_orden.get(current_nivel)
        if not current_level:
            continue
        
        checkins_required = current_level.get("checkins_requeridos", 4)
        
        checkins_count = await db.checkins.count_documents({
            "user_id": user_id,
            "validated": True,
            "created_at": {"$gte": retention_start.isoformat()}
        })
        
        if checkins_count < checkins_required:
            at_risk_users.append({
                "user_id": user_id,
                "nombre": f"{alumno['nombre']} {alumno['apellido']}",
                "email": alumno.get("email", ""),
                "current_level": current_level["nombre"],
                "current_nivel_orden": current_nivel,
                "checkins_in_period": checkins_count,
                "checkins_required": checkins_required,
                "deficit": checkins_required - checkins_count
            })
    
    return {
        "retention_period_days": retention_days,
        "period_start": retention_start.isoformat(),
        "at_risk_users": at_risk_users,
        "total_at_risk": len(at_risk_users),
        "total_alumnos": len(alumnos)
    }

# ==================== NOTIFICATIONS ROUTES ====================

@notifications_router.get("/")
async def get_notifications(request: Request):
    user = await get_current_user(request)
    notifications = await db.notifications.find(
        {"user_id": user["user_id"]}, 
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return notifications

@notifications_router.put("/{notification_id}/read")
async def mark_notification_read(notification_id: str, request: Request):
    user = await get_current_user(request)
    await db.notifications.update_one(
        {"notification_id": notification_id, "user_id": user["user_id"]},
        {"$set": {"leido": True}}
    )
    return {"message": "Notificación marcada como leída"}

@notifications_router.put("/read-all")
async def mark_all_notifications_read(request: Request):
    user = await get_current_user(request)
    await db.notifications.update_many(
        {"user_id": user["user_id"]},
        {"$set": {"leido": True}}
    )
    return {"message": "Todas las notificaciones marcadas como leídas"}

@notifications_router.get("/last-checkin")
async def get_last_checkin_notification(request: Request):
    """
    Get the last unread check-in notification for the current user.
    This is used for real-time check-in confirmation on the alumno's dashboard.
    """
    user = await get_current_user(request)
    
    # Only for alumnos
    if user.get("role") != "alumno":
        return {"has_notification": False}
    
    # Find the most recent unread checkin notification
    notification = await db.notifications.find_one(
        {
            "user_id": user["user_id"],
            "tipo": "checkin_validado",
            "leido": False
        },
        {"_id": 0},
        sort=[("created_at", -1)]
    )
    
    if notification:
        # Mark it as read immediately so it doesn't show again
        await db.notifications.update_one(
            {"notification_id": notification["notification_id"]},
            {"$set": {"leido": True}}
        )
        
        # Get additional user info for display
        updated_user = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "password_hash": 0})
        levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
        level_by_orden = {l["orden"]: l for l in levels}
        current_level = level_by_orden.get(updated_user.get("nivel_actual", 1), {})
        
        return {
            "has_notification": True,
            "notification": notification,
            "user_data": {
                "nombre": updated_user.get("nombre", ""),
                "apellido": updated_user.get("apellido", ""),
                "total_checkins": updated_user.get("total_checkins", 0),
                "nivel_nombre": current_level.get("nombre", "")
            }
        }
    
    return {"has_notification": False}

# ==================== WALLET ROUTES ====================

@api_router.get("/wallet/pass/{user_id}")
async def generate_wallet_pass(user_id: str, request: Request):
    """Generate wallet pass data for Apple/Google Wallet"""
    current_user = await get_current_user(request)
    if current_user["role"] == "alumno" and current_user["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    level = await get_user_level(user.get("total_checkins", 0))
    config = await db.app_config.find_one({}, {"_id": 0})
    
    # Return pass data (in real implementation, would generate .pkpass or Google Wallet JWT)
    pass_data = {
        "type": "loyalty",
        "member_id": user["numero_socio"],
        "member_name": f"{user['nombre']} {user['apellido']}",
        "level": level["nombre"],
        "level_color": level["color_bg"],
        "total_checkins": user.get("total_checkins", 0),
        "description": config.get("card_description", "") if config else "",
        "qr_value": f"TBN:{user['numero_socio']}:{user_id}"
    }
    
    return pass_data

# ==================== INIT DEFAULT DATA ====================

@app.on_event("startup")
async def startup_event():
    # Create default levels if none exist
    levels_count = await db.levels.count_documents({})
    if levels_count == 0:
        default_levels = [
            {
                "level_id": "lvl_bronze",
                "nombre": "Bronce",
                "color_bg": "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)",
                "color_text": "#5C4D3C",
                "color_border": "#C7B299",
                "min_checkins": 0,
                "orden": 1,
                "checkins_requeridos": 2,
                "descripcion_tarjeta": "¡Bienvenido a The Balance Nation! Acumula visitas para subir de nivel."
            },
            {
                "level_id": "lvl_silver",
                "nombre": "Plata",
                "color_bg": "linear-gradient(135deg, #F5F5F7 0%, #E2E2E5 100%)",
                "color_text": "#4A4A4F",
                "color_border": "#D1D1D6",
                "min_checkins": 10,
                "orden": 2,
                "checkins_requeridos": 4,
                "descripcion_tarjeta": "Miembro Plata de The Balance Nation. Tu dedicación te ha llevado lejos."
            },
            {
                "level_id": "lvl_gold",
                "nombre": "Oro",
                "color_bg": "linear-gradient(135deg, #FDFBF7 0%, #F2E8C9 100%)",
                "color_text": "#85754E",
                "color_border": "#E6D5A9",
                "min_checkins": 25,
                "orden": 3,
                "checkins_requeridos": 6,
                "descripcion_tarjeta": "Miembro Oro de The Balance Nation. Eres parte de nuestra élite."
            }
        ]
        await db.levels.insert_many(default_levels)
        logger.info("Default levels created")
    
    # Create default badges if none exist
    badges_count = await db.badges.count_documents({})
    if badges_count == 0:
        default_badges = [
            {
                "badge_id": "badge_first_step",
                "nombre": "Primer Paso",
                "descripcion": "Completaste tu primer check-in",
                "icono": "Footprints",
                "requisito_tipo": "checkins",
                "requisito_valor": 1,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_committed",
                "nombre": "Comprometido",
                "descripcion": "5 check-ins completados",
                "icono": "Target",
                "requisito_tipo": "checkins",
                "requisito_valor": 5,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_regular",
                "nombre": "Alumno Regular",
                "descripcion": "10 check-ins completados",
                "icono": "Star",
                "requisito_tipo": "checkins",
                "requisito_valor": 10,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_silver_member",
                "nombre": "Miembro Plata",
                "descripcion": "Alcanzaste el nivel Plata",
                "icono": "Medal",
                "requisito_tipo": "nivel",
                "requisito_valor": 2,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_gold_member",
                "nombre": "Miembro Oro",
                "descripcion": "Alcanzaste el nivel Oro",
                "icono": "Trophy",
                "requisito_tipo": "nivel",
                "requisito_valor": 3,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        ]
        await db.badges.insert_many(default_badges)
        logger.info("Default badges created")
    
    # Migrate old roles to new role system
    await db.users.update_many({"role": "admin"}, {"$set": {"role": "superadmin"}})
    await db.users.update_many({"role": {"$in": ["gerencia", "recepcion"]}}, {"$set": {"role": "staff"}})
    
    # Create superadmin user if none exists
    admin_count = await db.users.count_documents({"role": "superadmin"})
    if admin_count == 0:
        admin_user = {
            "user_id": f"user_{uuid.uuid4().hex[:12]}",
            "nombre": "Admin",
            "apellido": "Studio",
            "numero_socio": "PIL-ADMIN001",
            "email": "admin@pilates.studio",
            "telefono": "",
            "password_hash": hash_password("admin123"),
            "role": "superadmin",
            "nivel_actual": 3,
            "total_checkins": 0,
            "checkins_periodo": 0,
            "periodo_inicio": datetime.now(timezone.utc).isoformat(),
            "picture": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(admin_user)
        logger.info("Admin user created: admin@pilates.studio / admin123")

# ==================== MAIN ROUTES ====================

@api_router.get("/")
async def root():
    return {"message": "The Balance Nation Loyalty API", "version": "1.0.0"}

@api_router.get("/health")
async def health():
    return {"status": "healthy"}

# ==================== STATS ROUTES (Admin Dashboard) ====================

@stats_router.get("/dashboard")
async def get_admin_dashboard_stats(request: Request):
    """Get comprehensive stats for admin dashboard"""
    await require_admin(request)
    
    # Total users by role
    total_alumnos = await db.users.count_documents({"role": "alumno"})
    total_staff = await db.users.count_documents({"role": {"$in": ["staff", "superadmin"]}})
    
    # Users by level
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    users_by_level = []
    for level in levels:
        count = await db.users.count_documents({"role": "alumno", "nivel_actual": level["orden"]})
        users_by_level.append({
            "level_id": level["level_id"],
            "nombre": level["nombre"],
            "color_bg": level["color_bg"],
            "count": count
        })
    
    # Check-ins stats
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    checkins_today = await db.checkins.count_documents({
        "created_at": {"$gte": today.isoformat()}
    })
    checkins_week = await db.checkins.count_documents({
        "created_at": {"$gte": week_ago.isoformat()}
    })
    checkins_month = await db.checkins.count_documents({
        "created_at": {"$gte": month_ago.isoformat()}
    })
    total_checkins = await db.checkins.count_documents({})
    
    # Badges stats
    total_badges = await db.badges.count_documents({"activo": True})
    total_badges_earned = await db.user_badges.count_documents({})
    
    # Badge completion rate
    badges = await db.badges.find({"activo": True}, {"_id": 0}).to_list(100)
    badge_stats = []
    for badge in badges:
        earned_count = await db.user_badges.count_documents({"badge_id": badge["badge_id"]})
        badge_stats.append({
            "badge_id": badge["badge_id"],
            "nombre": badge["nombre"],
            "icono": badge["icono"],
            "earned_count": earned_count,
            "completion_rate": round((earned_count / total_alumnos * 100) if total_alumnos > 0 else 0, 1)
        })
    
    # Get config for inactive threshold
    config = await db.app_config.find_one({}, {"_id": 0})
    inactive_days = config.get("retention_period_days", 30) if config else 30
    inactive_threshold = (datetime.now(timezone.utc) - timedelta(days=inactive_days)).isoformat()
    
    # Users without recent check-ins
    # Get all alumnos
    alumnos = await db.users.find({"role": "alumno"}, {"_id": 0, "user_id": 1, "nombre": 1, "apellido": 1, "numero_socio": 1, "email": 1}).to_list(1000)
    inactive_users = []
    
    for alumno in alumnos:
        last_checkin = await db.checkins.find_one(
            {"user_id": alumno["user_id"]},
            {"_id": 0},
            sort=[("created_at", -1)]
        )
        if not last_checkin or last_checkin["created_at"] < inactive_threshold:
            last_date = last_checkin["created_at"] if last_checkin else None
            inactive_users.append({
                "user_id": alumno["user_id"],
                "nombre": alumno["nombre"],
                "apellido": alumno["apellido"],
                "numero_socio": alumno["numero_socio"],
                "email": alumno.get("email", ""),
                "last_checkin": last_date
            })
    
    # Recent registrations (last 7 days)
    recent_registrations = await db.users.count_documents({
        "role": "alumno",
        "created_at": {"$gte": week_ago.isoformat()}
    })
    
    return {
        "usuarios": {
            "total_alumnos": total_alumnos,
            "total_staff": total_staff,
            "nuevos_ultima_semana": recent_registrations
        },
        "usuarios_por_nivel": users_by_level,
        "checkins": {
            "hoy": checkins_today,
            "semana": checkins_week,
            "mes": checkins_month,
            "total": total_checkins
        },
        "badges": {
            "total_disponibles": total_badges,
            "total_otorgados": total_badges_earned,
            "por_badge": badge_stats
        },
        "usuarios_inactivos": {
            "threshold_days": inactive_days,
            "count": len(inactive_users),
            "usuarios": inactive_users[:20]  # Limit to 20
        }
    }

@stats_router.get("/analytics")
async def get_analytics(request: Request):
    """Advanced analytics dashboard data (superadmin only)."""
    await require_superadmin(request)
    
    now = datetime.now(timezone.utc)
    
    # ---- Check-ins trend (last 30 days) ----
    checkins_by_day = []
    for i in range(29, -1, -1):
        day = now - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        day_end = (day.replace(hour=23, minute=59, second=59, microsecond=999999)).isoformat()
        count = await db.checkins.count_documents({
            "created_at": {"$gte": day_start, "$lte": day_end}
        })
        checkins_by_day.append({
            "date": day.strftime("%d/%m"),
            "count": count
        })
    
    # ---- Level distribution ----
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_distribution = []
    for level in levels:
        count = await db.users.count_documents({"role": "alumno", "nivel_actual": level["orden"]})
        level_distribution.append({
            "name": level["nombre"],
            "value": count,
            "color": level.get("color_bg", "#333")
        })
    
    # ---- Retention rate ----
    total_alumnos = await db.users.count_documents({"role": "alumno"})
    thirty_days_ago = (now - timedelta(days=30)).isoformat()
    active_alumnos = len(await db.checkins.distinct("user_id", {"created_at": {"$gte": thirty_days_ago}}))
    retention_rate = round((active_alumnos / total_alumnos * 100), 1) if total_alumnos > 0 else 0
    
    seven_days_ago = (now - timedelta(days=7)).isoformat()
    active_week = len(await db.checkins.distinct("user_id", {"created_at": {"$gte": seven_days_ago}}))
    weekly_rate = round((active_week / total_alumnos * 100), 1) if total_alumnos > 0 else 0
    
    # ---- Top alumnos ----
    top_alumnos = await db.users.find(
        {"role": "alumno"}, 
        {"_id": 0, "user_id": 1, "nombre": 1, "apellido": 1, "total_checkins": 1, "nivel_actual": 1, "checkins_periodo": 1}
    ).sort("total_checkins", -1).to_list(10)
    for a in top_alumnos:
        level = next((l for l in levels if l["orden"] == a.get("nivel_actual", 1)), None)
        a["nivel_nombre"] = level["nombre"] if level else "Sin nivel"
    
    # ---- Badge stats ----
    badges = await db.badges.find({"activo": True}, {"_id": 0}).to_list(100)
    badge_stats = []
    for badge in badges:
        earned = await db.user_badges.count_documents({"badge_id": badge["badge_id"]})
        badge_stats.append({
            "name": badge["nombre"],
            "badge_id": badge["badge_id"],
            "earned_count": earned,
            "total_alumnos": total_alumnos,
            "percentage": round((earned / total_alumnos * 100), 1) if total_alumnos > 0 else 0
        })
    badge_stats.sort(key=lambda x: x["earned_count"], reverse=True)
    
    # ---- Check-ins by day of week ----
    checkins_by_weekday = [0] * 7
    dias_names = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    all_recent_checkins = await db.checkins.find(
        {"created_at": {"$gte": thirty_days_ago}}, {"_id": 0, "created_at": 1}
    ).to_list(100000)
    for c in all_recent_checkins:
        try:
            dt = datetime.fromisoformat(c["created_at"].replace('Z', '+00:00'))
            checkins_by_weekday[dt.weekday()] += 1
        except:
            pass
    weekday_data = [{"day": dias_names[i], "count": checkins_by_weekday[i]} for i in range(7)]
    
    # ---- New signups (last 30 days) ----
    new_signups = await db.users.count_documents({
        "role": "alumno",
        "created_at": {"$gte": thirty_days_ago}
    })
    
    return {
        "checkins_trend": checkins_by_day,
        "level_distribution": level_distribution,
        "retention": {
            "monthly_rate": retention_rate,
            "weekly_rate": weekly_rate,
            "active_monthly": active_alumnos,
            "active_weekly": active_week,
            "total_alumnos": total_alumnos
        },
        "top_alumnos": top_alumnos,
        "badge_stats": badge_stats,
        "checkins_by_weekday": weekday_data,
        "new_signups_30d": new_signups
    }

@stats_router.post("/recalculate-levels")
async def recalculate_all_user_levels(request: Request):
    """
    Recalculate checkins_periodo and nivel_actual for all alumnos based on their actual check-ins
    within their current evaluation period.
    """
    await require_superadmin(request)
    
    config = await db.app_config.find_one({}, {"_id": 0})
    retention_days = config.get("retention_period_days", 30) if config else 30
    
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    if not levels:
        return {"message": "No hay niveles configurados", "updated": 0}
    
    level_by_orden = {l["orden"]: l for l in levels}
    min_orden = min(l["orden"] for l in levels)
    
    alumnos = await db.users.find({"role": "alumno"}, {"_id": 0}).to_list(10000)
    
    now = datetime.now(timezone.utc)
    updated_count = 0
    results = []
    
    for alumno in alumnos:
        user_id = alumno["user_id"]
        
        # Parse periodo_inicio
        periodo_inicio_str = alumno.get("periodo_inicio")
        if periodo_inicio_str:
            try:
                periodo_inicio = datetime.fromisoformat(periodo_inicio_str.replace('Z', '+00:00'))
                if periodo_inicio.tzinfo is None:
                    periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
            except:
                periodo_inicio = datetime.now(timezone.utc)
        else:
            created_at_str = alumno.get("created_at", datetime.now(timezone.utc).isoformat())
            try:
                periodo_inicio = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                if periodo_inicio.tzinfo is None:
                    periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
            except:
                periodo_inicio = datetime.now(timezone.utc)
        
        days_in_cycle = (now - periodo_inicio).days
        
        # If cycle has ended, reset it
        if days_in_cycle >= retention_days:
            periodo_inicio = now
            days_in_cycle = 0
        
        # Count actual check-ins in the current period
        actual_checkins_periodo = await db.checkins.count_documents({
            "user_id": user_id,
            "created_at": {"$gte": periodo_inicio.isoformat()}
        })
        
        # Determine correct level based on actual check-ins
        new_nivel = min_orden
        for level in sorted(levels, key=lambda x: x["orden"], reverse=True):
            if actual_checkins_periodo >= level.get("min_checkins", 0):
                new_nivel = level["orden"]
                break
        
        old_nivel = alumno.get("nivel_actual", 1)
        old_checkins_periodo = alumno.get("checkins_periodo", 0)
        
        # Update user
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {
                "checkins_periodo": actual_checkins_periodo,
                "periodo_inicio": periodo_inicio.isoformat(),
                "nivel_actual": new_nivel
            }}
        )
        
        if old_nivel != new_nivel or old_checkins_periodo != actual_checkins_periodo:
            updated_count += 1
            results.append({
                "user_id": user_id,
                "nombre": f"{alumno.get('nombre', '')} {alumno.get('apellido', '')}",
                "old_nivel": old_nivel,
                "new_nivel": new_nivel,
                "old_checkins_periodo": old_checkins_periodo,
                "new_checkins_periodo": actual_checkins_periodo
            })
    
    return {
        "message": f"Recalculación completada. {updated_count} usuarios actualizados.",
        "retention_days": retention_days,
        "total_alumnos": len(alumnos),
        "updated": updated_count,
        "changes": results[:50]  # Limit response
    }

@stats_router.post("/send-weekly-summary")
async def trigger_weekly_summary(request: Request):
    """Manually trigger the weekly summary email (admin only)."""
    await require_superadmin(request)
    await send_weekly_summary()
    return {"message": "Resumen semanal enviado"}

@stats_router.post("/test-email")
async def test_email_send(request: Request):
    """Send a test email to the requesting admin (admin only)."""
    admin = await require_superadmin(request)
    admin_email = admin.get("email", "")
    admin_name = admin.get("nombre", "Admin")
    if not admin_email:
        raise HTTPException(status_code=400, detail="No se encontró email del admin")
    first_level = await db.levels.find_one({"orden": 1}, {"_id": 0})
    lv_name = first_level["nombre"] if first_level else "TBN Club"
    lv_bg = _extract_solid_color(first_level.get("color_bg")) if first_level else "#1a1a2e"
    lv_text = first_level.get("color_text", "#ffffff") if first_level else "#ffffff"
    subj, html = build_welcome_email(admin_name, lv_name, lv_bg, lv_text)
    result = send_brevo_email(admin_email, admin_name, f"[TEST] {subj}", html)
    if result:
        return {"message": f"Email de prueba enviado a {admin_email}"}
    raise HTTPException(status_code=500, detail="Error al enviar email de prueba. Revisa los logs del servidor.")

# ==================== WALLET ROUTES ====================

@wallet_router.get("/google/link")
async def get_google_wallet_link(request: Request):
    """Generate an Add to Google Wallet link for the current user."""
    user = await get_current_user(request)
    if user.get("role") != "alumno":
        raise HTTPException(status_code=403, detail="Solo alumnos pueden obtener tarjeta de Wallet")

    if not google_wallet_client:
        raise HTTPException(status_code=503, detail="Google Wallet no está configurado")

    # Ensure class exists
    ensure_wallet_class()

    # Get level name
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_by_orden = {l["orden"]: l for l in levels}
    nivel_nombre = level_by_orden.get(user.get("nivel_actual", 1), {}).get("nombre", "Sin nivel")

    link = generate_wallet_link(
        user, nivel_nombre,
        user.get("checkins_periodo", 0),
        user.get("total_checkins", 0)
    )
    if link:
        return {"wallet_link": link}
    raise HTTPException(status_code=500, detail="Error generando enlace de Google Wallet")

@wallet_router.post("/google/update")
async def update_google_wallet_pass(request: Request):
    """Force-update the wallet pass for the current user."""
    user = await get_current_user(request)
    if user.get("role") != "alumno":
        raise HTTPException(status_code=403, detail="Solo alumnos")

    if not google_wallet_client:
        raise HTTPException(status_code=503, detail="Google Wallet no está configurado")

    # Ensure class exists first
    ensure_wallet_class()

    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_by_orden = {l["orden"]: l for l in levels}
    nivel_nombre = level_by_orden.get(user.get("nivel_actual", 1), {}).get("nombre", "Sin nivel")

    result = create_or_update_wallet_object(
        user, nivel_nombre,
        user.get("checkins_periodo", 0),
        user.get("total_checkins", 0)
    )
    if result:
        return {"message": "Tarjeta actualizada en Google Wallet"}
    raise HTTPException(status_code=500, detail="Error actualizando Google Wallet")

# ==================== SUCURSALES ROUTES ====================

@sucursales_router.get("/")
async def get_sucursales(request: Request):
    await require_admin(request)
    sucursales = await db.sucursales.find({}, {"_id": 0}).to_list(100)
    return sucursales

@sucursales_router.post("/")
async def create_sucursal(sucursal: SucursalCreate, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo admin puede crear sucursales")
    
    sucursal_doc = {
        "sucursal_id": f"suc_{uuid.uuid4().hex[:12]}",
        **sucursal.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.sucursales.insert_one(sucursal_doc)
    if "_id" in sucursal_doc:
        del sucursal_doc["_id"]
    return sucursal_doc

@sucursales_router.put("/{sucursal_id}")
async def update_sucursal(sucursal_id: str, updates: SucursalCreate, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo admin puede editar sucursales")
    
    await db.sucursales.update_one({"sucursal_id": sucursal_id}, {"$set": updates.model_dump()})
    sucursal = await db.sucursales.find_one({"sucursal_id": sucursal_id}, {"_id": 0})
    if not sucursal:
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")
    return sucursal

@sucursales_router.delete("/{sucursal_id}")
async def delete_sucursal(sucursal_id: str, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo admin puede eliminar sucursales")
    
    result = await db.sucursales.delete_one({"sucursal_id": sucursal_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")
    return {"message": "Sucursal eliminada"}

# ==================== QR CHECK-IN ROUTE ====================

@checkins_router.post("/qr")
async def checkin_by_qr(data: dict, request: Request):
    """Validate check-in by scanning QR code"""
    admin = await require_admin(request)
    
    qr_value = data.get("qr_value", "")
    
    # QR format: TBN:{numero_socio}:{user_id}
    if not qr_value.startswith("TBN:") and not qr_value.startswith("PILATES:"):
        raise HTTPException(status_code=400, detail="Código QR inválido")
    
    parts = qr_value.split(":")
    if len(parts) != 3:
        raise HTTPException(status_code=400, detail="Formato de QR inválido")
    
    numero_socio = parts[1]
    user_id = parts[2]
    
    # Verify user exists
    user = await db.users.find_one({"user_id": user_id, "numero_socio": numero_socio}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    if user["role"] != "alumno":
        raise HTTPException(status_code=400, detail="Solo alumnos pueden hacer check-in")
    
    # Create check-in
    checkin_doc = {
        "checkin_id": f"chk_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "validated": True,
        "validated_by": admin["user_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "method": "qr"
    }
    
    await db.checkins.insert_one(checkin_doc)
    
    # Update user stats
    new_total = user.get("total_checkins", 0) + 1
    new_periodo = user.get("checkins_periodo", 0) + 1
    
    new_level = await get_user_level(new_total)
    old_level_num = user.get("nivel_actual", 1)
    new_level_num = new_level.get("orden", 1)
    
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {
            "total_checkins": new_total,
            "checkins_periodo": new_periodo,
            "nivel_actual": new_level_num
        }}
    )
    
    # Check for level up notification
    if new_level_num > old_level_num:
        notification = {
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "tipo": "nivel",
            "mensaje": f"¡Felicidades! Has subido al nivel {new_level['nombre']}",
            "leido": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    await check_and_award_badges(user_id)
    
    if "_id" in checkin_doc:
        del checkin_doc["_id"]
    
    return {
        "checkin": checkin_doc,
        "user": {
            "nombre": user["nombre"],
            "apellido": user["apellido"],
            "numero_socio": user["numero_socio"],
            "new_total_checkins": new_total,
            "nivel": new_level["nombre"],
            "level_up": new_level_num > old_level_num
        }
    }

# Include all routers
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(checkins_router)
api_router.include_router(levels_router)
api_router.include_router(badges_router)
api_router.include_router(config_router)
api_router.include_router(notifications_router)
api_router.include_router(stats_router)
api_router.include_router(sucursales_router)
api_router.include_router(wallet_router)

app.include_router(api_router)

# Read CORS origins from environment variable
cors_origins_str = os.environ.get('CORS_ORIGINS', '*')
if cors_origins_str == '*':
    cors_origins = ['*']
else:
    cors_origins = [origin.strip() for origin in cors_origins_str.split(',')]

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

# ==================== WEEKLY SUMMARY CRON JOB ====================

async def send_weekly_summary():
    """Send weekly summary email to all alumnos every Monday."""
    logger.info("Starting weekly summary email job...")
    try:
        alumnos = await db.users.find({"role": "alumno"}, {"_id": 0}).to_list(10000)
        if not alumnos:
            logger.info("No alumnos found for weekly summary")
            return

        config = await db.app_config.find_one({}, {"_id": 0})
        retention_days = config.get("retention_period_days", 30) if config else 30

        levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
        level_by_orden = {l["orden"]: l for l in levels}

        now = datetime.now(timezone.utc)
        week_ago = (now - timedelta(days=7)).isoformat()

        sent = 0
        for alumno in alumnos:
            user_id = alumno["user_id"]
            email = alumno.get("email", "")
            nombre = alumno.get("nombre", "")
            if not email:
                continue

            # Check-ins this week
            checkins_semana = await db.checkins.count_documents({
                "user_id": user_id,
                "created_at": {"$gte": week_ago}
            })

            checkins_periodo = alumno.get("checkins_periodo", 0)
            nivel_nombre = level_by_orden.get(alumno.get("nivel_actual", 1), {}).get("nombre", "Sin nivel")

            # Days remaining in cycle
            periodo_inicio_str = alumno.get("periodo_inicio")
            if periodo_inicio_str:
                try:
                    periodo_inicio = datetime.fromisoformat(periodo_inicio_str.replace('Z', '+00:00'))
                    if periodo_inicio.tzinfo is None:
                        periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
                except Exception:
                    periodo_inicio = now
            else:
                periodo_inicio = now
            days_in_cycle = (now - periodo_inicio).days
            dias_restantes = max(0, retention_days - days_in_cycle)

            # Recent badges (last 7 days)
            recent_badges = await db.user_badges.find({
                "user_id": user_id,
                "earned_at": {"$gte": week_ago}
            }, {"_id": 0}).to_list(100)
            badges_recientes = []
            for ub in recent_badges:
                badge = await db.badges.find_one({"badge_id": ub["badge_id"]}, {"_id": 0})
                if badge:
                    badges_recientes.append(badge["nombre"])

            try:
                user_level_info = level_by_orden.get(alumno.get("nivel_actual", 1), {})
                lv_bg = _extract_solid_color(user_level_info.get("color_bg"))
                lv_text = user_level_info.get("color_text", "#ffffff")
                subj, html = build_weekly_summary_email(
                    nombre, checkins_semana, checkins_periodo,
                    nivel_nombre, dias_restantes, badges_recientes,
                    lv_bg, lv_text
                )
                send_brevo_email(email, nombre, subj, html)
                sent += 1
            except Exception as e:
                logger.error(f"Failed to send weekly summary to {email}: {e}")

        logger.info(f"Weekly summary sent to {sent}/{len(alumnos)} alumnos")
    except Exception as e:
        logger.error(f"Weekly summary job error: {e}")

# APScheduler setup
scheduler = AsyncIOScheduler()
scheduler.add_job(send_weekly_summary, 'cron', day_of_week='mon', hour=9, minute=0, timezone='America/Mexico_City')

@app.on_event("startup")
async def start_scheduler():
    scheduler.start()
    logger.info("APScheduler started - weekly summary every Monday at 9:00 AM (Mexico City)")


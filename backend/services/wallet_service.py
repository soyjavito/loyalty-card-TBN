import logging
import os
import json
import jwt
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials as GoogleCredentials
from googleapiclient.discovery import build as google_build
from googleapiclient.errors import HttpError as GoogleHttpError

load_dotenv(Path(__file__).parent.parent / '.env')

logger = logging.getLogger(__name__)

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
        logger.info("Google Wallet API client initialized")
    except Exception as e:
        logger.error(f"Failed to init Google Wallet client: {e}")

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

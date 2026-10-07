from fastapi import APIRouter, HTTPException, Request, Response
import uuid
import logging
from datetime import datetime, timezone, timedelta

from database import db
from models import UserCreate, UserLogin
from services.auth_service import (
    hash_password, verify_password, create_jwt_token,
    get_current_user, generate_socio_number, JWT_EXPIRATION_HOURS
)
from services.email_service import send_brevo_email, build_welcome_email, _extract_solid_color
from helpers import check_user_cycle_and_level

logger = logging.getLogger(__name__)

auth_router = APIRouter(prefix="/auth", tags=["auth"])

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
            except Exception:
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

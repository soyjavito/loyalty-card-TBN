from fastapi import APIRouter, HTTPException, Request
import uuid
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from database import db
from models import CheckInCreate
from services.auth_service import get_current_user, require_admin
from services.email_service import send_brevo_email, build_level_up_email, _extract_solid_color
from services.wallet_service import create_or_update_wallet_object, google_wallet_client
from helpers import check_user_cycle_and_level, check_and_award_badges, process_checkin_level_update

logger = logging.getLogger(__name__)

checkins_router = APIRouter(prefix="/checkins", tags=["checkins"])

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

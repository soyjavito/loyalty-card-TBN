from fastapi import APIRouter, HTTPException, Request

from database import db
from services.auth_service import get_current_user
from services.wallet_service import (
    ensure_wallet_class, generate_wallet_link,
    create_or_update_wallet_object, google_wallet_client
)
from helpers import get_user_level

wallet_router = APIRouter(prefix="/wallet", tags=["wallet"])


@wallet_router.get("/pass/{user_id}")
async def generate_wallet_pass(user_id: str, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] == "alumno" and current_user["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    level = await get_user_level(user.get("total_checkins", 0))
    config = await db.app_config.find_one({}, {"_id": 0})
    return {
        "type": "loyalty",
        "member_id": user["numero_socio"],
        "member_name": f"{user['nombre']} {user['apellido']}",
        "level": level["nombre"],
        "level_color": level["color_bg"],
        "total_checkins": user.get("total_checkins", 0),
        "description": config.get("card_description", "") if config else "",
        "qr_value": f"TBN:{user['numero_socio']}:{user_id}"
    }


@wallet_router.get("/google/link")
async def get_google_wallet_link(request: Request):
    user = await get_current_user(request)
    if user.get("role") != "alumno":
        raise HTTPException(status_code=403, detail="Solo alumnos pueden obtener tarjeta de Wallet")
    if not google_wallet_client:
        raise HTTPException(status_code=503, detail="Google Wallet no está configurado")
    ensure_wallet_class()
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_by_orden = {l["orden"]: l for l in levels}
    nivel_nombre = level_by_orden.get(user.get("nivel_actual", 1), {}).get("nombre", "Sin nivel")
    link = generate_wallet_link(user, nivel_nombre, user.get("checkins_periodo", 0), user.get("total_checkins", 0))
    if link:
        return {"wallet_link": link}
    raise HTTPException(status_code=500, detail="Error generando enlace de Google Wallet")


@wallet_router.post("/google/update")
async def update_google_wallet_pass(request: Request):
    user = await get_current_user(request)
    if user.get("role") != "alumno":
        raise HTTPException(status_code=403, detail="Solo alumnos")
    if not google_wallet_client:
        raise HTTPException(status_code=503, detail="Google Wallet no está configurado")
    ensure_wallet_class()
    levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
    level_by_orden = {l["orden"]: l for l in levels}
    nivel_nombre = level_by_orden.get(user.get("nivel_actual", 1), {}).get("nombre", "Sin nivel")
    result = create_or_update_wallet_object(user, nivel_nombre, user.get("checkins_periodo", 0), user.get("total_checkins", 0))
    if result:
        return {"message": "Tarjeta actualizada en Google Wallet"}
    raise HTTPException(status_code=500, detail="Error actualizando Google Wallet")

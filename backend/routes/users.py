from fastapi import APIRouter, HTTPException, Request
import uuid
import os
import logging
from datetime import datetime, timezone
from typing import List

from database import db
from models import StaffCreate
from services.auth_service import (
    get_current_user, require_admin, require_superadmin,
    hash_password, generate_socio_number
)
from services.email_service import (
    send_brevo_email, build_welcome_email, _extract_solid_color,
    _email_base_style, _logo_html
)
from helpers import get_user_level

logger = logging.getLogger(__name__)

users_router = APIRouter(prefix="/users", tags=["users"])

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

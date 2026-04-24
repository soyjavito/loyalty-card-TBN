from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone, timedelta
import uuid

from database import db
from models import ConfigUpdate, ConfigResponse
from services.auth_service import get_current_user, require_superadmin
from services.email_service import send_brevo_email, build_level_down_email, build_level_up_email, _extract_solid_color
from services.wallet_service import create_or_update_wallet_object

config_router = APIRouter(prefix="/config", tags=["config"])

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

import uuid
import logging
from datetime import datetime, timezone, timedelta

from database import db
from services.email_service import (
    send_brevo_email, build_level_up_email, build_level_down_email,
    _extract_solid_color
)
from services.wallet_service import create_or_update_wallet_object

logger = logging.getLogger(__name__)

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
        except Exception:
            periodo_inicio = datetime.now(timezone.utc)
    else:
        # Use created_at as initial periodo_inicio
        created_at_str = user.get("created_at", datetime.now(timezone.utc).isoformat())
        try:
            periodo_inicio = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
            if periodo_inicio.tzinfo is None:
                periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
        except Exception:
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


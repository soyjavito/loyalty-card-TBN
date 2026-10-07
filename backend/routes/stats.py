from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone, timedelta
import logging

from database import db
from services.auth_service import require_admin, require_superadmin
from services.email_service import send_brevo_email, build_welcome_email, _extract_solid_color

logger = logging.getLogger(__name__)

stats_router = APIRouter(prefix="/stats", tags=["stats"])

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
        except Exception:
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
            except Exception:
                periodo_inicio = datetime.now(timezone.utc)
        else:
            created_at_str = alumno.get("created_at", datetime.now(timezone.utc).isoformat())
            try:
                periodo_inicio = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
                if periodo_inicio.tzinfo is None:
                    periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
            except Exception:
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
    # Import at runtime to avoid circular imports
    from server import send_weekly_summary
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

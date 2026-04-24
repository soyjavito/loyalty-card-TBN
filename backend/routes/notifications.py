from fastapi import APIRouter, HTTPException, Request
import uuid
from datetime import datetime, timezone

from database import db
from services.auth_service import get_current_user

notifications_router = APIRouter(prefix="/notifications", tags=["notifications"])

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

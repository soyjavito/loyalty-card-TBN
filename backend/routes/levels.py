from fastapi import APIRouter, HTTPException, Request
from typing import List
import uuid

from database import db
from models import LevelCreate, LevelResponse
from services.auth_service import require_superadmin

levels_router = APIRouter(prefix="/levels", tags=["levels"])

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

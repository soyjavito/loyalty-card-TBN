from fastapi import APIRouter, HTTPException, Request
import uuid
from datetime import datetime, timezone

from database import db
from models import SucursalCreate, SucursalResponse
from services.auth_service import require_superadmin, require_admin, get_current_user

sucursales_router = APIRouter(prefix="/sucursales", tags=["sucursales"])

# ==================== SUCURSALES ROUTES ====================

@sucursales_router.get("/")
async def get_sucursales(request: Request):
    await require_admin(request)
    sucursales = await db.sucursales.find({}, {"_id": 0}).to_list(100)
    return sucursales

@sucursales_router.post("/")
async def create_sucursal(sucursal: SucursalCreate, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo admin puede crear sucursales")
    
    sucursal_doc = {
        "sucursal_id": f"suc_{uuid.uuid4().hex[:12]}",
        **sucursal.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.sucursales.insert_one(sucursal_doc)
    if "_id" in sucursal_doc:
        del sucursal_doc["_id"]
    return sucursal_doc

@sucursales_router.put("/{sucursal_id}")
async def update_sucursal(sucursal_id: str, updates: SucursalCreate, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo admin puede editar sucursales")
    
    await db.sucursales.update_one({"sucursal_id": sucursal_id}, {"$set": updates.model_dump()})
    sucursal = await db.sucursales.find_one({"sucursal_id": sucursal_id}, {"_id": 0})
    if not sucursal:
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")
    return sucursal

@sucursales_router.delete("/{sucursal_id}")
async def delete_sucursal(sucursal_id: str, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo admin puede eliminar sucursales")
    
    result = await db.sucursales.delete_one({"sucursal_id": sucursal_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Sucursal no encontrada")
    return {"message": "Sucursal eliminada"}

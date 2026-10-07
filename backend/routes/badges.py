from fastapi import APIRouter, HTTPException, Request, UploadFile, File
from fastapi.responses import StreamingResponse
from typing import List, Optional
from pathlib import Path
from datetime import datetime, timezone
import uuid
import os

from database import db
from models import BadgeCreate, BadgeResponse
from services.auth_service import get_current_user, require_admin, require_superadmin
from helpers import check_and_award_badges, record_badge_validation, calculate_user_streak, check_category_daily_limit

badges_router = APIRouter(prefix="/badges", tags=["badges"])

# ==================== BADGES ROUTES ====================

# --- Categories & Families ---

@badges_router.get("/categories")
async def get_badge_categories():
    cats = await db.badge_categories.find({}, {"_id": 0}).to_list(100)
    return cats

@badges_router.post("/categories")
async def create_badge_category(data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    existing = await db.badge_categories.find_one({"nombre": name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Categoría ya existe")
    cat = {"category_id": f"cat_{uuid.uuid4().hex[:8]}", "nombre": name, "created_at": datetime.now(timezone.utc).isoformat()}
    await db.badge_categories.insert_one(cat)
    if "_id" in cat: del cat["_id"]
    return cat

@badges_router.put("/categories/{category_id}")
async def update_badge_category(category_id: str, data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    result = await db.badge_categories.update_one({"category_id": category_id}, {"$set": {"nombre": name}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    return {"message": "Categoría actualizada"}

@badges_router.delete("/categories/{category_id}")
async def delete_badge_category(category_id: str, request: Request):
    await require_superadmin(request)
    await db.badge_categories.delete_one({"category_id": category_id})
    await db.badges.update_many({"categoria_id": category_id}, {"$set": {"categoria_id": None}})
    return {"message": "Categoría eliminada"}

@badges_router.get("/families")
async def get_badge_families():
    fams = await db.badge_families.find({}, {"_id": 0}).to_list(100)
    return fams

@badges_router.post("/families")
async def create_badge_family(data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    existing = await db.badge_families.find_one({"nombre": name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Familia ya existe")
    fam = {"family_id": f"fam_{uuid.uuid4().hex[:8]}", "nombre": name, "created_at": datetime.now(timezone.utc).isoformat()}
    await db.badge_families.insert_one(fam)
    if "_id" in fam: del fam["_id"]
    return fam

@badges_router.put("/families/{family_id}")
async def update_badge_family(family_id: str, data: dict, request: Request):
    await require_superadmin(request)
    name = data.get("nombre", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Nombre requerido")
    result = await db.badge_families.update_one({"family_id": family_id}, {"$set": {"nombre": name}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Familia no encontrada")
    return {"message": "Familia actualizada"}

@badges_router.delete("/families/{family_id}")
async def delete_badge_family(family_id: str, request: Request):
    await require_superadmin(request)
    await db.badge_families.delete_one({"family_id": family_id})
    await db.badges.update_many({"familia_id": family_id}, {"$set": {"familia_id": None}})
    return {"message": "Familia eliminada"}

# --- Badge CRUD ---

@badges_router.get("/")
async def get_badges():
    badges = await db.badges.find({}, {"_id": 0}).to_list(100)
    # Enrich with category/family names
    categories = {c["category_id"]: c["nombre"] for c in await db.badge_categories.find({}, {"_id": 0}).to_list(100)}
    families = {f["family_id"]: f["nombre"] for f in await db.badge_families.find({}, {"_id": 0}).to_list(100)}
    for badge in badges:
        if "icono_tipo" not in badge:
            badge["icono_tipo"] = "lucide"
        if "dificultad" not in badge:
            badge["dificultad"] = "1"
        if "condicion" not in badge:
            badge["condicion"] = ""
        badge["categoria_nombre"] = categories.get(badge.get("categoria_id"), "")
        badge["familia_nombre"] = families.get(badge.get("familia_id"), "")
    return badges

@badges_router.post("/", response_model=BadgeResponse)
async def create_badge(badge: BadgeCreate, request: Request):
    await require_superadmin(request)
    
    badge_doc = {
        "badge_id": f"badge_{uuid.uuid4().hex[:12]}",
        **badge.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.badges.insert_one(badge_doc)
    if "_id" in badge_doc:
        del badge_doc["_id"]
    return badge_doc

@badges_router.put("/{badge_id}/", response_model=BadgeResponse)
async def update_badge(badge_id: str, updates: BadgeCreate, request: Request):
    await require_superadmin(request)
    
    update_dict = updates.model_dump()
    await db.badges.update_one({"badge_id": badge_id}, {"$set": update_dict})
    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    return badge

@badges_router.delete("/{badge_id}/")
async def delete_badge(badge_id: str, request: Request):
    await require_superadmin(request)
    result = await db.badges.delete_one({"badge_id": badge_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    # Cleanup: remove orphaned user_badges, progress and validations
    await db.user_badges.delete_many({"badge_id": badge_id})
    await db.badge_progress.delete_many({"badge_id": badge_id})
    await db.badge_validations.delete_many({"badge_id": badge_id})
    return {"message": "Badge eliminado"}

# ==================== BULK UPLOAD & IMAGE ENDPOINTS ====================

IMAGE_MAX_SIZE_KB = 500
IMAGE_MAX_WIDTH = 512
IMAGE_MAX_HEIGHT = 512
IMAGE_SPECS = f"PNG, máx {IMAGE_MAX_SIZE_KB}KB, máx {IMAGE_MAX_WIDTH}x{IMAGE_MAX_HEIGHT}px"

DIFICULTAD_NAMES = {"fácil": "1", "facil": "1", "medio": "2", "difícil": "3", "dificil": "3", "extremo": "4"}
REQUISITO_NAMES = {"checkins": "checkins", "check-ins": "checkins", "racha": "racha", "individual": "individual", "progresivo": "progresivo", "acumulativo": "acumulativo"}

@badges_router.get("/template")
async def download_badge_template(request: Request):
    """Download Excel template for bulk badge upload"""
    await require_superadmin(request)
    import openpyxl
    from io import BytesIO

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Retos"

    headers = ["nombre", "descripcion", "condicion", "dificultad", "tipo_requisito", "valor_requisito", "categoria", "familia", "imagen", "activo"]
    header_descriptions = [
        "Nombre del reto (obligatorio)",
        "Descripción del reto (obligatorio)",
        "Condición adicional (opcional)",
        "Fácil, Medio, Difícil o Extremo",
        "checkins, racha, individual, progresivo o acumulativo",
        "Valor numérico (ej: 10)",
        "Nombre de la categoría (opcional)",
        "Nombre de la familia (opcional)",
        "Nombre del archivo PNG (ej: reto1.png)",
        "SI o NO"
    ]

    for col, (h, desc) in enumerate(zip(headers, header_descriptions), 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = openpyxl.styles.Font(bold=True)
        ws.cell(row=2, column=col, value=desc)
        ws.cell(row=2, column=col).font = openpyxl.styles.Font(italic=True, color="888888")

    # Example row
    example = ["Primer Paso", "Completa tu primer check-in", "", "Fácil", "checkins", 1, "Asistencia", "", "primer_paso.png", "SI"]
    for col, val in enumerate(example, 1):
        ws.cell(row=3, column=col, value=val)

    # Instructions sheet
    ws2 = wb.create_sheet("Instrucciones")
    instructions = [
        "INSTRUCCIONES DE CARGA MASIVA DE RETOS",
        "",
        "1. Llena los datos en la hoja 'Retos' a partir de la fila 3 (la fila 2 son descripciones).",
        "2. Campos obligatorios: nombre, descripcion, dificultad, tipo_requisito.",
        "3. Dificultad: Fácil, Medio, Difícil o Extremo.",
        "4. Tipo de requisito: checkins, racha, individual, progresivo o acumulativo.",
        "5. Si incluyes imágenes, sube un archivo ZIP con las imágenes PNG.",
        f"6. Especificaciones de imagen: {IMAGE_SPECS}",
        "7. El nombre en la columna 'imagen' debe coincidir exactamente con el archivo en el ZIP.",
        "8. Si la categoría o familia no existe, se reportará como error.",
        "9. Activo: escribe SI o NO. Si se deja vacío se asume SI.",
        "",
        "Si hay errores, se descargará automáticamente un Excel con una columna de errores.",
        "Todos los errores deben corregirse antes de poder cargar los retos."
    ]
    for i, line in enumerate(instructions, 1):
        ws2.cell(row=i, column=1, value=line)

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": "attachment; filename=plantilla_retos.xlsx"})


@badges_router.post("/bulk-upload")
async def bulk_upload_badges(request: Request, file: UploadFile = File(...), images: Optional[UploadFile] = File(None)):
    """Bulk upload badges from Excel with optional ZIP of images"""
    await require_superadmin(request)
    import openpyxl
    from io import BytesIO
    import zipfile
    from PIL import Image

    # Read Excel
    excel_data = await file.read()
    try:
        wb = openpyxl.load_workbook(BytesIO(excel_data))
        ws = wb["Retos"] if "Retos" in wb.sheetnames else wb.active
    except Exception:
        raise HTTPException(status_code=400, detail="No se pudo leer el archivo Excel. Asegúrate de usar la plantilla oficial.")

    # Read images ZIP if provided
    image_files = {}
    if images and images.filename:
        zip_data = await images.read()
        try:
            with zipfile.ZipFile(BytesIO(zip_data)) as zf:
                for name in zf.namelist():
                    if name.lower().endswith(".png") and not name.startswith("__MACOSX"):
                        basename = os.path.basename(name)
                        image_files[basename.lower()] = zf.read(name)
        except Exception:
            raise HTTPException(status_code=400, detail="No se pudo leer el archivo ZIP de imágenes.")

    # Load categories and families for validation
    categories = {c["nombre"].lower(): c["category_id"] for c in await db.badge_categories.find({}, {"_id": 0}).to_list(100)}
    families = {f["nombre"].lower(): f["family_id"] for f in await db.badge_families.find({}, {"_id": 0}).to_list(100)}

    # Parse rows (skip header row 1 and description row 2)
    rows = []
    errors = []
    for row_idx, row in enumerate(ws.iter_rows(min_row=3, values_only=False), start=3):
        vals = [cell.value for cell in row[:10]]
        nombre, descripcion, condicion, dificultad, tipo_req, valor_req, categoria, familia, imagen, activo = (list(vals) + [None]*10)[:10]

        # Skip empty rows
        if not nombre and not descripcion:
            continue

        row_errors = []

        # Validate required fields
        if not nombre or not str(nombre).strip():
            row_errors.append("nombre es obligatorio")
        if not descripcion or not str(descripcion).strip():
            row_errors.append("descripcion es obligatoria")

        # Validate dificultad
        dif_val = "1"
        if dificultad:
            dif_key = str(dificultad).strip().lower()
            if dif_key in DIFICULTAD_NAMES:
                dif_val = DIFICULTAD_NAMES[dif_key]
            elif dif_key in ["1", "2", "3", "4"]:
                dif_val = dif_key
            else:
                row_errors.append(f"dificultad '{dificultad}' no válida (usa: Fácil, Medio, Difícil, Extremo)")
        else:
            row_errors.append("dificultad es obligatoria")

        # Validate tipo_requisito
        req_tipo = "checkins"
        if tipo_req:
            req_key = str(tipo_req).strip().lower()
            if req_key in REQUISITO_NAMES:
                req_tipo = REQUISITO_NAMES[req_key]
            else:
                row_errors.append(f"tipo_requisito '{tipo_req}' no válido (usa: checkins, racha, individual, progresivo, acumulativo)")
        else:
            row_errors.append("tipo_requisito es obligatorio")

        # Validate valor_requisito
        req_valor = 0
        if valor_req is not None:
            try:
                req_valor = int(valor_req)
            except (ValueError, TypeError):
                row_errors.append(f"valor_requisito '{valor_req}' debe ser un número")

        # Validate categoria
        cat_id = None
        if categoria and str(categoria).strip():
            cat_key = str(categoria).strip().lower()
            if cat_key in categories:
                cat_id = categories[cat_key]
            else:
                row_errors.append(f"categoría '{categoria}' no existe. Créala primero.")

        # Validate familia
        fam_id = None
        if familia and str(familia).strip():
            fam_key = str(familia).strip().lower()
            if fam_key in families:
                fam_id = families[fam_key]
            else:
                row_errors.append(f"familia '{familia}' no existe. Créala primero.")

        # Validate imagen
        img_filename = None
        if imagen and str(imagen).strip():
            img_filename = str(imagen).strip()
            img_key = img_filename.lower()
            if image_files:
                if img_key not in image_files:
                    row_errors.append(f"imagen '{img_filename}' no encontrada en el ZIP")
                else:
                    # Validate image specs
                    try:
                        img_data = image_files[img_key]
                        size_kb = len(img_data) / 1024
                        if size_kb > IMAGE_MAX_SIZE_KB:
                            row_errors.append(f"imagen '{img_filename}' pesa {size_kb:.0f}KB (máx {IMAGE_MAX_SIZE_KB}KB)")
                        img_obj = Image.open(BytesIO(img_data))
                        w, h = img_obj.size
                        if w > IMAGE_MAX_WIDTH or h > IMAGE_MAX_HEIGHT:
                            row_errors.append(f"imagen '{img_filename}' es {w}x{h}px (máx {IMAGE_MAX_WIDTH}x{IMAGE_MAX_HEIGHT}px)")
                    except Exception:
                        row_errors.append(f"imagen '{img_filename}' no es un PNG válido")
            else:
                row_errors.append(f"imagen '{img_filename}' especificada pero no se subió archivo ZIP")

        # Validate activo
        is_activo = True
        if activo and str(activo).strip().upper() == "NO":
            is_activo = False

        rows.append({
            "row_idx": row_idx,
            "nombre": str(nombre).strip() if nombre else "",
            "descripcion": str(descripcion).strip() if descripcion else "",
            "condicion": str(condicion).strip() if condicion else "",
            "dificultad": dif_val,
            "requisito_tipo": req_tipo,
            "requisito_valor": req_valor,
            "categoria_id": cat_id,
            "familia_id": fam_id,
            "imagen": img_filename,
            "activo": is_activo,
            "errors": row_errors,
        })
        if row_errors:
            errors.append({"row": row_idx, "errors": row_errors})

    if not rows:
        raise HTTPException(status_code=400, detail="El archivo no contiene datos. Llena a partir de la fila 3.")

    # If there are errors, generate error report Excel
    if errors:
        err_wb = openpyxl.Workbook()
        err_ws = err_wb.active
        err_ws.title = "Retos"
        # Copy headers + add error column
        original_headers = ["nombre", "descripcion", "condicion", "dificultad", "tipo_requisito", "valor_requisito", "categoria", "familia", "imagen", "activo", "ERRORES"]
        for col, h in enumerate(original_headers, 1):
            cell = err_ws.cell(row=1, column=col, value=h)
            cell.font = openpyxl.styles.Font(bold=True)
            if h == "ERRORES":
                cell.font = openpyxl.styles.Font(bold=True, color="FF0000")

        for i, r in enumerate(rows, 2):
            err_ws.cell(row=i, column=1, value=r["nombre"])
            err_ws.cell(row=i, column=2, value=r["descripcion"])
            err_ws.cell(row=i, column=3, value=r["condicion"])
            dif_labels = {"1": "Fácil", "2": "Medio", "3": "Difícil", "4": "Extremo"}
            err_ws.cell(row=i, column=4, value=dif_labels.get(r["dificultad"], r["dificultad"]))
            err_ws.cell(row=i, column=5, value=r["requisito_tipo"])
            err_ws.cell(row=i, column=6, value=r["requisito_valor"])
            err_ws.cell(row=i, column=7, value=r.get("categoria_id", ""))
            err_ws.cell(row=i, column=8, value=r.get("familia_id", ""))
            err_ws.cell(row=i, column=9, value=r["imagen"] or "")
            err_ws.cell(row=i, column=10, value="SI" if r["activo"] else "NO")
            if r["errors"]:
                cell = err_ws.cell(row=i, column=11, value=" | ".join(r["errors"]))
                cell.font = openpyxl.styles.Font(color="FF0000")

        buf = BytesIO()
        err_wb.save(buf)
        buf.seek(0)
        return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                headers={"Content-Disposition": "attachment; filename=errores_retos.xlsx",
                                         "X-Has-Errors": "true"})

    # No errors - create badges
    created_count = 0
    for r in rows:
        badge_id = f"badge_{uuid.uuid4().hex[:12]}"
        icono = "Award"
        icono_tipo = "lucide"

        # Save image if provided
        if r["imagen"] and r["imagen"].lower() in image_files:
            img_data = image_files[r["imagen"].lower()]
            img_dir = Path(__file__).parent / "static" / "badge_images"
            img_dir.mkdir(parents=True, exist_ok=True)
            img_path = img_dir / f"{badge_id}.png"
            img_path.write_bytes(img_data)
            icono = f"/api/static/badge_images/{badge_id}.png"
            icono_tipo = "custom"

        badge_doc = {
            "badge_id": badge_id,
            "nombre": r["nombre"],
            "descripcion": r["descripcion"],
            "condicion": r["condicion"],
            "categoria_id": r["categoria_id"],
            "familia_id": r["familia_id"],
            "icono": icono,
            "icono_tipo": icono_tipo,
            "requisito_tipo": r["requisito_tipo"],
            "requisito_valor": r["requisito_valor"],
            "dificultad": r["dificultad"],
            "orden_familia": 0,
            "activo": r["activo"],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.badges.insert_one(badge_doc)
        created_count += 1

    return {"message": f"{created_count} retos creados exitosamente", "count": created_count}


@badges_router.post("/{badge_id}/image")
async def upload_badge_image(badge_id: str, request: Request, file: UploadFile = File(...)):
    """Upload a PNG image for a specific badge"""
    await require_superadmin(request)
    from PIL import Image
    from io import BytesIO

    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")

    img_data = await file.read()

    # Validate file type
    if not file.filename.lower().endswith(".png"):
        raise HTTPException(status_code=400, detail="Solo se permiten archivos PNG")

    # Validate size
    size_kb = len(img_data) / 1024
    if size_kb > IMAGE_MAX_SIZE_KB:
        raise HTTPException(status_code=400, detail=f"La imagen pesa {size_kb:.0f}KB. Máximo permitido: {IMAGE_MAX_SIZE_KB}KB")

    # Validate dimensions
    try:
        img = Image.open(BytesIO(img_data))
        w, h = img.size
        if w > IMAGE_MAX_WIDTH or h > IMAGE_MAX_HEIGHT:
            raise HTTPException(status_code=400, detail=f"La imagen es {w}x{h}px. Máximo permitido: {IMAGE_MAX_WIDTH}x{IMAGE_MAX_HEIGHT}px")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="El archivo no es una imagen PNG válida")

    # Save image
    img_dir = Path(__file__).parent / "static" / "badge_images"
    img_dir.mkdir(parents=True, exist_ok=True)
    img_path = img_dir / f"{badge_id}.png"
    img_path.write_bytes(img_data)

    icon_url = f"/api/static/badge_images/{badge_id}.png"
    await db.badges.update_one({"badge_id": badge_id}, {"$set": {"icono": icon_url, "icono_tipo": "custom"}})

    return {"message": "Imagen subida exitosamente", "icon_url": icon_url}

@badges_router.get("/image-specs")
async def get_image_specs():
    """Return image specifications for badge uploads"""
    return {
        "max_size_kb": IMAGE_MAX_SIZE_KB,
        "max_width": IMAGE_MAX_WIDTH,
        "max_height": IMAGE_MAX_HEIGHT,
        "format": "PNG",
        "description": IMAGE_SPECS
    }

@badges_router.get("/user/{user_id}")
async def get_user_badges(user_id: str, request: Request):
    current_user = await get_current_user(request)
    if current_user["role"] == "alumno" and current_user["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    # Auto-check pending badges whenever badges are queried
    await check_and_award_badges(user_id)
    
    user_badges = await db.user_badges.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    
    # Enrich and filter out badges that no longer exist
    result = []
    for ub in user_badges:
        badge = await db.badges.find_one({"badge_id": ub["badge_id"]}, {"_id": 0})
        if badge and badge.get("activo", True):
            ub["badge_nombre"] = badge["nombre"]
            ub["badge_descripcion"] = badge.get("descripcion", "")
            ub["badge_icono"] = badge.get("icono", "Award")
            ub["badge_icono_tipo"] = badge.get("icono_tipo", "lucide")
            result.append(ub)
    
    return result

@badges_router.post("/award")
async def award_badge(data: dict, request: Request):
    admin = await require_admin(request)
    
    user_id = data.get("user_id")
    badge_id = data.get("badge_id")
    
    if not user_id or not badge_id:
        raise HTTPException(status_code=400, detail="user_id y badge_id requeridos")
    
    # Check if already awarded
    existing = await db.user_badges.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Badge ya otorgado")
    
    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    
    user_badge = {
        "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "badge_id": badge_id,
        "earned_at": datetime.now(timezone.utc).isoformat(),
        "validated_by": admin["user_id"]
    }
    await db.user_badges.insert_one(user_badge)
    
    # Remove MongoDB _id before returning
    if "_id" in user_badge:
        del user_badge["_id"]
    
    # Create notification
    notification = {
        "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
        "user_id": user_id,
        "tipo": "badge",
        "mensaje": f"¡Has recibido el badge '{badge['nombre']}'!",
        "leido": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notification)
    
    return user_badge

@badges_router.get("/user/{user_id}/progress")
async def get_user_badge_progress(user_id: str, request: Request):
    """
    Get badge progress for a user (for acciones_acumuladas type badges)
    """
    await require_admin(request)
    
    # Get all progress records for this user
    progress_list = await db.badge_progress.find(
        {"user_id": user_id},
        {"_id": 0}
    ).to_list(1000)
    
    return progress_list

@badges_router.get("/my-progress")
async def get_my_badge_progress(request: Request):
    """
    Get badge progress + current streak for current user
    """
    user = await get_current_user(request)
    
    progress_list = await db.badge_progress.find(
        {"user_id": user["user_id"]},
        {"_id": 0}
    ).to_list(1000)
    
    # Calculate current streak and include it
    streak = await calculate_user_streak(user["user_id"])
    
    return {
        "progress": progress_list,
        "streak": streak
    }

@badges_router.post("/add-progress")
async def add_badge_progress(data: dict, request: Request):
    """
    Add progress to a badge (for acciones_acumuladas type badges)
    """
    admin = await require_admin(request)
    
    user_id = data.get("user_id")
    badge_id = data.get("badge_id")
    amount = data.get("amount", 1)
    
    if not user_id or not badge_id:
        raise HTTPException(status_code=400, detail="user_id y badge_id requeridos")
    
    if amount < 1:
        raise HTTPException(status_code=400, detail="La cantidad debe ser al menos 1")
    
    # Check if badge exists and is acciones_acumuladas type
    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")
    
    if badge.get("requisito_tipo") != "acciones_acumuladas":
        raise HTTPException(status_code=400, detail="Este badge no es de tipo 'acciones acumuladas'")
    
    # Check if already earned
    existing_badge = await db.user_badges.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if existing_badge:
        raise HTTPException(status_code=400, detail="El usuario ya tiene este badge")
    
    # Get or create progress record
    progress = await db.badge_progress.find_one(
        {"user_id": user_id, "badge_id": badge_id},
        {"_id": 0}
    )
    
    if progress:
        new_progress = progress["current_progress"] + amount
        await db.badge_progress.update_one(
            {"user_id": user_id, "badge_id": badge_id},
            {"$set": {
                "current_progress": new_progress,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    else:
        new_progress = amount
        await db.badge_progress.insert_one({
            "progress_id": f"prog_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "badge_id": badge_id,
            "current_progress": new_progress,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    
    # Check if badge is now complete
    badge_earned = False
    if new_progress >= badge.get("requisito_valor", 1):
        # Award the badge
        user_badge = {
            "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "badge_id": badge_id,
            "earned_at": datetime.now(timezone.utc).isoformat(),
            "validated_by": admin["user_id"]
        }
        await db.user_badges.insert_one(user_badge)
        
        # Create notification
        notification = {
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "tipo": "badge",
            "mensaje": f"¡Has completado el badge '{badge['nombre']}'!",
            "leido": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
        badge_earned = True
    
    return {
        "user_id": user_id,
        "badge_id": badge_id,
        "current_progress": new_progress,
        "required": badge.get("requisito_valor", 1),
        "badge_earned": badge_earned
    }


@badges_router.post("/validate")
async def validate_badge_unified(data: dict, request: Request):
    """
    Unified badge validation endpoint for manual types: individual, progresivo, acumulativo.
    Enforces max 1 validation per category per day per student.
    """
    admin = await require_admin(request)

    user_id = data.get("user_id")
    badge_id = data.get("badge_id")
    amount = data.get("amount", 1)

    if not user_id or not badge_id:
        raise HTTPException(status_code=400, detail="user_id y badge_id requeridos")

    badge = await db.badges.find_one({"badge_id": badge_id}, {"_id": 0})
    if not badge:
        raise HTTPException(status_code=404, detail="Badge no encontrado")

    requisito_tipo = badge.get("requisito_tipo", "")
    if requisito_tipo not in ("individual", "progresivo", "acumulativo"):
        raise HTTPException(status_code=400, detail=f"Tipo '{requisito_tipo}' no soporta validación manual")

    # Check if already earned
    existing = await db.user_badges.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="El alumno ya tiene este badge")

    # Check category daily limit
    categoria_id = badge.get("categoria_id")
    if categoria_id:
        if await check_category_daily_limit(user_id, categoria_id):
            raise HTTPException(
                status_code=400,
                detail="Solo 1 reto por categoria al dia. Intenta mañana."
            )

    now_iso = datetime.now(timezone.utc).isoformat()

    if requisito_tipo == "individual":
        # Direct award
        user_badge = {
            "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
            "user_id": user_id,
            "badge_id": badge_id,
            "earned_at": now_iso,
            "validated_by": admin["user_id"]
        }
        await db.user_badges.insert_one(user_badge)
        if categoria_id:
            await record_badge_validation(user_id, badge_id, categoria_id, admin["user_id"])

        await db.notifications.insert_one({
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "tipo": "badge",
            "mensaje": f"¡Has recibido el badge '{badge['nombre']}'!",
            "leido": False, "created_at": now_iso
        })
        return {"badge_earned": True, "current_progress": 1, "required": 1}

    # For progresivo / acumulativo: increment progress
    increment = 1 if requisito_tipo == "progresivo" else max(1, int(amount))

    # For acumulativo with family: shared progress across all family badges
    familia_id = badge.get("familia_id")
    badges_to_update = [badge]
    if requisito_tipo == "acumulativo" and familia_id:
        siblings = await db.badges.find(
            {"familia_id": familia_id, "activo": True, "requisito_tipo": "acumulativo"},
            {"_id": 0}
        ).to_list(100)
        badges_to_update = siblings

        # Find the max progress across all family badges to keep them in sync
        max_progress = 0
        for sib in siblings:
            prog = await db.badge_progress.find_one(
                {"user_id": user_id, "badge_id": sib["badge_id"]}, {"_id": 0}
            )
            if prog and prog["current_progress"] > max_progress:
                max_progress = prog["current_progress"]
        shared_new_progress = max_progress + increment

        # Set ALL family badges to the same shared progress
        earned_any = []
        for target_badge in badges_to_update:
            target_id = target_badge["badge_id"]
            already_earned = await db.user_badges.find_one(
                {"user_id": user_id, "badge_id": target_id}, {"_id": 0}
            )

            # Update/create progress for ALL (even already earned, to keep counter in sync)
            existing_prog = await db.badge_progress.find_one(
                {"user_id": user_id, "badge_id": target_id}, {"_id": 0}
            )
            if existing_prog:
                await db.badge_progress.update_one(
                    {"user_id": user_id, "badge_id": target_id},
                    {"$set": {"current_progress": shared_new_progress, "updated_at": now_iso}}
                )
            else:
                await db.badge_progress.insert_one({
                    "progress_id": f"prog_{uuid.uuid4().hex[:12]}",
                    "user_id": user_id, "badge_id": target_id,
                    "current_progress": shared_new_progress,
                    "created_at": now_iso, "updated_at": now_iso
                })

            # Award if not already earned and meets threshold
            if not already_earned:
                req_val = target_badge.get("requisito_valor", 1)
                if shared_new_progress >= req_val:
                    await db.user_badges.insert_one({
                        "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
                        "user_id": user_id, "badge_id": target_id,
                        "earned_at": now_iso, "validated_by": admin["user_id"]
                    })
                    await db.notifications.insert_one({
                        "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                        "user_id": user_id, "tipo": "badge",
                        "mensaje": f"¡Has completado el badge '{target_badge['nombre']}'!",
                        "leido": False, "created_at": now_iso
                    })
                    earned_any.append(target_badge["nombre"])

        if categoria_id:
            await record_badge_validation(user_id, badge_id, categoria_id, admin["user_id"])

        badge_earned = badge["nombre"] in earned_any
        return {
            "badge_earned": badge_earned,
            "current_progress": shared_new_progress,
            "required": badge.get("requisito_valor", 1),
            "family_earned": earned_any if earned_any else None
        }

    # For progresivo: individual increment + family cascade on completion
    progress = await db.badge_progress.find_one({"user_id": user_id, "badge_id": badge_id}, {"_id": 0})
    if progress:
        new_progress = progress["current_progress"] + increment
        await db.badge_progress.update_one(
            {"user_id": user_id, "badge_id": badge_id},
            {"$set": {"current_progress": new_progress, "updated_at": now_iso}}
        )
    else:
        new_progress = increment
        await db.badge_progress.insert_one({
            "progress_id": f"prog_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "badge_id": badge_id,
            "current_progress": new_progress,
            "created_at": now_iso, "updated_at": now_iso
        })

    if categoria_id:
        await record_badge_validation(user_id, badge_id, categoria_id, admin["user_id"])

    badge_earned = False
    auto_earned = []
    required = badge.get("requisito_valor", 1)
    if new_progress >= required:
        await db.user_badges.insert_one({
            "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "badge_id": badge_id,
            "earned_at": now_iso, "validated_by": admin["user_id"]
        })
        await db.notifications.insert_one({
            "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
            "user_id": user_id, "tipo": "badge",
            "mensaje": f"¡Has completado el badge '{badge['nombre']}'!",
            "leido": False, "created_at": now_iso
        })
        badge_earned = True

        # Cascade: auto-award lower-difficulty progresivo badges in same family
        familia_id = badge.get("familia_id")
        badge_dif = int(badge.get("dificultad", "1"))
        if familia_id and badge_dif > 1:
            siblings = await db.badges.find(
                {"familia_id": familia_id, "activo": True, "requisito_tipo": "progresivo"},
                {"_id": 0}
            ).to_list(100)
            for sib in siblings:
                sib_dif = int(sib.get("dificultad", "1"))
                if sib_dif >= badge_dif:
                    continue  # skip same or higher difficulty
                sib_id = sib["badge_id"]
                already = await db.user_badges.find_one(
                    {"user_id": user_id, "badge_id": sib_id}, {"_id": 0}
                )
                if already:
                    continue
                await db.user_badges.insert_one({
                    "user_badge_id": f"ub_{uuid.uuid4().hex[:12]}",
                    "user_id": user_id, "badge_id": sib_id,
                    "earned_at": now_iso, "validated_by": admin["user_id"]
                })
                await db.notifications.insert_one({
                    "notification_id": f"notif_{uuid.uuid4().hex[:12]}",
                    "user_id": user_id, "tipo": "badge",
                    "mensaje": f"¡Badge '{sib['nombre']}' otorgado automaticamente!",
                    "leido": False, "created_at": now_iso
                })
                auto_earned.append(sib["nombre"])

    return {
        "badge_earned": badge_earned,
        "current_progress": new_progress,
        "required": required,
        "auto_earned": auto_earned if auto_earned else None
    }

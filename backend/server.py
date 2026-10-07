from fastapi import FastAPI, APIRouter, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from pathlib import Path
import os
import uuid
import logging
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timezone, timedelta

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from database import db, client
from services.auth_service import hash_password, generate_socio_number
from services.email_service import (
    send_brevo_email, build_weekly_summary_email, _extract_solid_color
)

# Import all routers
from routes.auth import auth_router
from routes.users import users_router
from routes.checkins import checkins_router
from routes.levels import levels_router
from routes.badges import badges_router
from routes.config import config_router
from routes.notifications import notifications_router
from routes.stats import stats_router
from routes.sucursales import sucursales_router
from routes.wallet import wallet_router

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create the main app
app = FastAPI(title="The Balance Nation Loyalty App")

# Mount static files
static_dir = ROOT_DIR / 'static'
if static_dir.exists():
    app.mount("/api/static", StaticFiles(directory=str(static_dir)), name="static")

# Create main API router
api_router = APIRouter(prefix="/api")


# ==================== MAIN ROUTES ====================

@api_router.get("/")
async def root():
    return {"message": "The Balance Nation Loyalty API", "version": "1.0.0"}

@api_router.get("/health")
async def health():
    return {"status": "healthy"}

@api_router.get("/qr/user/{user_id}")
async def get_user_qr_data(user_id: str, request: Request):
    from services.auth_service import get_current_user
    current_user = await get_current_user(request)
    if current_user["role"] == "alumno" and current_user["user_id"] != user_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Acceso denegado")
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "password_hash": 0})
    if not user:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {
        "qr_data": user["user_id"],
        "display_id": user["numero_socio"],
        "user_name": f"{user['nombre']} {user['apellido']}"
    }


# ==================== INIT DEFAULT DATA ====================

@app.on_event("startup")
async def startup_event():
    # Create default levels if none exist
    levels_count = await db.levels.count_documents({})
    if levels_count == 0:
        default_levels = [
            {
                "level_id": "lvl_bronze",
                "nombre": "Bronce",
                "color_bg": "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)",
                "color_text": "#5C4D3C",
                "color_border": "#C7B299",
                "min_checkins": 0,
                "orden": 1,
                "checkins_requeridos": 2,
                "descripcion_tarjeta": "¡Bienvenido a The Balance Nation! Acumula visitas para subir de nivel."
            },
            {
                "level_id": "lvl_silver",
                "nombre": "Plata",
                "color_bg": "linear-gradient(135deg, #F5F5F7 0%, #E2E2E5 100%)",
                "color_text": "#4A4A4F",
                "color_border": "#D1D1D6",
                "min_checkins": 10,
                "orden": 2,
                "checkins_requeridos": 4,
                "descripcion_tarjeta": "Miembro Plata de The Balance Nation. Tu dedicación te ha llevado lejos."
            },
            {
                "level_id": "lvl_gold",
                "nombre": "Oro",
                "color_bg": "linear-gradient(135deg, #FDFBF7 0%, #F2E8C9 100%)",
                "color_text": "#85754E",
                "color_border": "#E6D5A9",
                "min_checkins": 25,
                "orden": 3,
                "checkins_requeridos": 6,
                "descripcion_tarjeta": "Miembro Oro de The Balance Nation. Eres parte de nuestra élite."
            }
        ]
        await db.levels.insert_many(default_levels)
        logger.info("Default levels created")
    
    # Create default badges if none exist
    badges_count = await db.badges.count_documents({})
    if badges_count == 0:
        default_badges = [
            {
                "badge_id": "badge_first_step",
                "nombre": "Primer Paso",
                "descripcion": "Completaste tu primer check-in",
                "icono": "Footprints",
                "requisito_tipo": "checkins",
                "requisito_valor": 1,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_committed",
                "nombre": "Comprometido",
                "descripcion": "5 check-ins completados",
                "icono": "Target",
                "requisito_tipo": "checkins",
                "requisito_valor": 5,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_regular",
                "nombre": "Alumno Regular",
                "descripcion": "10 check-ins completados",
                "icono": "Star",
                "requisito_tipo": "checkins",
                "requisito_valor": 10,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_silver_member",
                "nombre": "Miembro Plata",
                "descripcion": "Alcanzaste el nivel Plata",
                "icono": "Medal",
                "requisito_tipo": "nivel",
                "requisito_valor": 2,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "badge_id": "badge_gold_member",
                "nombre": "Miembro Oro",
                "descripcion": "Alcanzaste el nivel Oro",
                "icono": "Trophy",
                "requisito_tipo": "nivel",
                "requisito_valor": 3,
                "activo": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        ]
        await db.badges.insert_many(default_badges)
        logger.info("Default badges created")
    
    # Migrate old roles to new role system
    await db.users.update_many({"role": "admin"}, {"$set": {"role": "superadmin"}})
    await db.users.update_many({"role": {"$in": ["gerencia", "recepcion"]}}, {"$set": {"role": "staff"}})
    
    # Create superadmin user if none exists
    admin_count = await db.users.count_documents({"role": "superadmin"})
    if admin_count == 0:
        admin_user = {
            "user_id": f"user_{uuid.uuid4().hex[:12]}",
            "nombre": "Admin",
            "apellido": "Studio",
            "numero_socio": "PIL-ADMIN001",
            "email": "admin@pilates.studio",
            "telefono": "",
            "password_hash": hash_password("admin123"),
            "role": "superadmin",
            "nivel_actual": 3,
            "total_checkins": 0,
            "checkins_periodo": 0,
            "periodo_inicio": datetime.now(timezone.utc).isoformat(),
            "picture": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(admin_user)
        logger.info("Admin user created: admin@pilates.studio / admin123")



# Include all routers
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(checkins_router)
api_router.include_router(levels_router)
api_router.include_router(badges_router)
api_router.include_router(config_router)
api_router.include_router(notifications_router)
api_router.include_router(stats_router)
api_router.include_router(sucursales_router)
api_router.include_router(wallet_router)

app.include_router(api_router)

# Read CORS origins from environment variable
cors_origins_str = os.environ.get('CORS_ORIGINS', '*')
if cors_origins_str == '*':
    cors_origins = ['*']
else:
    cors_origins = [origin.strip() for origin in cors_origins_str.split(',')]

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()


# ==================== WEEKLY SUMMARY CRON JOB ====================

async def send_weekly_summary():
    """Send weekly summary email to all alumnos every Monday."""
    logger.info("Starting weekly summary email job...")
    try:
        alumnos = await db.users.find({"role": "alumno"}, {"_id": 0}).to_list(10000)
        if not alumnos:
            logger.info("No alumnos found for weekly summary")
            return

        config = await db.app_config.find_one({}, {"_id": 0})
        retention_days = config.get("retention_period_days", 30) if config else 30

        levels = await db.levels.find({}, {"_id": 0}).sort("orden", 1).to_list(100)
        level_by_orden = {l["orden"]: l for l in levels}

        now = datetime.now(timezone.utc)
        week_ago = (now - timedelta(days=7)).isoformat()

        sent = 0
        for alumno in alumnos:
            user_id = alumno["user_id"]
            email = alumno.get("email", "")
            nombre = alumno.get("nombre", "")
            if not email:
                continue

            # Check-ins this week
            checkins_semana = await db.checkins.count_documents({
                "user_id": user_id,
                "created_at": {"$gte": week_ago}
            })

            checkins_periodo = alumno.get("checkins_periodo", 0)
            nivel_nombre = level_by_orden.get(alumno.get("nivel_actual", 1), {}).get("nombre", "Sin nivel")

            # Days remaining in cycle
            periodo_inicio_str = alumno.get("periodo_inicio")
            if periodo_inicio_str:
                try:
                    periodo_inicio = datetime.fromisoformat(periodo_inicio_str.replace('Z', '+00:00'))
                    if periodo_inicio.tzinfo is None:
                        periodo_inicio = periodo_inicio.replace(tzinfo=timezone.utc)
                except Exception:
                    periodo_inicio = now
            else:
                periodo_inicio = now
            days_in_cycle = (now - periodo_inicio).days
            dias_restantes = max(0, retention_days - days_in_cycle)

            # Recent badges (last 7 days)
            recent_badges = await db.user_badges.find({
                "user_id": user_id,
                "earned_at": {"$gte": week_ago}
            }, {"_id": 0}).to_list(100)
            badges_recientes = []
            for ub in recent_badges:
                badge = await db.badges.find_one({"badge_id": ub["badge_id"]}, {"_id": 0})
                if badge:
                    badges_recientes.append(badge["nombre"])

            try:
                user_level_info = level_by_orden.get(alumno.get("nivel_actual", 1), {})
                lv_bg = _extract_solid_color(user_level_info.get("color_bg"))
                lv_text = user_level_info.get("color_text", "#ffffff")
                subj, html = build_weekly_summary_email(
                    nombre, checkins_semana, checkins_periodo,
                    nivel_nombre, dias_restantes, badges_recientes,
                    lv_bg, lv_text
                )
                send_brevo_email(email, nombre, subj, html)
                sent += 1
            except Exception as e:
                logger.error(f"Failed to send weekly summary to {email}: {e}")

        logger.info(f"Weekly summary sent to {sent}/{len(alumnos)} alumnos")
    except Exception as e:
        logger.error(f"Weekly summary job error: {e}")

# APScheduler setup
scheduler = AsyncIOScheduler()
scheduler.add_job(send_weekly_summary, 'cron', day_of_week='mon', hour=9, minute=0, timezone='America/Mexico_City')

@app.on_event("startup")
async def start_scheduler():
    scheduler.start()
    logger.info("APScheduler started - weekly summary every Monday at 9:00 AM (Mexico City)")


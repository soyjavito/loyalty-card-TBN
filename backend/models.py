from pydantic import BaseModel, EmailStr
from typing import List, Optional


class UserCreate(BaseModel):
    nombre: str
    apellido: str
    email: EmailStr
    telefono: Optional[str] = None
    password: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    user_id: str
    nombre: str
    apellido: str
    numero_socio: str
    email: str
    telefono: str
    role: str
    nivel_actual: int
    total_checkins: int
    checkins_periodo: int
    picture: Optional[str] = None
    created_at: str


class CheckInCreate(BaseModel):
    user_id: str


class CheckInResponse(BaseModel):
    checkin_id: str
    user_id: str
    validated: bool
    validated_by: Optional[str] = None
    created_at: str
    validated_at: Optional[str] = None


class LevelCreate(BaseModel):
    nombre: str
    color_bg: str
    color_text: str
    color_border: str
    min_checkins: int
    orden: int
    checkins_requeridos: int = 4
    descripcion_tarjeta: str = ""
    beneficios: str = ""


class LevelResponse(BaseModel):
    level_id: str
    nombre: str
    color_bg: str
    color_text: str
    color_border: str
    min_checkins: int
    orden: int
    checkins_requeridos: Optional[int] = 4
    descripcion_tarjeta: Optional[str] = ""
    beneficios: Optional[str] = ""


class BadgeCreate(BaseModel):
    nombre: str
    descripcion: str
    condicion: str = ""
    categoria_id: Optional[str] = None
    familia_id: Optional[str] = None
    icono: str
    icono_tipo: str = "lucide"
    requisito_tipo: str
    requisito_valor: int = 0
    dificultad: str = "1"
    orden_familia: int = 0
    activo: bool = True


class BadgeResponse(BaseModel):
    badge_id: str
    nombre: str
    descripcion: str
    condicion: str = ""
    categoria_id: Optional[str] = None
    familia_id: Optional[str] = None
    icono: str
    icono_tipo: str = "lucide"
    requisito_tipo: str
    requisito_valor: int = 0
    dificultad: str = "1"
    orden_familia: int = 0
    activo: bool
    created_at: str


class SucursalCreate(BaseModel):
    nombre: str
    direccion: str
    activa: bool = True


class SucursalResponse(BaseModel):
    sucursal_id: str
    nombre: str
    direccion: str
    activa: bool
    created_at: str


class StaffCreate(BaseModel):
    nombre: str
    apellido: str
    email: EmailStr
    telefono: str
    password: str
    role: str = "staff"
    sucursal_id: Optional[str] = None
    permisos: List[str] = []


class UserBadgeResponse(BaseModel):
    user_badge_id: str
    user_id: str
    badge_id: str
    badge_nombre: str
    badge_icono: str
    earned_at: str
    validated_by: Optional[str] = None


class ConfigUpdate(BaseModel):
    retention_period_days: Optional[int] = None
    checkins_required_retention: Optional[int] = None
    card_description: Optional[str] = None
    terminos_condiciones: Optional[str] = None


class ConfigResponse(BaseModel):
    config_id: str
    retention_period_days: int
    checkins_required_retention: int
    card_description: str
    terminos_condiciones: str = ""


class NotificationResponse(BaseModel):
    notification_id: str
    user_id: str
    tipo: str
    mensaje: str
    leido: bool
    created_at: str

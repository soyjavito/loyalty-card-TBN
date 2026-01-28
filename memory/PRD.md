# The Balance Nation - Loyalty App PRD

## Problem Statement
App de fidelización para estudio de pilates y fitness con 2 módulos:
- Tarjeta de fidelización con niveles
- Sistema de badges/logros tipo Duolingo

## Sistema de Ciclos y Niveles (Automático)

### Lógica de Ciclos Individuales
Cada alumno tiene su propio **ciclo de evaluación** que:
- **Inicia**: En la fecha de alta del usuario
- **Duración**: Configurable (por defecto 30 días)
- **Reinicio**: Automático al finalizar el período

### Comportamiento de Niveles
1. **Subir de nivel (inmediato)**: Si `checkins_periodo >= min_checkins` del siguiente nivel, sube inmediatamente
2. **Mantener nivel**: Si al finalizar el período `checkins_periodo >= checkins_requeridos`, mantiene nivel
3. **Degradar (automático)**: Si al finalizar el período `checkins_periodo < checkins_requeridos`, baja de nivel

### Campos del Usuario
- `periodo_inicio`: Fecha de inicio del ciclo actual
- `checkins_periodo`: Check-ins acumulados en el ciclo actual
- `nivel_actual`: Nivel de membresía actual

## What's Been Implemented (Jan 28, 2026)

### Backend (FastAPI + MongoDB)
- ✅ Auth con JWT + Google OAuth
- ✅ **Sistema automático de ciclos y niveles**:
  - `check_user_cycle_and_level()` - Verifica y actualiza ciclo/nivel
  - `process_checkin_level_update()` - Subida inmediata de nivel
  - Se ejecuta en `/auth/me` y antes de cada check-in
- ✅ GET /api/auth/me devuelve `cycle_info` para alumnos
- ✅ Check-ins manuales y por QR
- ✅ Badges CRUD con validación manual
- ✅ Notificaciones automáticas (subida/bajada de nivel, fin de ciclo)

### Frontend (React + Tailwind + Shadcn)
- ✅ Login con JWT y Google OAuth
- ✅ Dashboard con tarjeta flip 3D
- ✅ Panel de admin (sin botón de degradación manual)
- ✅ Escáner QR para check-ins
- ✅ Validación manual de badges

## API Endpoints
- `/api/auth/me` - GET (incluye cycle_info para alumnos)
- `/api/checkins/` - POST (verifica ciclo, incrementa checkins_periodo)
- `/api/checkins/qr` - POST (incluye cycle_info en respuesta)
- `/api/levels/` - CRUD
- `/api/badges/` - CRUD
- `/api/badges/award` - POST

## Admin Credentials (Dev)
- Email: admin@pilates.studio
- Password: admin123

## Próximos Pasos
Pruebas y modificaciones de la versión de alumno (dashboard, visualización de ciclo, etc.)

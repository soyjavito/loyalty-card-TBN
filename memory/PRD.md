# The Balance Nation - Loyalty App PRD

## Problem Statement
App de fidelización para estudio de pilates y fitness con 2 módulos:
- Tarjeta de fidelización con niveles
- Sistema de badges/logros tipo Duolingo

## User Personas
1. **Alumnos**: Usuarios que acumulan visitas y desbloquean logros
2. **Staff Admin** (recepción/gerencia): Validan check-ins, gestionan usuarios y configuración

## Core Requirements (Static)
- Autenticación: JWT + Google OAuth
- Tarjeta de fidelización con flip 3D animado
- Sistema de niveles configurables (Bronce, Plata, Oro por defecto)
- Check-ins validados por admin
- Badges automáticos y manuales
- Panel de administración completo
- Tema claro, diseño minimalista blanco/negro

## What's Been Implemented (Jan 23, 2026)

### Backend (FastAPI + MongoDB)
- ✅ Auth endpoints (register, login, logout, session, me)
- ✅ Users CRUD con roles (alumno, recepcion, gerencia, admin)
- ✅ GET /api/users/ enriquecido con `badges_count` y `nivel_nombre`
- ✅ Check-ins con validación
- ✅ Levels CRUD con reordenamiento automático al eliminar
- ✅ Badges CRUD con tipos personalizados
- ✅ POST /api/badges/award para validación manual de badges
- ✅ Notifications in-app
- ✅ Admin dashboard statistics endpoint
- ✅ Default data seeding (niveles, badges, admin user)

### Frontend (React + Tailwind + Shadcn)
- ✅ Login page con JWT y Google OAuth
- ✅ Dashboard con tarjeta flip 3D (framer-motion)
- ✅ Dashboard de admin con estadísticas
- ✅ Badges page con progreso
- ✅ Profile page editable
- ✅ Admin: Usuarios, Check-ins, Niveles, Badges, Config
- ✅ **NUEVO**: Página "Validar Badges" para asignar badges manualmente
- ✅ Tabla de Alumnos con columna Badges (conteo) y Nivel (nombre)
- ✅ Scroll en todos los popups (max-h-[90vh] overflow-y-auto)
- ✅ Navbar con notificaciones y nuevo menú "Validar Badges"

### Bug Fixes Applied (Jan 23, 2026)
- ✅ Trailing slash en todas las URLs de fetch para PUT/DELETE
- ✅ CORS con orígenes específicos (no wildcard con credentials)
- ✅ Campo `icono_tipo` con valor por defecto en badges
- ✅ ObjectId serialization en POST /api/badges/award
- ✅ Reordenamiento automático de niveles al eliminar

## Known Issues
- Mixed content warning en preview environment (problema del entorno)

## Prioritized Backlog

### P0 (Next)
- [ ] Lógica de degradación de nivel (degradar si no cumple check-ins en período)

### P1
- [ ] Email notifications con Sendinblue/Resend
- [ ] Descarga de tarjeta a Apple/Google Wallet
- [ ] Check-in por escaneo de QR

### P2
- [ ] Roles Superadmin/Staff con permisos diferenciados
- [ ] Dashboard analytics avanzado para admin
- [ ] PWA para instalación en móvil

### P3
- [ ] Días consecutivos tracking para badges
- [ ] Export de datos a CSV
- [ ] Multi-idioma (inglés)

## Tech Stack
- Backend: FastAPI + Motor (MongoDB async)
- Frontend: React 19 + Tailwind + Shadcn/UI + Framer Motion
- Auth: JWT + Emergent Google OAuth
- Database: MongoDB

## API Endpoints
- `/api/auth/login` - POST
- `/api/users/` - GET (con badges_count y nivel_nombre), POST
- `/api/users/{user_id}/` - PUT, DELETE
- `/api/levels/` - GET, POST
- `/api/levels/{level_id}/` - PUT, DELETE (con reordenamiento)
- `/api/badges/` - GET, POST
- `/api/badges/{badge_id}/` - PUT, DELETE
- `/api/badges/award` - POST (validación manual)
- `/api/checkins/` - GET, POST
- `/api/stats/dashboard` - GET

## Admin Credentials (Dev)
- Email: admin@pilates.studio
- Password: admin123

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
- Badges automáticos por cumplir retos
- Panel de administración completo
- Tema claro, diseño minimalista blanco/negro

## What's Been Implemented (Jan 23, 2026)

### Backend (FastAPI + MongoDB)
- ✅ Auth endpoints (register, login, logout, session, me)
- ✅ Users CRUD con roles (alumno, recepcion, gerencia, admin)
- ✅ Check-ins con validación
- ✅ Levels configurables con colores - CRUD con trailing slash
- ✅ Badges con requisitos automáticos - CRUD con trailing slash
- ✅ Notifications in-app
- ✅ Config general (retención nivel, descripción tarjeta)
- ✅ Default data seeding (niveles, badges, admin user)
- ✅ Admin dashboard statistics endpoint

### Frontend (React + Tailwind + Shadcn)
- ✅ Login page con JWT y Google OAuth
- ✅ Dashboard con tarjeta flip 3D (framer-motion)
- ✅ Dashboard de admin con estadísticas
- ✅ Badges page con progreso
- ✅ Profile page editable
- ✅ Admin: Usuarios, Check-ins, Niveles, Badges, Config
- ✅ Navbar con notificaciones
- ✅ Diseño minimalista con tipografía Syne/DM Sans
- ✅ Scroll en popup de edición de niveles

### Bug Fixes Applied (Jan 23, 2026)
- ✅ Trailing slash fix en todas las URLs de fetch para PUT/DELETE
- ✅ CORS configuración con orígenes específicos (no wildcard)
- ✅ icono_tipo field con valor por defecto en badges

## Known Issues
- Mixed content warning en preview environment (script externo intercepta fetch) - Problema del entorno, no del código

## Prioritized Backlog

### P0 (Next)
- [ ] Implementar validación manual de Badges (admin asigna badge a alumno)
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

## API Endpoints (require trailing slash)
- `/api/auth/login` - POST (sin trailing slash)
- `/api/users/` - GET, POST
- `/api/users/{user_id}/` - PUT, DELETE
- `/api/levels/` - GET, POST
- `/api/levels/{level_id}/` - PUT, DELETE
- `/api/badges/` - GET, POST
- `/api/badges/{badge_id}/` - PUT, DELETE
- `/api/checkins/` - GET, POST
- `/api/stats/dashboard` - GET

## Admin Credentials (Dev)
- Email: admin@pilates.studio
- Password: admin123

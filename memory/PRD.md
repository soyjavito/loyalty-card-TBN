# Pilates Studio Loyalty App - PRD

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

## What's Been Implemented (Jan 20, 2026)
### Backend (FastAPI + MongoDB)
- ✅ Auth endpoints (register, login, logout, session, me)
- ✅ Users CRUD con roles (alumno, recepcion, gerencia, admin)
- ✅ Check-ins con validación
- ✅ Levels configurables con colores
- ✅ Badges con requisitos automáticos
- ✅ Notifications in-app
- ✅ Config general (retención nivel, descripción tarjeta)
- ✅ Default data seeding (niveles, badges, admin user)

### Frontend (React + Tailwind + Shadcn)
- ✅ Login page con JWT y Google OAuth
- ✅ Dashboard con tarjeta flip 3D (framer-motion)
- ✅ Badges page con progreso
- ✅ Profile page editable
- ✅ Admin: Usuarios, Check-ins, Niveles, Badges, Config
- ✅ Navbar con notificaciones
- ✅ Diseño minimalista con tipografía Syne/DM Sans

## Known Issues
- Mixed content warning en preview environment (script externo intercepta fetch)
- La funcionalidad API directa funciona correctamente

## Prioritized Backlog
### P0 (Next)
- [ ] Email notifications con Resend
- [ ] Descarga real de tarjeta a Apple/Google Wallet
- [ ] Lógica de retención de nivel (degradar si no cumple check-ins en periodo)

### P1
- [ ] Días consecutivos tracking para badges
- [ ] Dashboard analytics para admin
- [ ] QR code funcional para escaneo en recepción

### P2
- [ ] PWA para instalación en móvil
- [ ] Export de datos a CSV
- [ ] Multi-idioma (inglés)

## Tech Stack
- Backend: FastAPI + Motor (MongoDB async)
- Frontend: React 19 + Tailwind + Shadcn/UI + Framer Motion
- Auth: JWT + Emergent Google OAuth
- Database: MongoDB

## Admin Credentials (Dev)
- Email: admin@pilates.studio
- Password: admin123

# The Balance Nation - Loyalty App PRD

## Problem Statement
App de fidelización para estudio de pilates y fitness con 2 módulos:
- Tarjeta de fidelización con niveles
- Sistema de badges/logros tipo Duolingo

## What's Been Implemented (Jan 23, 2026)

### Backend (FastAPI + MongoDB)
- ✅ Auth endpoints (register, login, logout, session, me)
- ✅ Users CRUD con roles (alumno, recepcion, gerencia, admin)
- ✅ GET /api/users/ enriquecido con `badges_count` y `nivel_nombre`
- ✅ Check-ins con validación manual y **por QR**
- ✅ Levels CRUD con reordenamiento automático al eliminar
- ✅ Badges CRUD con tipos personalizados
- ✅ POST /api/badges/award para validación manual de badges
- ✅ **Degradación automática de nivel**:
  - GET /api/config/degradation-preview - Vista previa de alumnos en riesgo
  - POST /api/config/check-degradation - Aplicar degradación
- ✅ **Check-in por QR**:
  - POST /api/checkins/qr - Check-in escaneando código QR
  - GET /api/qr/user/{user_id} - Obtener datos QR de usuario
- ✅ Notifications in-app
- ✅ Admin dashboard statistics endpoint

### Frontend (React + Tailwind + Shadcn)
- ✅ Login page con JWT y Google OAuth
- ✅ Dashboard con tarjeta flip 3D (framer-motion)
- ✅ Dashboard de admin con estadísticas
- ✅ Badges page con progreso
- ✅ Profile page editable
- ✅ Admin: Usuarios, Check-ins, Niveles, Badges, Config
- ✅ Página "Validar Badges" para asignar badges manualmente
- ✅ **Página "QR" para check-in por escaneo** (/admin/qr-checkin)
- ✅ **Página "Niveles" para degradación** (/admin/degradation)
- ✅ Tabla de Alumnos con columna Badges y Nivel nombre
- ✅ Scroll en todos los popups
- ✅ Navbar con QR y Niveles buttons

### Libraries Added
- qrcode.react - Generación de códigos QR
- @zxing/browser, @zxing/library - Escaneo de códigos QR

## Prioritized Backlog

### P1 (Pendientes)
- [ ] Email notifications con Sendinblue/Resend
- [ ] Descarga de tarjeta a Apple/Google Wallet

### P2
- [ ] Roles Superadmin/Staff con permisos diferenciados
- [ ] Dashboard analytics avanzado
- [ ] PWA para instalación en móvil

## API Endpoints
- `/api/auth/login` - POST
- `/api/users/` - GET, POST
- `/api/users/{user_id}/` - PUT, DELETE
- `/api/levels/` - GET, POST
- `/api/levels/{level_id}/` - PUT, DELETE (con reordenamiento)
- `/api/badges/` - GET, POST
- `/api/badges/{badge_id}/` - PUT, DELETE
- `/api/badges/award` - POST (validación manual)
- `/api/checkins/` - GET, POST
- `/api/checkins/qr` - POST (check-in por QR)
- `/api/qr/user/{user_id}` - GET (datos QR)
- `/api/config/degradation-preview` - GET
- `/api/config/check-degradation` - POST
- `/api/stats/dashboard` - GET

## Admin Credentials (Dev)
- Email: admin@pilates.studio
- Password: admin123

## Próximos Pasos
Pruebas y modificaciones de la versión de alumno (según indicado por el usuario)

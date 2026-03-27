# The Balance Nation - Loyalty App PRD

## Problem Statement
App de fidelización para estudio de pilates y fitness con 2 módulos:
- Tarjeta de fidelización con niveles automáticos
- Sistema de badges/logros configurables

## What's Been Implemented

### Autenticación y Roles
- JWT + Google OAuth
- **Superadmin**: Acceso total (config, niveles, badges, staff, analytics, check-ins)
- **Staff**: Check-ins, validar badges, dar de alta alumnos
- Staff creado exclusivamente por superadmin
- Migración automática de roles legacy (admin→superadmin, gerencia/recepcion→staff)

### Sistema de Ciclos y Niveles (Automático)
- Ciclo de evaluación individual por alumno (configurable, default 30 días)
- Subida de nivel inmediata al alcanzar check-ins requeridos
- Degradación automática al finalizar ciclo sin check-ins suficientes
- Máximo 1 check-in por día por usuario (manual o QR)

### Backend (FastAPI + MongoDB)
- Auth JWT + Google OAuth con roles superadmin/staff/alumno
- Staff CRUD (POST/GET/DELETE /api/users/staff) - superadmin only
- Check-ins manuales y QR con límite diario
- Badges CRUD con tipo "acciones acumuladas" + validación manual
- Notificaciones en-app + polling
- **Brevo Email**: Bienvenida, Subida nivel, Degradación, Resumen semanal (lunes 9AM CDMX)
- **Google Wallet**: Crear/actualizar tarjeta loyalty, auto-update en check-ins
- **Analytics**: Tendencia check-ins, distribución niveles, retención, top alumnos, badge stats
- APScheduler para cron job semanal

### Frontend
- **PWA** instalable con manifest.json + service worker
- Dashboard Admin con KPIs, gráficas, accesos rápidos
- Dashboard Alumno con tarjeta loyalty, QR, progreso, notificaciones real-time
- **Analytics** (superadmin): Gráficas recharts (tendencia, día semana, pie chart niveles, top 10)
- **Gestión Staff** (superadmin): Crear, listar, eliminar staff
- Config page con enlaces a Staff, Analytics, Badges, Niveles, Alumnos
- Escáner QR con @zxing/browser
- Overlays de confirmación/error con sonido
- Tipografías Kinetika Bold/Book, Garet

## API Endpoints
- `/api/auth/register` - POST (envía email bienvenida)
- `/api/auth/login` - POST
- `/api/auth/me` - GET
- `/api/users/staff` - POST/GET (superadmin)
- `/api/users/staff/{user_id}` - DELETE (superadmin)
- `/api/checkins/` - POST (1/día, actualiza wallet)
- `/api/checkins/qr` - POST (QR, 1/día, actualiza wallet)
- `/api/levels/` - CRUD (superadmin)
- `/api/badges/` - CRUD (superadmin)
- `/api/badges/award` - POST (superadmin + staff)
- `/api/badges/add-progress` - POST (superadmin + staff)
- `/api/stats/analytics` - GET (superadmin)
- `/api/stats/recalculate-levels` - POST (superadmin)
- `/api/stats/test-email` - POST (superadmin)
- `/api/stats/send-weekly-summary` - POST (superadmin)
- `/api/wallet/google/link` - GET (alumno)
- `/api/wallet/google/update` - POST (alumno)
- `/api/config/` - GET/PUT (superadmin)

## Credenciales
- **Superadmin**: admin@pilates.studio / admin123
- **Staff**: staff@test.com / staff123
- **Alumno**: testalumno@test.com / test123

## 3rd Party Integrations
- **Brevo**: Email transaccional
- **Google Wallet API**: Tarjeta digital loyalty
- **@zxing/browser**: Escáner QR
- **APScheduler**: Cron jobs
- **Recharts**: Gráficas analytics

## Backlog
- [ ] Mejorar diseño de emails de Brevo
- [ ] Estructura multi-vendor para vender a otros estudios
- [ ] Sistema de referidos
- [ ] Refactoring backend (server.py +2800 líneas → dividir en routers/models/services)

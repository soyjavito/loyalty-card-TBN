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
1. **Subir de nivel (inmediato)**: Si `checkins_periodo >= min_checkins` del siguiente nivel
2. **Mantener nivel**: Si al finalizar período cumple `checkins_requeridos`
3. **Degradar (automático)**: Si no cumple al finalizar período

### Restricción de Check-ins
- **Máximo 1 check-in por día** por usuario (manual o QR)

### Al Eliminar un Nivel
- Se recalcula el nivel de TODOS los alumnos basándose en sus `checkins_periodo`
- Los niveles restantes se reordenan consecutivamente

## What's Been Implemented

### Backend (FastAPI + MongoDB)
- Auth con JWT + Google OAuth
- Sistema automático de ciclos y niveles
- Check-ins manuales y por QR (con etiqueta "Validado Manual" / "Validado QR")
- Límite de 1 check-in por día por usuario
- Endpoint POST /api/stats/recalculate-levels para recalcular niveles
- Badges CRUD con validación manual
- DELETE /api/levels/ recalcula niveles de todos los alumnos
- Notificaciones automáticas en-app
- Endpoint GET /api/notifications/last-checkin para confirmación en tiempo real
- **Notificaciones por email con Brevo** (4 disparadores):
  - Bienvenida al registrarse
  - Subida de nivel
  - Degradación de nivel (al finalizar ciclo)
  - Resumen semanal automático cada lunes 9:00 AM (México) via APScheduler
- **Endpoints admin para emails:**
  - POST /api/stats/test-email (enviar email de prueba)
  - POST /api/stats/send-weekly-summary (disparar resumen semanal manualmente)
- **Google Wallet Integration:**
  - GET /api/wallet/google/link (generar enlace JWT para agregar tarjeta)
  - POST /api/wallet/google/update (actualizar tarjeta en wallet)
  - Actualización automática del wallet pass en cada check-in

### Frontend - Versión Admin
- Dashboard con estadísticas
- Gestión de Alumnos con Fecha de Alta, Próximo Corte y botón Detalles
- Check-ins con estado "Validado Manual" / "Validado QR"
- Límite de 1 check-in por día con overlay de error en rojo
- Escáner QR para check-ins (60% viewport, tap-to-focus)
- Validación manual de Badges
- Tipo de badge "Acciones acumuladas" con registro manual de progreso
- Overlay de confirmación de check-in con sonido (Web Audio API)

### Frontend - Versión Alumno
- Tarjeta de fidelización con colores dinámicos, QR, visitas del período
- Dashboard con polling cada 3s para notificaciones en tiempo real
- Overlay verde de confirmación con sonido
- Página Mis Logros con grid de badges
- **Botón "Agregar a Google Wallet"** en tarjeta de fidelización

### Tipografías
- Kinetika Bold: Títulos
- Kinetika Book: Textos generales
- Garet: Textos especiales

## API Endpoints
- `/api/auth/me` - GET
- `/api/auth/register` - POST (envía email de bienvenida)
- `/api/checkins/` - POST (method: "manual", límite 1/día, actualiza wallet)
- `/api/checkins/qr` - POST (method: "qr", límite 1/día, actualiza wallet)
- `/api/notifications/last-checkin` - GET
- `/api/levels/{level_id}/` - DELETE
- `/api/badges/` - CRUD
- `/api/badges/award` - POST
- `/api/badges/add-progress` - POST
- `/api/badges/user/{user_id}` - GET
- `/api/badges/my-progress` - GET
- `/api/stats/recalculate-levels` - POST
- `/api/stats/test-email` - POST (admin)
- `/api/stats/send-weekly-summary` - POST (admin)
- `/api/wallet/google/link` - GET (alumno)
- `/api/wallet/google/update` - POST (alumno)

## Credenciales de Prueba
- **Admin**: admin@pilates.studio / admin123
- **Alumno**: testalumno@test.com / test123

## 3rd Party Integrations
- **Brevo (Sendinblue)**: Email transaccional (API Key configurado)
- **Google Wallet API**: Tarjeta de fidelización digital (Service Account configurado)
- **@zxing/browser**: Escáner QR
- **APScheduler**: Cron job para resumen semanal

## Backlog

### P1 (Pendientes)
- [ ] Habilitar Google Wallet Objects API en GCP para actualizaciones directas del pass
- [ ] Configurar logo correcto en Google Wallet pass class

### P2
- [ ] Roles Superadmin/Staff con permisos
- [ ] PWA para instalación en móvil
- [ ] Dashboard analytics avanzado
- [ ] Refactoring backend (server.py tiene +2700 líneas)

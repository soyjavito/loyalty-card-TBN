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

## What's Been Implemented

### Backend (FastAPI + MongoDB)
- Auth con JWT + Google OAuth
- Sistema automático de ciclos y niveles
- Check-ins manuales y por QR
- Límite de 1 check-in por día por usuario
- Badges CRUD con validación manual (tipo "acciones acumuladas")
- Notificaciones automáticas en-app
- Endpoint GET /api/notifications/last-checkin para confirmación en tiempo real
- **Notificaciones por email con Brevo** (4 disparadores):
  - Bienvenida al registrarse
  - Subida de nivel
  - Degradación de nivel (al finalizar ciclo)
  - Resumen semanal automático cada lunes 9:00 AM (México) via APScheduler
- **Endpoints admin para emails:**
  - POST /api/stats/test-email
  - POST /api/stats/send-weekly-summary
- **Google Wallet Integration:**
  - GET /api/wallet/google/link (generar enlace JWT para agregar tarjeta)
  - POST /api/wallet/google/update (actualizar tarjeta en wallet)
  - Actualización automática del wallet pass en cada check-in y cambio de nivel
  - Logo oficial de The Balance Nation configurado
  - Clase Loyalty creada con Issuer ID: 3388000000023091849

### Frontend - Versión Admin
- Dashboard con estadísticas
- Gestión de Alumnos con Fecha de Alta, Próximo Corte y botón Detalles
- Check-ins con estado "Validado Manual" / "Validado QR"
- Escáner QR para check-ins
- Validación manual de Badges
- Overlay de confirmación de check-in con sonido (Web Audio API)
- Overlay de error rojo para check-in duplicado

### Frontend - Versión Alumno
- Tarjeta de fidelización con colores dinámicos, QR, visitas del período
- Dashboard con polling cada 3s para notificaciones en tiempo real
- Overlay verde de confirmación con sonido
- Página Mis Logros con grid de badges
- **Botón "Agregar a Google Wallet"** funcional en tarjeta de fidelización

## Credenciales de Prueba
- **Admin**: admin@pilates.studio / admin123
- **Alumno**: testalumno@test.com / test123

## 3rd Party Integrations
- **Brevo (Sendinblue)**: Email transaccional (API Key configurado)
- **Google Wallet API**: Tarjeta de fidelización digital (Service Account + Issuer ID configurados)
- **@zxing/browser**: Escáner QR
- **APScheduler**: Cron job para resumen semanal

## Backlog

### P2
- [ ] Roles Superadmin/Staff con permisos
- [ ] PWA para instalación en móvil (manifest.json + service workers)
- [ ] Dashboard analytics avanzado
- [ ] Mejorar diseño de emails de Brevo
- [ ] Sistema de referidos (alumnos invitan amigos)
- [ ] Refactoring backend (server.py tiene +2800 líneas → dividir en routers/models/services)

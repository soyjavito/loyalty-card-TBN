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
- Staff CRUD completo (crear, editar, eliminar) — solo superadmin
- Email de bienvenida a staff vía Brevo con link a la plataforma

### Sistema de Ciclos y Niveles
- Ciclo individual por alumno (configurable, default 30 días)
- Subida/degradación automática de nivel
- Máximo 1 check-in por día

### Notificaciones Email (Brevo)
- Bienvenida al registrarse (alumno y staff)
- Subida de nivel
- Degradación de nivel (al finalizar ciclo)
- Resumen semanal automático (lunes 9AM CDMX vía APScheduler)

### Google Wallet
- Tarjeta loyalty digital con logo oficial TBN
- Actualización automática en cada check-in y cambio de nivel
- Botón "Agregar a Google Wallet" en dashboard alumno

### Analytics Dashboard (Superadmin)
- KPIs: Total alumnos, activos (30d), retención, nuevos
- Gráfica tendencia check-ins (30 días)
- Check-ins por día de la semana
- Distribución por nivel (pie chart)
- Top 10 alumnos
- Tasa de obtención de badges

### PWA
- manifest.json + service worker + iconos TBN
- Instalable como "TBN Rewards"

### Frontend UX
- Navbar con Analytics en menú principal (después de Validar Badges)
- Botón flotante QR centrado en vista móvil (staff/superadmin)
- Password visibility toggle en formulario staff
- Overlays de confirmación/error con sonido
- Tipografías Kinetika Bold/Book, Garet

## Credenciales
- **Superadmin**: admin@pilates.studio / admin123
- **Alumno**: testalumno@test.com / test123

## 3rd Party Integrations
- Brevo (email), Google Wallet API, @zxing/browser (QR), APScheduler, Recharts

## Backlog
- [ ] Mejorar diseño de plantillas de email Brevo
- [ ] Estructura multi-vendor para vender a otros estudios
- [ ] Sistema de referidos
- [ ] Refactoring backend (server.py +2900 líneas → dividir en routers/models/services)

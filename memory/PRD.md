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

## What's Been Implemented (Mar 21, 2026)

### Backend (FastAPI + MongoDB)
- ✅ Auth con JWT + Google OAuth
- ✅ Sistema automático de ciclos y niveles
- ✅ Check-ins manuales y por QR (con etiqueta "Validado Manual" / "Validado QR")
- ✅ **Límite de 1 check-in por día por usuario**
- ✅ **Endpoint POST /api/stats/recalculate-levels** para recalcular niveles de todos los alumnos
- ✅ Badges CRUD con validación manual
- ✅ DELETE /api/levels/ recalcula niveles de todos los alumnos
- ✅ Notificaciones automáticas
- ✅ Endpoint `GET /api/notifications/last-checkin` para confirmación en tiempo real al alumno
- ✅ Los check-ins crean notificación `checkin_validado` para display en tiempo real

### Frontend - Versión Admin
- ✅ Dashboard con estadísticas
- ✅ Gestión de Alumnos:
  - **Fecha de Alta** y **Próximo Corte** en tabla
  - **Botón "Detalles"** para ver info completa del alumno (check-ins, badges)
- ✅ Check-ins con estado "Validado Manual" / "Validado QR"
- ✅ **Límite de 1 check-in por día** con overlay de error en rojo
- ✅ Escáner QR para check-ins (60% viewport, tap-to-focus)
- ✅ Validación manual de Badges
- ✅ **Tipo de badge "Acciones acumuladas"** con registro manual de progreso
- ✅ Configuración de Niveles y Badges
- ✅ Overlay de confirmación de check-in con sonido (Web Audio API)

### Frontend - Versión Alumno
- ✅ **Tarjeta de fidelización**:
  - Colores dinámicos según nivel configurado
  - **Muestra visitas del período actual** (no total histórico)
  - "Días para el siguiente periodo: X" visible
  - QR real (usando qrcode.react)
  - Descripción configurable en el reverso
- ✅ **Dashboard**:
  - **"Visitas del Período"** grande + "Total histórico" pequeño abajo
  - Progreso al siguiente nivel (basado en visitas del período)
  - "Últimos Logros" - Muestra últimos 6 badges completados
  - **Polling cada 3s para notificaciones de check-in en tiempo real**
  - **Overlay verde de confirmación cuando admin valida check-in (con sonido)**
- ✅ **Página Mis Logros**:
  - Todos los badges en grid
  - Fondo **amarillo** para completados
  - Fondo **blanco** para pendientes
  - Popup con requisitos del logro
  - Fecha de obtención para completados
  - Barra de progreso para pendientes (incluye tipo "acciones acumuladas")

### Tipografías
- ✅ **Kinetika Bold**: Títulos (h1, h2, h3, etc.)
- ✅ **Kinetika Book**: Textos generales
- ✅ **Garet**: Textos especiales (clase `.font-garet`)

## API Endpoints
- `/api/auth/me` - GET (incluye cycle_info y nivel_info para alumnos)
- `/api/checkins/` - POST (method: "manual", límite 1/día)
- `/api/checkins/qr` - POST (method: "qr", límite 1/día)
- `/api/notifications/last-checkin` - GET (para polling de confirmación en tiempo real)
- `/api/levels/{level_id}/` - DELETE (recalcula niveles)
- `/api/badges/` - CRUD
- `/api/badges/award` - POST (validación manual)
- `/api/badges/add-progress` - POST (para badges tipo "acciones_acumuladas")
- `/api/badges/user/{user_id}` - GET
- `/api/badges/user/{user_id}/progress` - GET (progreso de acciones)
- `/api/badges/my-progress` - GET (progreso del alumno actual)
- `/api/stats/recalculate-levels` - POST (recalcular niveles de todos los alumnos)

## Credenciales de Prueba
- **Admin**: admin@pilates.studio / admin123
- **Alumno**: testalumno@test.com / test123

## Backlog

### P1 (Pendientes)
- [ ] Email notifications (Sendinblue/Resend)
- [ ] Descarga de tarjeta a Apple/Google Wallet

### P2
- [ ] Roles Superadmin/Staff con permisos
- [ ] PWA para instalación en móvil
- [ ] Dashboard analytics avanzado

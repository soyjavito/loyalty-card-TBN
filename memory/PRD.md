# The Balance Nation - PRD (Product Requirements Document)

## Problema Original
App de fidelización para estudio de pilates/fitness con dos módulos: Tarjeta de Fidelización y Badges de Logros.

## Usuarios
- **Superadmin:** Gestión total del sistema (niveles, badges, config, staff, analytics)
- **Staff:** Check-ins, validación de badges, gestión de alumnos
- **Alumno:** Ve su tarjeta, progreso, badges, descarga wallet

## Arquitectura
- **Frontend:** React + Tailwind CSS + Shadcn UI + Recharts
- **Backend:** FastAPI (monolito server.py ~3300 líneas) + JWT
- **DB:** MongoDB (motor async)
- **3rd Party:** Brevo (email), Google Wallet API, @zxing/browser (QR), APScheduler

## Funcionalidades Implementadas

### Core
- Autenticación JWT con roles superadmin/staff/alumno
- Dashboard admin con stats + Dashboard alumno con tarjeta de fidelización
- Sistema de niveles configurables con ciclos de evaluación individuales
- Check-ins manuales y por QR con restricción 1/día
- Confirmación de check-in en tiempo real (polling + overlay con sonido)

### Badges (REESTRUCTURADO - Dic 2025)
- Campos: nombre, descripción, condición, categoría, familia, dificultad (1-4), requisito_tipo, icono
- Tipos de requisito: checkins (auto), racha (auto/consecutivo), individual (manual directo), progresivo (manual +1), acumulativo (manual +N)
- Endpoint unificado POST /api/badges/validate para tipos manuales
- Restricción: máx. 1 validación por categoría por día por alumno
- CRUD de Categorías y Familias
- Vista alumno agrupada por Dificultad (default) o Categoría
- AdminBadgeValidation: solo muestra badges manuales

### Integraciones
- Brevo: emails de bienvenida, subida/bajada de nivel, bienvenida staff, resumen semanal lunes 9am
- Google Wallet: generación y actualización de pass digital
- PWA: manifest.json + service worker

### Admin
- Staff CRUD con permisos granulares
- Analytics con Recharts
- Recalculación de niveles retroactiva
- Gestión de sucursales

## Credenciales de Prueba
- Superadmin: admin@pilates.studio / admin123
- Alumno: testalumno@test.com / test123

## Schema BD Principal
- `users`: user_id, email, role, nivel_actual, total_checkins, checkins_periodo, periodo_inicio
- `badges`: badge_id, nombre, descripcion, condicion, categoria_id, familia_id, dificultad, requisito_tipo, requisito_valor, icono, activo
- `badge_categories`: category_id, nombre
- `badge_families`: family_id, nombre
- `badge_progress`: progress_id, user_id, badge_id, current_progress
- `badge_validations`: validation_id, user_id, badge_id, categoria_id, validated_at, validated_by
- `user_badges`: user_badge_id, user_id, badge_id, earned_at, validated_by
- `checkins`: checkin_id, user_id, created_at, method, validated_by
- `levels`: level_id, nombre, orden, min_checkins, color_bg, color_text, color_border

## Backlog Priorizado

### P1
- Infraestructura Multi-Tenant (vender a otros estudios)
- Sistema de Referidos (invitar amigos, recompensas)

### P2
- Refactoring backend: dividir server.py en routers/models/services
- Dashboard analytics avanzado con más métricas

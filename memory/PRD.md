# PRD - The Balance Nation - Sistema de Fidelización

## Descripción General
Aplicación de fidelización para estudio de pilates y fitness con tarjetas de niveles, badges gamificados, y herramientas administrativas.

## Stack Tecnológico
- **Frontend:** React, Tailwind CSS, Shadcn UI
- **Backend:** FastAPI, Python
- **Base de datos:** MongoDB
- **Integraciones:** Brevo (emails), Google Wallet API, react-quill-new (editor texto enriquecido), openpyxl (Excel), Pillow (imágenes)

## Funcionalidades Implementadas

### Completado
- [x] Autenticación JWT + Google OAuth
- [x] Roles: superadmin, staff, alumno
- [x] CRUD de niveles con colores personalizables
- [x] CRUD de badges con categorías, familias, dificultad
- [x] Check-in vía QR y manual
- [x] Sistema de degradación por inactividad
- [x] Notificaciones, correos (Brevo), Google Wallet
- [x] Dashboard analytics para superadmin, PWA
- [x] Badge validation con restricciones diarias (timezone Mexico_City)
- [x] Cascada de auto-otorgamiento, progreso compartido por familia
- [x] Vista "Mis Visitas", "Mi TBN Rewards", "Términos y Condiciones"
- [x] Editor de texto enriquecido para Beneficios y Términos
- [x] **Carga masiva de retos desde Excel + ZIP de imágenes**
- [x] **Plantilla oficial descargable para carga masiva**
- [x] **Subida individual de imágenes PNG por badge**
- [x] **Validación estricta con reporte de errores en Excel**
- [x] **Especificaciones de imagen: PNG, max 500KB, max 512x512px**

### Pendiente / Backlog
- [ ] **P1:** Infraestructura Multi-Tenant
- [ ] **P1:** Sistema de Referidos
- [ ] **P2:** Refactoring backend (server.py → routers/models/services)

## Credenciales de prueba
- Superadmin: admin@pilates.studio / admin123
- Alumno: testalumno@test.com / test123

# PRD - The Balance Nation - Sistema de Fidelización

## Descripción General
Aplicación de fidelización para estudio de pilates y fitness con tarjetas de niveles, badges gamificados, y herramientas administrativas.

## Stack Tecnológico
- **Frontend:** React, Tailwind CSS, Shadcn UI
- **Backend:** FastAPI, Python (modular)
- **Base de datos:** MongoDB
- **Integraciones:** Brevo (emails), Google Wallet API, react-quill-new, openpyxl, Pillow

## Arquitectura Backend (Post-Refactoring)
```
/app/backend/
├── server.py              → Arranque, CORS, mount routers (~330 líneas)
├── database.py            → Conexión MongoDB
├── models.py              → Modelos Pydantic
├── helpers.py             → Lógica de negocio (ciclos, badges, niveles)
├── services/
│   ├── auth_service.py    → JWT, hashing, get_current_user
│   ├── email_service.py   → Brevo (correos transaccionales)
│   └── wallet_service.py  → Google Wallet
├── routes/
│   ├── auth.py            → Login, register, session, me
│   ├── users.py           → CRUD usuarios/staff
│   ├── checkins.py        → Check-ins, QR
│   ├── levels.py          → Niveles de membresía
│   ├── badges.py          → Badges CRUD + carga masiva
│   ├── config.py          → Configuración + degradación
│   ├── notifications.py   → Notificaciones
│   ├── stats.py           → Dashboard analytics
│   ├── sucursales.py      → Sucursales
│   └── wallet.py          → Wallet routes
└── tests/
```

## Funcionalidades Implementadas
- [x] Autenticación JWT + Google OAuth
- [x] Roles: superadmin, staff, alumno
- [x] CRUD niveles, badges, usuarios
- [x] Check-in QR y manual, degradación
- [x] Dashboard analytics, PWA, notificaciones
- [x] Brevo emails, Google Wallet
- [x] Badge validation (timezone Mexico_City), cascada, familias
- [x] Mi TBN Rewards, Términos, Mis Visitas
- [x] Editor texto enriquecido (beneficios, términos)
- [x] Carga masiva Excel + ZIP imágenes
- [x] Refactoring backend: 3,920 → 330 líneas en server.py

## Pendiente
- [ ] **P1:** Infraestructura Multi-Tenant
- [ ] **P1:** Sistema de Referidos

## Credenciales
- Superadmin: admin@pilates.studio / admin123
- Alumno: testalumno@test.com / test123

# PRD - The Balance Nation - Sistema de Fidelización

## Descripción General
Aplicación de fidelización para estudio de pilates y fitness con tarjetas de niveles, badges gamificados, y herramientas administrativas.

## Stack Tecnológico
- **Frontend:** React, Tailwind CSS, Shadcn UI
- **Backend:** FastAPI, Python
- **Base de datos:** MongoDB
- **Integraciones:** Brevo (emails), Google Wallet API, react-quill-new (editor de texto enriquecido)

## Módulos Principales

### 1. Tarjeta de Fidelización
- Niveles configurables (TBN Club, Platinum, Black)
- Check-ins via QR o manual
- Auto-degradación por inactividad
- Integración Google Wallet

### 2. Badges de Logros
- Tipos: checkins, racha, individual, progresivo, acumulativo
- Cascada de dificultad (1-4)
- Compartición de progreso por familia
- Límite diario por categoría (timezone Mexico_City)

### 3. Portal de Administración
- Dashboard analytics
- Gestión de usuarios, niveles, badges
- Validación de badges
- Configuración general

### 4. Portal del Alumno
- Dashboard con tarjeta, progreso, visitas recientes
- Mis Logros (badges con progreso)
- Mis Visitas (historial completo)
- Mi Membresía (nivel actual, beneficios, progreso)
- Términos y Condiciones

## Funcionalidades Implementadas

### Completado
- [x] Autenticación JWT + Google OAuth
- [x] Roles: superadmin, staff, alumno
- [x] CRUD completo de niveles con colores personalizables
- [x] CRUD de badges con categorías, familias, dificultad
- [x] Check-in vía QR y manual
- [x] Sistema de degradación por inactividad
- [x] Notificaciones en-app
- [x] Correos automatizados (Brevo)
- [x] Google Wallet pass
- [x] Dashboard analytics para superadmin
- [x] PWA (Progressive Web App)
- [x] Badge validation con restricciones diarias (timezone Mexico_City)
- [x] Cascada de auto-otorgamiento de badges menores
- [x] Progreso compartido por familia
- [x] Rediseño UI: Login, Dashboard alumno, Badges, popup de detalle
- [x] Vista "Mis Visitas" con historial agrupado por mes
- [x] Vista "Mi Membresía" con nivel actual, beneficios, progreso al siguiente nivel
- [x] Vista "Términos y Condiciones" con contenido configurable
- [x] Editor de texto enriquecido (react-quill-new) para Beneficios y Términos
- [x] Campos configurables desde Admin: beneficios por nivel, términos generales

### Pendiente / Backlog
- [ ] **P1:** Infraestructura Multi-Tenant (separar inquilinos para vender a otros estudios)
- [ ] **P1:** Sistema de Referidos (invitar amigos, rastrear conversión, badges automáticos)
- [ ] **P2:** Refactoring backend (server.py 3500+ líneas → routers/models/services)

## Arquitectura de Archivos
```
/app/
├── backend/
│   ├── server.py              # API monolítica FastAPI
│   ├── google_wallet_key.json
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/        # Navbar, LoyaltyCard, BadgeCard, etc.
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── MisVisitas.jsx
│   │   │   ├── MiMembresia.jsx    # NUEVO
│   │   │   ├── Terminos.jsx       # NUEVO
│   │   │   ├── BadgesPage.jsx
│   │   │   ├── LoginPage.jsx
│   │   │   ├── ProfilePage.jsx
│   │   │   └── admin/
│   │   │       ├── AdminConfig.jsx  # Editor Quill para Términos
│   │   │       ├── AdminLevels.jsx  # Editor Quill para Beneficios
│   │   │       └── ...
│   │   └── App.js
│   └── package.json
└── memory/
    └── PRD.md
```

## Credenciales de prueba
- Superadmin: admin@pilates.studio / admin123
- Alumno: testalumno@test.com / test123

## Notas Técnicas
- Zona horaria para validaciones diarias: America/Mexico_City
- ObjectId de MongoDB debe excluirse o serializarse en responses
- Editor de texto enriquecido: react-quill-new v3.8.3 con tema "snow"
- Contenido rico almacenado como HTML string en MongoDB

# CONTEXTO_IA.md — Para asistentes de IA

> Pega este archivo al inicio de cualquier chat nuevo para que la IA entienda el proyecto.

## 🏢 Proyecto
**INMOLAND Manager** — App de gestión de compra-venta de bienes raíces (lotes).
- **Repo**: https://github.com/geovannybeltranbowen-crypto/inmoland-manager
- **Producción**: https://inmoland-manager-production-66ba.up.railway.app/
- **Local**: C:\Proyectos\inmoland-manager
- **Estado**: MVP en pruebas, no listo para clientes reales aún.

## 🛠️ Stack
- **Backend**: Django 6.1.2 (⚠️ README dice 5.2, hay inconsistencia)
- **BD local**: SQLite
- **BD producción**: PostgreSQL (Railway)
- **Archivos**: Cloudinary (`django-cloudinary-storage`)
- **PDFs**: reportlab, xhtml2pdf, svglib
- **Excel**: openpyxl
- **Deploy**: Railway + gunicorn + whitenoise
- **Empaquetado .exe**: pyinstaller + django-binary-builder (⚠️ genera basura)

## 📂 Estructura
inmoland-manager/
├── config/ → settings, urls (TODAS las rutas aquí), wsgi, asgi
│ └── EXPEDIENTE_MAESTRO.md
├── core/ → app principal
│ ├── models.py → 13 modelos
│ ├── admin.py
│ ├── views.py → dashboard
│ ├── plano_views.py → mapa interactivo
│ ├── ventas_views.py
│ ├── ventas_formularios.py → reserva, venta final, desistir
│ ├── pagos_views.py → registrar/anular pago
│ ├── gestion_lotes_views.py
│ ├── importar_clientes_views.py
│ ├── reportes_views.py → 10 reportes
│ ├── reportes_pdf_views.py → PDF reserva, minuta, recibo
│ ├── management/commands/recalcular_descuentos.py
│ ├── migrations/ → 19 migraciones
│ ├── templates/core/ → formularios, reportes, PDFs
│ └── static/core/ → plano etapa2, json marcadores
├── templates/ → base.html, dashboard, plano_lotes, login
├── media/planos_proyectos/ → PNGs de planos
└── release/windows/ → ⚠️ instalador .exe (NO debería estar)

## 🗄️ Modelos (core/models.py)
| Modelo | Descripción |
|---|---|
| Project | Proyecto con plano (ImageField) |
| Lot | Lote: medidas (frente/fondo/este/oeste), linderos, precio, estado (available/reserved/promise/deed/cash/credit), comisión % |
| Client | Cliente completo: datos personales, cónyuge, dirección, ingresos |
| Seller | Vendedor con comisión fija (default $1000) |
| Sale | Venta: etapa (reserva/promesa/venta), tipo (contado/crédito), precio final, descuento, abono inicial, plazo, tasa interés, beneficiario final |
| Payment | Pago con comprobante (imagen) |
| Promise | Promesa de compraventa (1:1 con Sale) |
| Commission | Comisión: pending/blocked/enabled/paid. Se habilita cuando hay promesa + ≥50% pagado |
| LegalFee | Rubros legales configurables |
| Block | Cuadras/manzanas por proyecto |
| ProjectPlan | PDF de referencia del plano |
| LotGeometry | Coordenadas del lote en el plano (JSON) |
| Installment | Cuota programada: capital, interés, total, estado, vencimiento |

## 🔗 URLs (todas en config/urls.py, core/urls.py NO existe)
- `/` dashboard
- `/plano-lotes/` mapa interactivo
- `/ventas/` lista ventas
- `/cuadras/` cuadras
- `/plano-referencia/`
- `/cuotas/<id>/pagar/` registrar pago
- `/pagos/<id>/anular/`
- `/nueva-reserva/`, `/venta-final/<lot_id>/`, `/desistir-reserva/<lot_id>/`
- `/pdf/reserva/<id>/`, `/pdf/minuta/<id>/`, `/pdf/recibo/<id>/`
- `/reportes/` + 10 subreportes (cartera, mora, recaudación, ventas-mes, comisiones-mes, créditos, mejores-clientes, SRI, descuentos, pagos)
- `/importar-lotes/`, `/importar-clientes/`
- `/guardar-geometria-lote/`

## ⚙️ Lógica de negocio clave
- **Comisión**: se habilita cuando existe `Promise` Y `paid_percentage >= 50%`. Estados: pending → blocked → enabled → paid.
- **Venta al contado**: `initial_payment` DEBE igualar `final_price` (excepto si es reserva).
- **Generación de cuotas**: maneja cuotas irregulares iniciales + cuotas de crédito con/sin interés (método francés).
- **Al pagar última cuota**: lote pasa a `Lot.Status.CASH`.
- **Al borrar Sale**: lote vuelve a `AVAILABLE`.

## ⚠️ Problemas conocidos / pendientes
1. **Django 6.1.2** vs README dice 5.2 → unificar
2. **`release/windows/*.exe`** en repo → sacar (pesa mucho)
3. **`db_respaldo_*.sqlite3`** en raíz → sacar
4. **`respaldo_inmoland.json`** en raíz → datos personales, sacar
5. **`.django-binary-builder/`** → basura, sacar
6. **`core/admin_respaldo.py`** → revisar si se usa
7. **Scripts sueltos en raíz** (`cargar_medidas_lotes.py`, `corregir_precios.py`, `crear_documento_codigo_inmoland.py`) → mover a `scripts/`
8. **Pendientes del README**: tests automatizados, permisos por rol, auditoría, validación de duplicados, respaldos, privacidad, revisión de cálculos de amortización, notificaciones, PDFs, Excel, tareas programadas, reportes financieros.

## 🚀 Comandos locales (PowerShell)
```powershell
# Activar entorno
.\.venv\Scripts\Activate.ps1

# Correr servidor
python manage.py runserver

# Migraciones
python manage.py makemigrations
python manage.py migrate

# Crear admin
python manage.py createsuperuser

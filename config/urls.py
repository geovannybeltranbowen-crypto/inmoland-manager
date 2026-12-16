from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

from core.views import dashboard, lotes_disponibles_por_proyecto
from core.plano_views import plano_lotes, guardar_geometria_lote
from core.gestion_lotes_views import importar_lotes, lista_cuadras, plano_referencia
from core.ventas_views import lista_ventas
from core.pagos_views import registrar_pago_cuota, anular_pago
from core.importar_clientes_views import importar_clientes
from core.ventas_formularios import nueva_reserva, registrar_venta_final, desistir_reserva
from core.auditoria_views import auditoria as vista_auditoria
from core.reportes_pdf_views import (
    generar_pdf_reserva,
    generar_pdf_minuta,
    generar_pdf_recibo,
)
from core.reportes_views import (
    reporte_pagos,
    reporte_pagos_pdf,
    index as reportes_index,
    cartera as reporte_cartera,
    mora as reporte_mora,
    recaudacion as reporte_recaudacion,
    ventas_mes as reporte_ventas_mes,
    comisiones_mes as reporte_comisiones_mes,
    creditos as reporte_creditos,
    mejores_clientes as reporte_mejores_clientes,
    sri as reporte_sri,
    sri_excel as reporte_sri_excel,
    descuentos as reporte_descuentos,
    estado_cuenta_lote as reporte_estado_cuenta_lote,
)
from core.solicitudes_views import (
    bandeja_solicitudes,
    aprobar_solicitud,
    rechazar_solicitud,
    solicitar_eliminacion,
)
from core.solicitudes_views import (
    bandeja_solicitudes,
    aprobar_solicitud,
    rechazar_solicitud,
    solicitar_eliminacion,
    mis_solicitudes,
)
from core.legal_views import (
    modulo_legal,
    marcar_cobrado,
    desmarcar_cobrado,
    agregar_rubro,
    crear_rubro_legal,
    editar_monto_fee,
)

admin.site.site_url = "/"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),

    # ─── Dashboard y navegación ───
    path("", dashboard, name="dashboard"),
    path("lotes-disponibles-por-proyecto/", lotes_disponibles_por_proyecto, name="lotes_disponibles_por_proyecto"),
    path("plano-lotes/", plano_lotes, name="plano_lotes"),
    path("importar-lotes/", importar_lotes, name="importar_lotes"),
    path("cuadras/", lista_cuadras, name="lista_cuadras"),
    path("plano-referencia/", plano_referencia, name="plano_referencia"),
    path("ventas/", lista_ventas, name="lista_ventas"),
    path("guardar-geometria-lote/", guardar_geometria_lote, name="guardar_geometria_lote"),

    # ─── Pagos ───
    path("cuotas/<int:installment_id>/pagar/", registrar_pago_cuota, name="registrar_pago_cuota"),
    path("pagos/<int:payment_id>/anular/", anular_pago, name="anular_pago"),

    # ─── Reportes ───
    path("reportes/", reportes_index, name="reportes_index"),
    path("reportes/cartera/", reporte_cartera, name="reporte_cartera"),
    path("reportes/mora/", reporte_mora, name="reporte_mora"),
    path("reportes/recaudacion/", reporte_recaudacion, name="reporte_recaudacion"),
    path("reportes/ventas-mes/", reporte_ventas_mes, name="reporte_ventas_mes"),
    path("reportes/comisiones-mes/", reporte_comisiones_mes, name="reporte_comisiones_mes"),
    path("reportes/creditos/", reporte_creditos, name="reporte_creditos"),
    path("reportes/mejores-clientes/", reporte_mejores_clientes, name="reporte_mejores_clientes"),
    path("reportes/sri/", reporte_sri, name="reporte_sri"),
    path("reportes/sri/excel/", reporte_sri_excel, name="reporte_sri_excel"),
    path("reportes/descuentos/", reporte_descuentos, name="reporte_descuentos"),
    path("reportes/pagos/", reporte_pagos, name="reporte_pagos"),
    path("reportes/pagos/pdf/", reporte_pagos_pdf, name="reporte_pagos_pdf"),
    path("reportes/estado-cuenta-lote/", reporte_estado_cuenta_lote, name="reporte_estado_cuenta_lote"),

    # ─── Importar y ventas ───
    path("importar-clientes/", importar_clientes, name="importar_clientes"),
    path("nueva-reserva/", nueva_reserva, name="nueva_reserva"),
    path("venta-final/<int:lot_id>/", registrar_venta_final, name="registrar_venta_final"),
    path("desistir-reserva/<int:lot_id>/", desistir_reserva, name="desistir_reserva"),

    # ─── PDFs ───
    path("pdf/reserva/<int:sale_id>/", generar_pdf_reserva, name="pdf_reserva"),
    path("pdf/minuta/<int:sale_id>/", generar_pdf_minuta, name="pdf_minuta"),
    path("pdf/recibo/<int:payment_id>/", generar_pdf_recibo, name="pdf_recibo"),

    # ─── Hijack ───
    path("hijack/", include("hijack.urls")),

    # ─── Gerente ───
    path("gerente/solicitudes/", bandeja_solicitudes, name="bandeja_solicitudes"),
    path("gerente/solicitudes/<int:solicitud_id>/aprobar/", aprobar_solicitud, name="aprobar_solicitud"),
    path("gerente/solicitudes/<int:solicitud_id>/rechazar/", rechazar_solicitud, name="rechazar_solicitud"),
    path("gerente/solicitar-eliminacion/", solicitar_eliminacion, name="solicitar_eliminacion"),
    path("mis-solicitudes/", mis_solicitudes, name="mis_solicitudes"),
    path("reportes/auditoria/", vista_auditoria, name="auditoria"),
        # ─── Módulo legal del abogado ───
    path("gerente/legal/", modulo_legal, name="modulo_legal"),
    path("gerente/legal/<int:fee_id>/cobrado/", marcar_cobrado, name="marcar_cobrado"),
    path("gerente/legal/<int:fee_id>/desmarcar/", desmarcar_cobrado, name="desmarcar_cobrado"),
    path("gerente/legal/lote/<int:lot_id>/agregar/", agregar_rubro, name="agregar_rubro"),
    path("gerente/legal/crear-rubro/", crear_rubro_legal, name="crear_rubro_legal"),
    path("gerente/legal/<int:fee_id>/editar-monto/", editar_monto_fee, name="editar_monto_fee"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
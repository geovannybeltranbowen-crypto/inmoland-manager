from django import forms
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Sale, Lot, Client, Seller, Payment
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# ==========================================
# 1. FORMULARIO Y VISTA DE RESERVA
# ==========================================
class ReservaForm(forms.ModelForm):
    monto_reserva = forms.DecimalField(
        label="Monto de la Reserva ($)", 
        max_digits=10, 
        decimal_places=2, 
        initial=200.00
    )

    # Agrega este campo para la imagen
    receipt_image = forms.ImageField(
        label="Comprobante de Reserva (Foto/Transferencia)", 
        required=False
    )
    
    # Forzamos el campo de fecha para que sea un calendario visual
       
    sale_date = forms.CharField(
        label="Fecha de la Reserva / Venta",
        required=False 
    )
        # Agrega este campo para el número de comprobante
    referencia = forms.CharField(
        label="Número de Comprobante Bancario", 
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Ej: 12345678'})
    )
    
    class Meta:
        model = Sale
        fields = ['lot', 'client', 'seller', 'sale_date']
        labels = {
            'lot': 'Lote a Reservar',
            'client': 'Cliente',
            'seller': 'Vendedor',
            'sale_date': 'Fecha de la Reserva / Venta',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['lot'].queryset = Lot.objects.filter(status=Lot.Status.AVAILABLE).order_by('number')

    def save(self, commit=True):
        sale = super().save(commit=False)
        sale.etapa = Sale.Etapa.RESERVA
        sale.sale_type = Sale.SaleType.CASH
        
        # Si el usuario no puso fecha, usamos la de hoy
        if not sale.sale_date:
            sale.sale_date = timezone.localdate()
            
        sale.final_price = self.cleaned_data['lot'].sale_price
        sale.initial_payment = self.cleaned_data['monto_reserva']
        
        if commit:
            sale.save()
            
            # --- AQUÍ CREAMOS EL PAGO AUTOMÁTICAMENTE ---
            from .models import Payment
            Payment.objects.create(
                sale=sale,
                amount=self.cleaned_data['monto_reserva'],
                payment_date=sale.sale_date,
                reference=self.cleaned_data.get('referencia', ''), 
                notes="Pago inicial generado automáticamente al hacer la reserva.",
                receipt_image=self.cleaned_data.get('receipt_image') # <-- AQUÍ
            )
            # ---------------------------------------------

            sale.lot.status = Lot.Status.RESERVED
            sale.lot.save()
        return sale

@login_required
def nueva_reserva(request):
    lot_id = request.GET.get('lot')
    initial_data = {}
    
    if lot_id:
        try:
            lote = Lot.objects.get(pk=lot_id)
            initial_data['lot'] = lote.id
        except Lot.DoesNotExist:
            pass

    form = ReservaForm(initial=initial_data)

    if request.method == 'POST':
        form = ReservaForm(request.POST, request.FILES)
        if form.is_valid():
            venta = form.save(commit=False)
            
            # Atrapamos la fecha manual del HTML
            fecha_del_calendario = request.POST.get('sale_date')
            if fecha_del_calendario:
                import datetime
                try:
                    # Convertimos el texto "2026-09-28" a formato de fecha de Python
                    venta.sale_date = datetime.datetime.strptime(fecha_del_calendario, '%Y-%m-%d').date()
                except ValueError:
                    venta.sale_date = timezone.localdate()
            else:
                venta.sale_date = timezone.localdate()
                
             # Asignamos el precio del lote y el abono antes de guardar
            venta.final_price = venta.lot.sale_price
            venta.initial_payment = form.cleaned_data.get('monto_reserva')
            
            # Guardamos la venta
            venta.save()
            
            # Creamos el pago manual (con la foto)
            Payment.objects.create(
                sale=venta,
                amount=venta.initial_payment,
                payment_date=venta.sale_date,
                reference=form.cleaned_data.get('referencia', ''),
                notes="Pago inicial generado automáticamente al hacer la reserva.",
                receipt_image=form.cleaned_data.get('receipt_image')
            )
            
            # Actualizamos el lote
            venta.lot.status = Lot.Status.RESERVED
            venta.lot.save()
            
            messages.success(request, "Reserva registrada correctamente. El lote está separado.")
            return redirect('admin:core_sale_changelist')
    
    return render(request, 'core/form_reserva.html', {'form': form})


# ==========================================
# 2. FORMULARIO Y VISTA DE VENTA FINAL
# ==========================================
class VentaFinalForm(forms.ModelForm):

    first_due_date = forms.CharField(label="Fecha de Primer Vencimiento", required=False)
    fecha_pago_contado = forms.CharField(label="Fecha de Pago (solo para contado)", required=False)

    # Usamos CharField para que Django no intente validar los decimales automáticamente
    final_price = forms.CharField(label="Precio Final Acordado ($)", required=True)
    initial_payment = forms.CharField(label="Abono Inicial o Entrega ($)", required=False)
    
    class Meta:
        model = Sale
        fields = [
             'client', 'seller', 'sale_type', 'final_price', 
             'initial_payment', 'credit_months', 'interest_type', 
             'monthly_interest_rate', 
             'first_due_date',
             'initial_irregular_payments',
        ]

    def __init__(self, *args, **kwargs):
        self.lot = kwargs.pop('lot', None)
        super().__init__(*args, **kwargs)
        
        if self.lot and self.lot.sales.exists():
            reserva = self.lot.sales.first()
            self.fields['client'].initial = reserva.client
            self.fields['seller'].initial = reserva.seller
            # Convertimos a string para que no haya conflicto
            self.fields['final_price'].initial = str(self.lot.sale_price)

    def _a_decimal(self, valor):
        """Convierte texto con coma o punto a Decimal con 2 decimales exactos."""
        valor = str(valor).strip().replace(',', '.')
        try:
            return Decimal(valor).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        except InvalidOperation:
            raise forms.ValidationError("Escribe un número válido.")

    def clean_final_price(self):
        valor = self.cleaned_data.get('final_price')
        if valor not in (None, ''):
            return self._a_decimal(valor)
        return valor

    def clean_first_due_date(self):
        valor = self.cleaned_data.get('first_due_date')
        if valor:
            import datetime
            # Intentamos adivinar el formato de la fecha
            for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d'):
                try:
                    return datetime.datetime.strptime(valor, fmt).date()
                except ValueError:
                    continue
            raise forms.ValidationError("Formato de fecha inválido. Usa AAAA-MM-DD o DD/MM/AAAA")
        return None
    def clean_initial_payment(self):
        valor = self.cleaned_data.get('initial_payment')
        if valor not in (None, ''):
            return self._a_decimal(valor)
        return Decimal('0.00')

    def clean(self):
        cleaned_data = super().clean()
        sale_type = cleaned_data.get('sale_type')
        final_price = cleaned_data.get('final_price')
        initial_payment = cleaned_data.get('initial_payment')

        # Validación para ventas al CONTADO
        if sale_type == Sale.SaleType.CASH:
            if final_price and initial_payment != final_price:
                self.add_error('initial_payment', f'Para ventas de contado, el abono debe ser igual al precio final (${final_price}).')

        # Validación para ventas a CRÉDITO
        if sale_type == Sale.SaleType.CREDIT:
            if final_price and initial_payment and initial_payment > final_price:
                self.add_error('initial_payment', 'El abono no puede ser mayor al precio final.')
            if not cleaned_data.get('credit_months') or cleaned_data.get('credit_months') < 1:
                self.add_error('credit_months', 'Debe indicar un plazo válido en meses para el crédito.')

        return cleaned_data

from decimal import Decimal

@login_required
def registrar_venta_final(request, lot_id):
    lot = get_object_or_404(Lot, pk=lot_id)
    reserva_existente = lot.sales.filter(etapa=Sale.Etapa.RESERVA).first()

    if request.method == 'POST':
        form = VentaFinalForm(request.POST, lot=lot)
        if form.is_valid():
            # 1. Buscamos si había una reserva y guardamos sus datos en memoria
            monto_reserva = Decimal("0.00")
            fecha_original_reserva = None
            ref_original_reserva = "" # <-- NUEVA VARIABLE
            
            if reserva_existente:
                monto_reserva = reserva_existente.initial_payment
                fecha_original_reserva = reserva_existente.sale_date
                
                # --- ATRAPAMOS LA REFERENCIA AQUÍ ---
                primer_pago = reserva_existente.payments.first()
                if primer_pago and primer_pago.reference:
                    ref_original_reserva = primer_pago.reference
                # ------------------------------------
                
                reserva_existente.delete() # Borramos la reserva
            
            # 2. Creamos la nueva venta
            sale = form.save(commit=False)
            sale.lot = lot
            sale.etapa = Sale.Etapa.PROMESA
            
            # HEREDAMOS LA FECHA
            if fecha_original_reserva:
                sale.sale_date = fecha_original_reserva
            else:
                sale.sale_date = timezone.localdate()

            # --- NUEVO: CAPTURAMOS LA FECHA DE PAGO DEL FORMULARIO ---
            fecha_pago_form = form.cleaned_data.get('fecha_pago_contado')
            if fecha_pago_form:
                import datetime
                try:
                    fecha_pago_real = datetime.datetime.strptime(fecha_pago_form, '%Y-%m-%d').date()
                except ValueError:
                    fecha_pago_real = sale.sale_date
            else:
                fecha_pago_real = sale.sale_date

            
            # 3. LA MAGIA: Sumamos la reserva al abono inicial
            abono_formulario = Decimal(str(sale.initial_payment or 0))
            sale.initial_payment = abono_formulario + monto_reserva
            
            sale.final_price = Decimal(str(sale.final_price)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            sale.initial_payment = sale.initial_payment.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            
            sale.save()

                        # 4. Guardamos los pagos en el historial (PRIMERO EL PAGO)
            if monto_reserva > 0:
                Payment.objects.create(
                    sale=sale,
                    amount=monto_reserva,
                    payment_date=fecha_pago_real,
                    reference=ref_original_reserva,
                    notes="Pago inicial de la reserva."
                )
            else:
                if abono_formulario > 0:
                    Payment.objects.create(
                        sale=sale,
                        amount=abono_formulario,
                        payment_date=fecha_pago_real,
                        reference="Abono Inicial",
                        notes="Pago registrado al crear la venta."
                    )

            # 5. Actualizamos el lote
            lot.status = Lot.Status.PROMISE if sale.sale_type == Sale.SaleType.CREDIT else Lot.Status.CASH
            lot.save()

            # 6. GENERAR CUOTAS (AQUÍ ESTABA EL ERROR, FALTABA ESTO)
            if sale.sale_type == Sale.SaleType.CREDIT:
                try:
                    # Borramos cuotas viejas por si acaso
                    sale.installments.all().delete()
                    # Generamos el calendario de cuotas
                    sale.generate_installments()
                    
                    # Refrescamos el estado de las cuotas (para que la 1ra cuota se marque como pagada con el abono)
                    for cuota in sale.installments.all():
                        cuota.refresh_status()

                    messages.success(request, "Venta a crédito registrada. Cuotas generadas correctamente.")
                except Exception as e:
                    messages.warning(request, f"Venta guardada, pero error al generar cuotas: {e}")
            else:
                messages.success(request, "Venta al contado registrada correctamente.")

            return redirect('admin:core_sale_changelist')
    else:
        form = VentaFinalForm(lot=lot)

    return render(request, 'core/form_venta_final.html', {
        'form': form, 
        'lot': lot,
        'es_reserva': reserva_existente is not None
    })

@login_required
def desistir_reserva(request, lot_id):
    lot = get_object_or_404(Lot, pk=lot_id)
    reserva = lot.sales.filter(etapa=Sale.Etapa.RESERVA).first()
    
    if reserva:
        reserva.payments.all().delete()
        reserva.delete()
        lot.status = Lot.Status.AVAILABLE
        lot.save()
        messages.success(request, f"Reserva del lote {lot.number} cancelada. El lote está disponible nuevamente.")
    else:
        messages.error(request, "No se encontró una reserva para este lote.")
        
    return redirect('plano_lotes')
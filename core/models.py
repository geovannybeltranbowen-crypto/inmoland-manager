from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError


class Project(models.Model):
    name = models.CharField("Nombre del proyecto", max_length=150)
    location = models.CharField("Ubicación", max_length=200, blank=True)
    acquisition_cost = models.DecimalField("Costo de adquisición", max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    development_costs = models.DecimalField("Gastos de urbanización", max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    notes = models.TextField("Notas", blank=True)
    created_at = models.DateTimeField("Creado", auto_now_add=True)
    plan_image = models.ImageField(
    "Plano del proyecto",
    upload_to="planos_proyectos/",
    blank=True,
    null=True,
)

    class Meta:
        ordering = ["name"]
        verbose_name = "Proyecto"
        verbose_name_plural = "Proyectos"

    def __str__(self):
        return self.name


class Lot(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Disponible"
        RESERVED = "reserved", "Separado"
        PROMISE = "promise", "Promesa firmada"
        DEED = "deed", "Escriturado"
        CASH = "cash", "Vendido al contado"
        CREDIT = "credit", "Vendido a crédito"

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="lots", verbose_name="Proyecto")
    number = models.CharField("Número de lote", max_length=30)
    block = models.CharField("Manzana / cuadra", max_length=30, blank=True)
    block_ref = models.ForeignKey("Block", on_delete=models.SET_NULL, null=True, blank=True, related_name="lots", verbose_name="Cuadra o manzana")
    street = models.CharField("Calle / ubicación", max_length=150, blank=True)
    area_m2 = models.DecimalField("Superficie (m²)", max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    front_m = models.DecimalField("Frente / Norte (m)", max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    back_m = models.DecimalField("Fondo / Sur (m)", max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    right_side_m = models.DecimalField("Derecho / Este (m)", max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    left_side_m = models.DecimalField("Izquierdo / Oeste (m)", max_digits=8, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
        # Nombres de los linderos (colindantes)
    north_boundary = models.CharField("Lindero Norte (Colindante)", max_length=100, blank=True)
    south_boundary = models.CharField("Lindero Sur (Colindante)", max_length=100, blank=True)
    east_boundary = models.CharField("Lindero Este (Colindante)", max_length=100, blank=True)
    west_boundary = models.CharField("Lindero Oeste (Colindante)", max_length=100, blank=True)
    commission_percentage = models.DecimalField("Porcentaje de comisión (%)", max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    sale_price = models.DecimalField("Precio de venta", max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    status = models.CharField("Estado", max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    notes = models.TextField("Notas", blank=True)

    class Meta:
        ordering = ["project", "block", "number"]
        constraints = [models.UniqueConstraint(fields=["project", "number"], name="unique_lot_number_per_project")]
        verbose_name = "Lote"
        verbose_name_plural = "Lotes"

    def __str__(self):
        return f"{self.project} — Lote {self.number}"


class Client(models.Model):
    first_name = models.CharField("Nombres", max_length=100)
    last_name = models.CharField("Apellidos", max_length=100)
    identification = models.CharField("Cédula/RUC", max_length=20, blank=True)
    phone = models.CharField("Teléfono", max_length=30, blank=True)
    email = models.EmailField("Correo electrónico", blank=True)
    whatsapp = models.CharField("WhatsApp", max_length=30, blank=True)
    accepts_notifications = models.BooleanField("Acepta notificaciones", default=False)
    notes = models.TextField("Notas", blank=True)
        # Campos para la ficha de reserva
    marital_status = models.CharField("Estado Civil", max_length=50, blank=True)
    age = models.PositiveIntegerField("Edad", null=True, blank=True)
    occupation = models.CharField("Ocupación", max_length=100, blank=True)
    nationality = models.CharField("Nacionalidad", max_length=50, blank=True)
    address = models.CharField("Dirección Domicilio", max_length=200, blank=True)
    province = models.CharField("Provincia", max_length=50, blank=True)
    city = models.CharField("Ciudad", max_length=50, blank=True)
    parish = models.CharField("Parroquia", max_length=50, blank=True)
    neighborhood = models.CharField("Barrio", max_length=50, blank=True)
    main_street = models.CharField("Calle Principal", max_length=100, blank=True)
    secondary_street = models.CharField("Calle Secundaria", max_length=100, blank=True)
    house_number = models.CharField("N° Casa", max_length=20, blank=True)
    monthly_income = models.DecimalField("Ingreso Mensual", max_digits=12, decimal_places=2, null=True, blank=True)
    # Datos del cónyuge
    spouse_name = models.CharField("Nombre del Cónyuge", max_length=200, blank=True)
    spouse_id = models.CharField("C.I. Cónyuge", max_length=20, blank=True)
    spouse_phone = models.CharField("Celular Cónyuge", max_length=30, blank=True)
    spouse_age = models.PositiveIntegerField("Edad Cónyuge", null=True, blank=True)
    # ... (campos anteriores)
    # Datos para la minuta
    spouse_marital_status = models.CharField("Estado civil del cónyuge", max_length=50, blank=True)
    spouse_nationality = models.CharField("Nacionalidad del cónyuge", max_length=50, blank=True)

    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Seller(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Usuario vinculado")
    name = models.CharField("Nombre del vendedor", max_length=150)
    fixed_commission = models.DecimalField("Comisión por lote", max_digits=12, decimal_places=2, default=Decimal("1000.00"))
    is_sales_manager = models.BooleanField("Es jefe de ventas", default=False)
    active = models.BooleanField("Activo", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Vendedor"
        verbose_name_plural = "Vendedores"

    def __str__(self):
        return self.name


class Sale(models.Model):
    class SaleType(models.TextChoices):
        CASH = "cash", "Contado"
        CREDIT = "credit", "Crédito directo"

    class Etapa(models.TextChoices):
        RESERVA = "reserva", "Reserva / Separación"
        PROMESA = "promesa", "Promesa de Compraventa"
        VENTA = "venta", "Venta Definitiva"

    etapa = models.CharField(
        "Etapa del negocio", 
        max_length=15, 
        choices=Etapa.choices, 
        default=Etapa.VENTA
    )

    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name="sales", verbose_name="Lote")
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="sales", verbose_name="Cliente")
    seller = models.ForeignKey(Seller, on_delete=models.PROTECT, related_name="sales", verbose_name="Vendedor")
    sale_type = models.CharField("Modalidad", max_length=10, choices=SaleType.choices)
    sale_date = models.DateField("Fecha de venta", default=timezone.localdate)
    first_due_date = models.DateField(
        "Fecha de primer vencimiento", 
        null=True, 
        blank=True, 
        help_text="Si se deja vacío, se usará la fecha de venta."
    )
    initial_irregular_payments = models.CharField(
        "Cuotas iniciales irregulares (separadas por coma)", 
        max_length=255, 
        blank=True, 
        help_text="Ej: 1000, 1000, 11249.42"
    )
    final_price = models.DecimalField("Precio final", max_digits=14, decimal_places=2, validators=[MinValueValidator(0)])
    discount_amount = models.DecimalField(
        "Descuento Aplicado ($)", 
        max_digits=14, 
        decimal_places=2, 
        default=0, 
        editable=False  # Se calcula solo, no se edita a mano
    )
    initial_payment = models.DecimalField("Abono inicial", max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
        # Configuración del crédito
    credit_months = models.PositiveSmallIntegerField(
        "Plazo del crédito (meses)",
        default=30,
    )

    interest_type = models.CharField(
        "Tipo de interés",
        max_length=15,
        choices=[
            ("none", "Sin intereses"),
            ("monthly_rate", "Con tasa mensual"),
        ],
        default="none",
    )

    monthly_interest_rate = models.DecimalField(
    "Tasa de interés mensual (%)",
    max_digits=6,
    decimal_places=3,
    default=0,
    validators=[MinValueValidator(0)],
)
    notes = models.TextField("Notas", blank=True)

    final_beneficiary_name = models.CharField(
        "Nombre del Beneficiario Final (Escritura)", 
        max_length=200, 
        blank=True,
        help_text="Opcional. Si el que firma no es el mismo que recibirá la escritura."
    )
    final_beneficiary_id = models.CharField(
        "Cédula del Beneficiario Final", 
        max_length=20, 
        blank=True
    )

    class Meta:
        ordering = ["-sale_date", "-id"]
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"

    def __str__(self):
        return f"{self.lot} — {self.client}"

    
    @property
    def total_paid(self):
        """Suma de todos los pagos registrados."""
        return self.payments.aggregate(
            total=models.Sum("amount")
        )["total"] or Decimal("0.00")

    @property
    def paid_percentage(self):
        """Porcentaje pagado considerando el abono inicial."""
        if self.final_price <= Decimal("0.00"):
            return Decimal("0.00")

        percentage = self.total_paid * Decimal("100") / self.final_price
        return min(Decimal("100.00"), percentage)

    @property
    def amount_to_half(self):
        """Monto que falta para llegar al 50 % del precio de venta."""
        target = self.final_price * Decimal("0.50")
        return max(Decimal("0.00"), target - self.total_paid)
    
    def generate_installments(self):
        from calendar import monthrange
        from decimal import ROUND_HALF_UP
        from django.db import transaction

        with transaction.atomic():
            sale = Sale.objects.select_for_update().get(pk=self.pk)
            if sale.sale_type != Sale.SaleType.CREDIT:
                raise ValidationError("Solo se puede generar un calendario para ventas a crédito.")
            
            # 1. Limpiamos cuotas viejas
            Installment.objects.filter(sale=sale).delete()

            # 2. Procesamos las cuotas irregulares
            irregular_amounts = []
            if sale.initial_irregular_payments:
                try:
                    irregular_amounts = [
                        Decimal(x.strip()) for x in sale.initial_irregular_payments.split(',') 
                        if x.strip()
                    ]
                except Exception:
                    raise ValidationError("El formato de las cuotas irregulares es incorrecto. Usa comas.")

            irregular_total = sum(irregular_amounts, Decimal("0.00"))
            balance = sale.final_price - sale.initial_payment - irregular_total
            
            if balance <= 0:
                raise ValidationError("El saldo a financiar es cero o negativo.")

            # 3. Fechas: Las irregulares usan la fecha de venta (sale_date)
            # Las del crédito usan la fecha de primer vencimiento (first_due_date)
            start_date_irregular = sale.sale_date
            start_date_credit = sale.first_due_date if sale.first_due_date else sale.sale_date
            
            month_cursor = 0
            for i, amount in enumerate(irregular_amounts, start=1):
                month_cursor += 1
                year = start_date_irregular.year + (start_date_irregular.month - 1 + month_cursor) // 12
                month = (start_date_irregular.month - 1 + month_cursor) % 12 + 1
                day = min(start_date_irregular.day, monthrange(year, month)[1])
                due_date = start_date_irregular.replace(year=year, month=month, day=day)

                Installment.objects.create(
                    sale=sale, number=i, due_date=due_date,
                    principal_amount=amount, interest_amount=Decimal("0.00"),
                    amount=amount,
                )

            # 4. Generamos las cuotas del crédito
            months = sale.credit_months
            rate = (sale.monthly_interest_rate / Decimal("100") if sale.interest_type == "monthly_rate" else Decimal("0"))
            if rate > 0:
                payment_amount = (balance * rate / (Decimal("1") - (Decimal("1") + rate) ** (-months)))
            else:
                payment_amount = balance / months
            payment_amount = payment_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            remaining_balance = balance
            for n in range(1, months + 1):
                number = len(irregular_amounts) + n
                month_cursor = n - 1 # Reiniciamos el cursor para las cuotas del crédito
                
                # Calculamos el mes de la cuota del crédito (empezando desde first_due_date)
                year = start_date_credit.year + (start_date_credit.month - 1 + month_cursor) // 12
                month = (start_date_credit.month - 1 + month_cursor) % 12 + 1
                day = min(start_date_credit.day, monthrange(year, month)[1])
                due_date = start_date_credit.replace(year=year, month=month, day=day)

                if rate > 0:
                    interest = (remaining_balance * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                else:
                    interest = Decimal("0.00")

                if n == months:
                    principal = remaining_balance
                    amount = principal + interest
                else:
                    amount = payment_amount
                    principal = amount - interest
                
                principal = principal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                interest = interest.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                amount = (principal + interest).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                remaining_balance = (remaining_balance - principal).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

                Installment.objects.create(
                    sale=sale, number=number, due_date=due_date,
                    principal_amount=principal, interest_amount=interest, amount=amount,
                )

            return len(irregular_amounts) + months

    def save(self, *args, **kwargs):
        # Validación de seguridad: Venta al contado debe pagarse completo
        # PERO NO aplica si es una Reserva
        if self.sale_type == Sale.SaleType.CASH and self.etapa != Sale.Etapa.RESERVA:
            if self.initial_payment != self.final_price:
                from django.core.exceptions import ValidationError
                raise ValidationError("Error: En una venta de contado, el abono inicial debe ser igual al precio final del lote.")
        
        super().save(*args, **kwargs) 

    def delete(self, *args, **kwargs):
            # Antes de borrar la venta, liberamos el lote
            lote = self.lot
            lote.status = Lot.Status.AVAILABLE
            lote.save(update_fields=["status"])
            # Ahora sí, borramos la venta
            super().delete(*args, **kwargs)
    
    def refresh_commission(self):
        commission, _ = Commission.objects.get_or_create(
            sale=self,
            defaults={
                "seller": self.seller,
                "amount": self.seller.fixed_commission,
            },
        )

        commission.seller = self.seller
        commission.amount = self.seller.fixed_commission

        if Promise.objects.filter(sale=self).exists():
            if self.paid_percentage >= Decimal("50.00"):
                # No cambiar una comisión que ya fue pagada.
                if commission.status != Commission.Status.PAID:
                    commission.status = Commission.Status.ENABLED
            else:
                if commission.status != Commission.Status.PAID:
                    commission.status = Commission.Status.BLOCKED
        else:
            if commission.status != Commission.Status.PAID:
                commission.status = Commission.Status.PENDING

        commission.save()



class Payment(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="payments", verbose_name="Venta")
    installment = models.ForeignKey(
        "Installment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
        verbose_name="Cuota relacionada",
    )
    payment_date = models.DateField("Fecha de pago", default=timezone.localdate)
    amount = models.DecimalField("Monto pagado", max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    reference = models.CharField("Referencia / comprobante", max_length=255, blank=True)
    notes = models.TextField("Notas", blank=True)
    receipt_image = models.ImageField(
        "Comprobante de pago", 
        upload_to="comprobantes/", 
        blank=True, 
        null=True,
        help_text="Sube la foto o captura de la transferencia/depósito."
    )

    class Meta:
        ordering = ["-payment_date", "-id"]
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"

    def __str__(self):
        return f"{self.sale} — ${self.amount}"

    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        # Actualizar la comisión de la venta.
        self.sale.refresh_commission()

        # Actualizar el estado de la cuota relacionada.
        if self.installment_id:
            self.installment.refresh_status()
    
    def delete(self, *args, **kwargs):
        installment = self.installment
        sale = self.sale

        result = super().delete(*args, **kwargs)

        if installment:
            installment.refresh_status()

        sale.refresh_commission()

        return result



class Promise(models.Model):
    sale = models.OneToOneField(Sale, on_delete=models.CASCADE, related_name="promise", verbose_name="Venta")
    signed_date = models.DateField("Fecha de firma", default=timezone.localdate)
    notary = models.CharField("Notaría", max_length=150, blank=True)
    legal_fee = models.DecimalField("Rubro promesa", max_digits=10, decimal_places=2, default=Decimal("280.00"))
    notes = models.TextField("Notas", blank=True)

    class Meta:
        verbose_name = "Promesa de compraventa"
        verbose_name_plural = "Promesas de compraventa"

    def __str__(self):
        return f"Promesa — {self.sale}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.sale.lot.status = Lot.Status.PROMISE
        self.sale.lot.save(update_fields=["status"])
        self.sale.refresh_commission()


class Commission(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente de promesa"
        BLOCKED = "blocked", "Bloqueada: falta completar 50%"
        ENABLED = "enabled", "Habilitada para pago"
        PAID = "paid", "Pagada"

    sale = models.OneToOneField(Sale, on_delete=models.CASCADE, related_name="commission", verbose_name="Venta")
    seller = models.ForeignKey(Seller, on_delete=models.PROTECT, related_name="commissions", verbose_name="Vendedor")
    amount = models.DecimalField("Monto", max_digits=12, decimal_places=2, default=Decimal("1000.00"))
    status = models.CharField("Estado", max_length=12, choices=Status.choices, default=Status.PENDING)
    paid_date = models.DateField("Fecha de pago", null=True, blank=True)
    notes = models.TextField("Notas", blank=True)

    class Meta:
        ordering = ["status", "seller"]
        verbose_name = "Comisión"
        verbose_name_plural = "Comisiones"

    def __str__(self):
        return f"{self.seller} — ${self.amount} ({self.get_status_display()})"


    class LegalFee(models.Model):
    name = models.CharField("Rubro", max_length=100)
    amount = models.DecimalField("Valor (USD)", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    active = models.BooleanField("Activo", default=True)
    aplicar_a_todos = models.BooleanField(
        "Aplicar a todos los terrenos vendidos",
        default=True,
        help_text="Si está marcado, este rubro se aplica automáticamente a todos los terrenos vendidos."
    )
    notes = models.TextField("Notas", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Rubro legal configurable"
        verbose_name_plural = "Rubros legales configurables"

    def __str__(self):
        return f"{self.name} — ${self.amount}"

class Block(models.Model):
    """Cuadra/manzana identificada por texto libre (A, B, 1, 2, etc.)."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="blocks", verbose_name="Proyecto")
    code = models.CharField("Código de cuadra/manzana", max_length=30)
    name = models.CharField("Nombre visible", max_length=100, blank=True)
    streets = models.CharField("Calles relacionadas", max_length=250, blank=True)
    notes = models.TextField("Observaciones", blank=True)
    created_at = models.DateTimeField("Creado", auto_now_add=True)

    class Meta:
        ordering = ["project", "code"]
        constraints = [models.UniqueConstraint(fields=["project", "code"], name="unique_block_code_per_project")]
        verbose_name = "Cuadra o manzana"
        verbose_name_plural = "Cuadras y manzanas"

    def __str__(self):
        return f"{self.project} — {self.name or self.code}"


class ProjectPlan(models.Model):
    """PDF opcional de referencia; no sustituye los datos ni la geometría de los lotes."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="plans", verbose_name="Proyecto")
    title = models.CharField("Nombre del plano", max_length=150, default="Plano de referencia")
    pdf_file = models.FileField("PDF de referencia", upload_to="planos_referencia/%Y/%m/")
    page_number = models.PositiveIntegerField("Página de referencia", default=1)
    is_active = models.BooleanField("Mostrar como plano principal", default=True)
    uploaded_at = models.DateTimeField("Fecha de carga", auto_now_add=True)
    notes = models.TextField("Notas", blank=True)

    class Meta:
        ordering = ["-uploaded_at"]
        verbose_name = "Plano PDF de referencia"
        verbose_name_plural = "Planos PDF de referencia"

    def __str__(self):
        return f"{self.project} — {self.title}"

    def clean(self):
        if self.pdf_file and not self.pdf_file.name.lower().endswith(".pdf"):
            raise ValidationError({"pdf_file": "El archivo debe estar en formato PDF."})


class LotGeometry(models.Model):
    """Contorno gráfico de un lote en coordenadas normalizadas 0..1 respecto al plano."""
    lot = models.OneToOneField(Lot, on_delete=models.CASCADE, related_name="geometry", verbose_name="Lote")
    points = models.JSONField("Puntos del contorno", default=list, blank=True)
    page_number = models.PositiveIntegerField("Página del plano", default=1)
    updated_at = models.DateTimeField("Última actualización", auto_now=True)

    class Meta:
        verbose_name = "Contorno gráfico de lote"
        verbose_name_plural = "Contornos gráficos de lotes"

    def __str__(self):
        return f"Contorno — {self.lot}"

class Installment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        PARTIAL = "partial", "Pago parcial"
        PAID = "paid", "Pagada"
        OVERDUE = "overdue", "Vencida"

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name="installments",
        verbose_name="Venta",
    )
    number = models.PositiveSmallIntegerField("Número de cuota")
    due_date = models.DateField("Fecha de vencimiento")
    principal_amount = models.DecimalField(
        "Capital",
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    interest_amount = models.DecimalField(
        "Interés",
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    amount = models.DecimalField(
        "Total de la cuota",
        max_digits=14,
        decimal_places=2,
    )
    status = models.CharField(
        "Estado",
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    notes = models.TextField("Notas", blank=True)

    class Meta:
        ordering = ["sale", "number"]
        constraints = [
            models.UniqueConstraint(
                fields=["sale", "number"],
                name="unique_installment_per_sale",
            )
        ]
        verbose_name = "Cuota programada"
        verbose_name_plural = "Cuotas programadas"

    def __str__(self):
        return (
            f"Cuota {self.number} — {self.sale} — "
            f"${self.amount}"
        )

    @property
    def total_paid(self):
        """Total de pagos reales asociados a esta cuota."""
        total = self.payments.aggregate(
            total=models.Sum("amount")
        )["total"]

        return total or Decimal("0.00")

    @property
    def remaining_amount(self):
        """Saldo pendiente de la cuota."""
        return max(
            Decimal("0.00"),
            self.amount - self.total_paid,
        )

    def refresh_status(self):
        """Actualizar el estado según los pagos y el vencimiento."""
        if self.remaining_amount <= Decimal("0.00"):
            new_status = self.Status.PAID
        elif self.total_paid > Decimal("0.00"):
            new_status = self.Status.PARTIAL
        elif self.due_date < timezone.localdate():
            new_status = self.Status.OVERDUE
        else:
            new_status = self.Status.PENDING

        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=["status"])

        # Si esta cuota acaba de pagarse, verificamos si es la última del crédito
        if new_status == self.Status.PAID:
            venta = self.sale
            # Verificamos si TODAS las cuotas de esta venta están pagadas
            if not venta.installments.exclude(status=self.Status.PAID).exists():
                # Si ya no quedan cuotas pendientes, el lote pasa a Vendido (Rojo Oscuro)
                lote = venta.lot
                lote.status = Lot.Status.CASH  # O Lot.Status.DEED si prefieres Escriturado
                lote.save(update_fields=["status"])

class SolicitudCambio(models.Model):
    ESTADO_CHOICES = [
        ("pendiente", "Pendiente"),
        ("aprobada", "Aprobada"),
        ("rechazada", "Rechazada"),
    ]
    ACCION_CHOICES = [
        ("delete", "Eliminar"),
        ("modify", "Modificar"),
    ]

    modelo = models.CharField("Modelo afectado", max_length=50)  # "Payment", "Sale", etc.
    objeto_id = models.IntegerField("ID del objeto")
    accion = models.CharField("Acción", max_length=10, choices=ACCION_CHOICES)
    datos_nuevos = models.JSONField("Datos nuevos", default=dict, blank=True)
    motivo = models.TextField("Motivo de la solicitud")
    solicitado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="solicitudes_creadas", verbose_name="Solicitado por"
    )
    fecha_solicitud = models.DateTimeField("Fecha de solicitud", auto_now_add=True)
    estado = models.CharField("Estado", max_length=10, choices=ESTADO_CHOICES, default="pendiente")
    aprobado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="solicitudes_aprobadas", verbose_name="Aprobado por"
    )
    fecha_respuesta = models.DateTimeField("Fecha de respuesta", null=True, blank=True)
    observacion_gerente = models.TextField("Observación del gerente", blank=True)

    class Meta:
        ordering = ["-fecha_solicitud"]
        verbose_name = "Solicitud de cambio"
        verbose_name_plural = "Solicitudes de cambio"

    def __str__(self):
        return f"{self.get_accion_display()} {self.modelo} #{self.objeto_id} ({self.estado})"

class LotFee(models.Model):
    """
    Rubro legal aplicado a un terreno específico.
    Control paralelo del abogado (Gerente). NO afecta Payment ni el estado de cuenta del lote.
    """
    lot = models.ForeignKey(
        Lot, on_delete=models.CASCADE, related_name="legal_fees",
        verbose_name="Terreno"
    )
    legal_fee = models.ForeignKey(
        LegalFee, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="lot_fees", verbose_name="Rubro del catálogo (opcional)"
    )
    concepto = models.CharField("Concepto", max_length=150)
    monto = models.DecimalField(
        "Monto (USD)", max_digits=12, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    cobrado = models.BooleanField("¿Cobrado?", default=False)
    fecha_cobro = models.DateField("Fecha de cobro", null=True, blank=True)
    notas = models.TextField("Notas", blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Creado por"
    )
    creado_en = models.DateTimeField("Creado en", auto_now_add=True)

    class Meta:
        ordering = ["lot__project", "lot__number", "concepto"]
        verbose_name = "Rubro legal de terreno"
        verbose_name_plural = "Rubros legales de terrenos"

    def __str__(self):
        return f"{self.lot} — {self.concepto}: ${self.monto} ({'Cobrado' if self.cobrado else 'Pendiente'})"

    def save(self, *args, **kwargs):
        # Si se marca como cobrado y no tiene fecha, ponemos hoy
        if self.cobrado and not self.fecha_cobro:
            self.fecha_cobro = timezone.localdate()
        # Si se desmarca como cobrado, limpiamos la fecha
        if not self.cobrado:
            self.fecha_cobro = None
        super().save(*args, **kwargs)    
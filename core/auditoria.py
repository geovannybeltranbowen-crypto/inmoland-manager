from auditlog.registry import auditlog
from .models import Sale, Payment, Lot, Client, Installment, Commission, LegalFee

auditlog.register(Sale)
auditlog.register(Payment)
auditlog.register(Lot)
auditlog.register(Client)
auditlog.register(Installment)
auditlog.register(Commission)
auditlog.register(LegalFee)
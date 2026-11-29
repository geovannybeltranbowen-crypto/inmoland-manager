from django.core.management.base import BaseCommand
from core.models import Sale

class Command(BaseCommand):
    help = 'Recalcula el descuento de todas las ventas basado en el precio del lote'

    def handle(self, *args, **kwargs):
        ventas = Sale.objects.all()
        actualizadas = 0
        
        for venta in ventas:
            if venta.lot and venta.final_price:
                precio_lista = venta.lot.sale_price
                descuento = precio_lista - venta.final_price
                
                # Si el descuento es negativo (se vendió más caro), lo dejamos en 0
                if descuento < 0:
                    descuento = 0
                    
                if venta.discount_amount != descuento:
                    venta.discount_amount = descuento
                    venta.save(update_fields=['discount_amount'])
                    actualizadas += 1
                    self.stdout.write(f"Venta {venta.id} (Lote {venta.lot.number}): Descuento de ${descuento}")
        
        self.stdout.write(self.style.SUCCESS(f"¡LISTO! Se actualizaron {actualizadas} ventas."))
document.addEventListener('DOMContentLoaded', function() {
    const results = document.querySelector('.results');
    if (results && !document.getElementById('scroll-message')) {
        const mensaje = document.createElement('div');
        mensaje.id = 'scroll-message';
        mensaje.style.cssText = 'padding: 5px; font-size: 12px; color: #666; text-align: right;';
        mensaje.textContent = '👈 Desliza la tabla para ver los botones de pago 👉';
        results.parentNode.insertBefore(mensaje, results);
    }
});
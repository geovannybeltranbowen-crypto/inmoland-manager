document.addEventListener('DOMContentLoaded', function() {
    // Buscar el contenedor de la tabla de resultados
    const results = document.querySelector('.results');
    
    if (results) {
        // Añadir un mensaje visual para el usuario
        const mensaje = document.createElement('div');
        mensaje.style.cssText = 'padding: 5px; font-size: 12px; color: #666; text-align: right;';
        mensaje.textContent = '👈 Desliza para ver más columnas 👉';
        results.parentNode.insertBefore(mensaje, results);
    }
});
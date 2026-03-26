// analyzeModal.js - анализ (редирект на страницу аналитики)

function analyzeSelection() {
    // Используем window.selectedItems
    if (!window.selectedItems || window.selectedItems.length === 0) {
        alert('Нет выбранных элементов');
        return;
    }
    
    const analyzeBtn = document.getElementById('analyzeBtn');
    const originalText = analyzeBtn.innerHTML;
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Загрузка...';
    
    fetch('/analytics/selection/analyze/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ items: window.selectedItems })  // Передаем текущие
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = data.redirect_url;
        } else {
            alert(data.error || 'Ошибка');
            analyzeBtn.disabled = false;
            analyzeBtn.innerHTML = originalText;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Ошибка сети. Попробуйте позже.');
        analyzeBtn.disabled = false;
        analyzeBtn.innerHTML = originalText;
    });
}
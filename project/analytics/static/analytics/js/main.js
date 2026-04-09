// main.js - инициализация

document.addEventListener('DOMContentLoaded', () => {
    // Кнопка очистки
    const clearBtn = document.getElementById('clearAllBtn');
    if (clearBtn) clearBtn.addEventListener('click', clearAllSelection);
    
    // Кнопка анализа
    const analyzeBtn = document.getElementById('analyzeBtn');
    if (analyzeBtn) analyzeBtn.addEventListener('click', analyzeSelection);
    
    // Модальное окно загрузки наборов
    const loadModal = document.getElementById('loadSetModal');
    if (loadModal) loadModal.addEventListener('show.bs.modal', loadSavedSets);
    
    // Кнопка сохранения (в правой панели)
    const saveSetBtn = document.getElementById('saveSetBtn');
    if (saveSetBtn) {
        saveSetBtn.addEventListener('click', function() {
            // Проверяем, что есть выбранные элементы
            if (!window.selectedItems || window.selectedItems.length === 0) {
                alert('Нет выбранных элементов');
                return;
            }
            
            // Показываем модальное окно с загрузкой
            const modal = new bootstrap.Modal(document.getElementById('saveSetModal'));
            modal.show();
            
            // Отправляем POST запрос с текущими выбранными элементами
            fetch('/analytics/selection/save-form/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify({ items: window.selectedItems })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    document.getElementById('saveSetModalContent').innerHTML = data.html;
                    initSaveFormHandler();
                } else {
                    document.getElementById('saveSetModalContent').innerHTML = `
                        <div class="modal-header">
                            <h5 class="modal-title text-danger">Ошибка</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <p>${data.error || 'Ошибка загрузки формы'}</p>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
                        </div>
                    `;
                }
            })
            .catch(error => {
                console.error('Error:', error);
                document.getElementById('saveSetModalContent').innerHTML = `
                    <div class="modal-header">
                        <h5 class="modal-title text-danger">Ошибка</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <p>Ошибка сети. Попробуйте позже.</p>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
                    </div>
                `;
            });
        });
    }
    
    // Загружаем существующие элементы из сессии
    const existingItems = window.initialSelectedItems || [];
    if (existingItems.length > 0) {
        window.selectedItems = existingItems;
        updateSelectedItemsUI();
        loadSelectedItemsNames();
    }
});

function adjustPanelPosition() {
    const panel = document.querySelector('.selected-items-panel');
    const mainNav = document.querySelector('.navbar');
    const secondaryNav = document.querySelector('.secondary-nav');
    
    let topOffset = mainNav ? mainNav.offsetHeight : 0;
    if (secondaryNav && secondaryNav.style.display !== 'none') {
        topOffset += secondaryNav.offsetHeight;
    }
    
    if (panel) {
        panel.style.top = topOffset + 'px';
        panel.style.height = `calc(100vh - ${topOffset}px)`;
    }
}

// Вызываем при загрузке и при изменении размера окна
document.addEventListener('DOMContentLoaded', adjustPanelPosition);
window.addEventListener('resize', adjustPanelPosition);


//Сдвиг стрелки вверх
function adjustScrollBtnPosition() {
    const panel = document.querySelector('.selected-items-panel');
    const btn = document.getElementById('scrollToTopBtn');
    if (panel && btn) {
        const panelWidth = panel.offsetWidth;
        btn.style.right = (panelWidth + 20) + 'px';
    }
}
//Вызовы сдвига стрелки вверх
document.addEventListener('DOMContentLoaded', function() {
    adjustScrollBtnPosition();
    
    document.body.addEventListener('htmx:afterSwap', adjustScrollBtnPosition);
    
    window.addEventListener('resize', adjustScrollBtnPosition);
});
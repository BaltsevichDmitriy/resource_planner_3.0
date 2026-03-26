// loadModal.js - загрузка сохраненных наборов

function loadSavedSets() {
    fetch('/analytics/selection/sets-list/')
        .then(response => response.json())
        .then(data => {
            const container = document.getElementById('savedSetsList');
            if (!container) return;
            
            if (data.sets.length === 0) {
                container.innerHTML = '<div class="text-muted text-center py-3">Нет сохраненных наборов</div>';
                return;
            }
            
            let html = '';
            data.sets.forEach(set => {
                html += `
                    <div class="saved-set-item" data-id="${set.id}">
                        <div class="d-flex justify-content-between align-items-center">
                            <div class="flex-grow-1" onclick="loadSet(${set.id})">
                                <div class="saved-set-name">${escapeHtml(set.name)}</div>
                                <div class="saved-set-meta">${set.created_at}, ${set.items_count} элементов</div>
                            </div>
                            <span class="saved-set-delete" onclick="deleteSet(${set.id})">🗑</span>
                        </div>
                    </div>
                `;
            });
            container.innerHTML = html;
        })
        .catch(error => {
            console.error('Error loading saved sets:', error);
            const container = document.getElementById('savedSetsList');
            if (container) {
                container.innerHTML = '<div class="text-muted text-center py-3">Ошибка загрузки наборов</div>';
            }
        });
}

function loadSet(setId) {
    fetch(`/analytics/selection/load-set/${setId}/`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                window.selectedItems = data.selected_items;
                selectedItemsNames = {};
                data.items.forEach(item => {
                    selectedItemsNames[item.key] = item.name;
                });
                updateSelectedItemsUI();
                
                document.querySelectorAll('.tree-checkbox').forEach(cb => {
                    const key = `${cb.dataset.type}_${cb.dataset.id}`;
                    cb.checked = window.selectedItems.includes(key);
                });
                
                bootstrap.Modal.getInstance(document.getElementById('loadSetModal')).hide();
                alert(`Набор загружен: ${data.count} элементов`);
            }
        });
}

function deleteSet(setId) {
    console.log('deleteSet called with setId:', setId);
    if (confirm('Удалить сохраненный набор?')) {
        fetch(`/analytics/selection/delete-set/${setId}/`, {
            method: 'POST',
            headers: {'X-CSRFToken': getCookie('csrftoken')}
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                window.location.href = '/analytics/analysis/';
            } else {
                alert('Ошибка удаления');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Ошибка сети');
        });
    }
}
// selection.js - управление выбранными элементами

// Используем window.selectedItems как единое хранилище
window.selectedItems = window.selectedItems || [];
let selectedItemsNames = {};

function updateSelectedItemsUI() {
    const container = document.getElementById('selectedItemsList');
    const count = window.selectedItems.length;
    const countSpan = document.getElementById('selectedCount');
    
    if (countSpan) {
        countSpan.innerHTML = `${count} элемент${getDeclension(count)}`;
    }
    
    if (!container) return;
    
    if (count === 0) {
        container.innerHTML = '<div class="text-muted text-center mt-3">Нет выбранных элементов</div>';
        return;
    }
    
    let html = '';
    window.selectedItems.forEach(key => {
        const [type, id] = key.split('_');
        const name = selectedItemsNames[key] || `${type} ${id}`;
        const displayName = name.length > 50 ? name.substring(0, 47) + '...' : name;
        html += `
            <div class="selected-item" data-key="${key}" title="${escapeHtml(name)}">
                <div class="selected-item-name">${escapeHtml(displayName)}</div>
                <span class="selected-item-remove" data-type="${type}" data-id="${id}">×</span>
            </div>
        `;
    });
    container.innerHTML = html;
    
    container.querySelectorAll('.selected-item-remove').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const type = btn.dataset.type;
            const id = btn.dataset.id;
            removeFromSelection(type, id);
        });
    });
}

function loadSelectedItemsNames() {
    window.selectedItems.forEach(key => {
        const [type, id] = key.split('_');
        if (!selectedItemsNames[key]) {
            fetch(`/analytics/selection/item-name/?type=${type}&id=${id}`)
                .then(response => response.json())
                .then(data => {
                    selectedItemsNames[key] = data.name;
                    updateSelectedItemsUI();
                });
        }
    });
}

function handleCheckboxChange(checkbox, type, id) {
    const key = `${type}_${id}`;
    if (checkbox.checked) {
        if (!window.selectedItems.includes(key)) {
            window.selectedItems.push(key);
            fetch(`/analytics/selection/item-name/?type=${type}&id=${id}`)
                .then(response => response.json())
                .then(data => {
                    selectedItemsNames[key] = data.name;
                    updateSelectedItemsUI();
                });
            fetch('/analytics/selection/add/', {
                method: 'POST',
                headers: {'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken')},
                body: JSON.stringify({ item_type: type, item_id: id })
            });
        }
    } else {
        const index = window.selectedItems.indexOf(key);
        if (index > -1) {
            window.selectedItems.splice(index, 1);
            delete selectedItemsNames[key];
            updateSelectedItemsUI();
            fetch('/analytics/selection/remove/', {
                method: 'POST',
                headers: {'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken')},
                body: JSON.stringify({ item_type: type, item_id: id })
            });
        }
    }
}

function removeFromSelection(type, id) {
    const key = `${type}_${id}`;
    const index = window.selectedItems.indexOf(key);
    if (index > -1) {
        window.selectedItems.splice(index, 1);
        delete selectedItemsNames[key];
        updateSelectedItemsUI();
        
        const checkbox = document.querySelector(`.tree-checkbox[data-type="${type}"][data-id="${id}"]`);
        if (checkbox) checkbox.checked = false;
        
        fetch('/analytics/selection/remove/', {
            method: 'POST',
            headers: {'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken')},
            body: JSON.stringify({ item_type: type, item_id: id })
        });
    }
}

function clearAllSelection() {
    window.selectedItems = [];
    selectedItemsNames = {};
    updateSelectedItemsUI();
    document.querySelectorAll('.tree-checkbox').forEach(cb => cb.checked = false);
    
    fetch('/analytics/selection/clear/', {
        method: 'POST',
        headers: {'X-CSRFToken': getCookie('csrftoken')}
    });
}

// Экспортируем глобально
window.handleCheckboxChange = handleCheckboxChange;
window.clearAllSelection = clearAllSelection;
window.updateSelectedItemsUI = updateSelectedItemsUI;
window.loadSelectedItemsNames = loadSelectedItemsNames;
window.removeFromSelection = removeFromSelection;
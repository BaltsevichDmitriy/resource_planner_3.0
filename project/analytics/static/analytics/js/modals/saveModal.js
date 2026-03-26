// saveModal.js - сохранение набора

function saveComparisonSet() {
    const name = document.getElementById('setName').value.trim();
    if (!name) {
        alert('Введите название набора');
        return;
    }
    
    if (window.selectedItems.length === 0) {
        alert('Нет выбранных элементов');
        return;
    }
    
    const submitBtn = document.getElementById('submitSaveSet');
    const originalText = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Сохранение...';
    
    fetch('/analytics/selection/save-set/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ 
            name: name,
            items: window.selectedItems
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const modal = bootstrap.Modal.getInstance(document.getElementById('saveSetModal'));
            if (modal) modal.hide();
            window.location.href = data.redirect_url;
        } else {
            let errorMsg = 'Ошибка сохранения';
            if (data.error) {
                if (typeof data.error === 'object') {
                    errorMsg = Object.values(data.error).flat().join('\n');
                } else {
                    errorMsg = data.error;
                }
            }
            alert(errorMsg);
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Ошибка сети. Попробуйте позже.');
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
    });
}

function initSaveFormHandler() {
    const form = document.getElementById('saveSetForm');
    if (!form) return;
    
    const newForm = form.cloneNode(true);
    form.parentNode.replaceChild(newForm, form);
    
    newForm.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const submitBtn = document.getElementById('submitSaveSet');
        if (!submitBtn) return;
        
        const nameInput = document.getElementById('id_name');
        const isPublicCheckbox = document.getElementById('id_is_public');
        
        const name = nameInput ? nameInput.value.trim() : '';
        if (!name) {
            alert('Введите название набора');
            return;
        }
        
        if (window.selectedItems.length === 0) {
            alert('Нет выбранных элементов');
            return;
        }
        
        const originalText = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Сохранение...';
        
        fetch('/analytics/selection/save-set/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({
                name: name,
                is_public: isPublicCheckbox ? isPublicCheckbox.checked : false,
                items: window.selectedItems
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const modal = bootstrap.Modal.getInstance(document.getElementById('saveSetModal'));
                if (modal) modal.hide();
                window.location.href = data.redirect_url;
            } else {
                let errorMsg = 'Ошибка сохранения';
                if (data.error) {
                    if (typeof data.error === 'object') {
                        errorMsg = Object.values(data.error).flat().join('\n');
                    } else {
                        errorMsg = data.error;
                    }
                }
                alert(errorMsg);
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalText;
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Ошибка сети. Попробуйте позже.');
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
        });
    });
}
// todo.js - все скрипты для TODO-листа

function getCookie(name) {
    let value = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                value = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return value;
}

function makeEditable(cell, field, rowId, currentValue, isTextarea) {
    const input = isTextarea ? 
        $(`<textarea class="edit-input" rows="2">`).val(currentValue) :
        $(`<input type="text" class="edit-input">`).val(currentValue);
    
    cell.empty().append(input);
    input.focus();
    
    function save() {
        const newValue = input.val();
        if (newValue !== currentValue) {
            $.ajax({
                url: `/help/todo/${rowId}/update/`,
                method: 'POST',
                headers: {'X-CSRFToken': getCookie('csrftoken')},
                data: {field: field, value: newValue},
                success: function(data) {
                    if (field === 'essence' || field === 'reason') {
                        cell.html('<div class="text-cell-content">' + (data.value || newValue).replace(/\*/g, '<em>').replace(/\\*/, '') + '</div>');
                    } else {
                        cell.html('<div class="text-cell-content">' + (data.value || newValue) + '</div>');
                    }
                    cell.data('value', newValue);
                },
                error: function(xhr) {
                    cell.html('<div class="text-cell-content">' + currentValue + '</div>');
                    alert(xhr.responseJSON?.error || 'Ошибка');
                }
            });
        } else {
            if (field === 'essence' || field === 'reason') {
                cell.html('<div class="text-cell-content">' + (currentValue || '').replace(/\*/g, '<em>') + '</div>');
            } else {
                cell.html('<div class="text-cell-content">' + (currentValue || '') + '</div>');
            }
        }
    }
    
    input.on('blur', save);
    input.on('keypress', function(e) {
        if (e.which === 13 && !isTextarea) save();
    });
}

function initTodo() {
    // Редактирование ячеек
    $('.editable-cell').click(function() {
        const $cell = $(this);
        const row = $cell.closest('tr');
        const rowId = row.data('id');
        const authorId = row.data('author');
        const currentUserId = row.data('username');
        const field = $cell.data('field');
        const currentValue = $cell.data('value') || '';
        const isTextarea = (field === 'essence' || field === 'reason' || field === 'comments');
        
        const isSuperuser = window.isSuperuser === 'True';
        if (!(isSuperuser || authorId == currentUserId)) {
            alert('Редактировать может только автор или администратор');
            return;
        }
        
        makeEditable($cell, field, rowId, currentValue, isTextarea);
    });
    
    // Обработка изменения статуса
    $('.status-select').change(function() {
        const $select = $(this);
        const row = $select.closest('tr');
        const rowId = row.data('id');
        const authorId = row.data('author');
        const currentUserId = row.data('username');
        const newStatus = $select.val();
        
        const isSuperuser = window.isSuperuser === 'True';
        if (!(isSuperuser || authorId == currentUserId)) {
            alert('Редактировать может только автор или администратор');
            $select.val(row.find('td:eq(4)').data('status'));
            return;
        }
        
        $.ajax({
            url: `/help/todo/${rowId}/update/`,
            method: 'POST',
            headers: {'X-CSRFToken': getCookie('csrftoken')},
            data: {field: 'status', value: newStatus},
            success: function(data) {
                const doneDateCell = row.find('td:eq(6)');
                if (data.done_date) {
                    doneDateCell.text(data.done_date);
                    doneDateCell.data('value', data.done_date);
                } else {
                    doneDateCell.text('');
                    doneDateCell.data('value', '');
                }
            }
        });
    });
    
    // Экспорт
    $('#exportBtn').click(function(e) {
        e.preventDefault();
        const params = new URLSearchParams(window.location.search);
        let url = '/help/todo/export/';
        if (params.toString()) {
            url += '?' + params.toString();
        }
        window.location.href = url;
    });
    
    // Импорт
    $('#importForm').submit(function(e) {
        e.preventDefault();
        const formData = new FormData(this);
        
        $.ajax({
            url: '/help/todo/import/',
            method: 'POST',
            data: formData,
            processData: false,
            contentType: false,
            headers: {'X-CSRFToken': getCookie('csrftoken')},
            success: function(data) {
                if (data.success) {
                    alert(data.message);
                    location.reload();
                } else {
                    alert('Ошибка: ' + data.error);
                }
            },
            error: function(xhr) {
                let errorMsg = 'Ошибка загрузки файла';
                if (xhr.responseJSON && xhr.responseJSON.error) {
                    errorMsg = xhr.responseJSON.error;
                }
                alert(errorMsg);
            }
        });
    });
}

$(document).ready(function() {
    initTodo();
});
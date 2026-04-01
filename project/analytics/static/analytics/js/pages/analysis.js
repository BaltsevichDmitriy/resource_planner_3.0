// analysis.js - скрипты для страницы аналитики

let defectsChart = null;
let currentPeriodKey = null;
let activePeriodKey = null;

function initChart(items) {
    if (!items || items.length === 0) {
        const chartContainer = document.getElementById('defectsChart');
        if (chartContainer) {
            chartContainer.style.display = 'none';
            const parent = chartContainer.parentElement;
            if (parent) {
                parent.innerHTML = '<div class="text-center py-5 text-muted">Нет данных для отображения</div>';
            }
        }
        return;
    }
    
    const labels = items.map(item => {
        const name = item.name;
        return name.length > 30 ? name.substring(0, 27) + '...' : name;
    });
    
    const firstPeriodKey = Object.keys(window.periodsData)[0];
    const data = items.map(item => item.periods[firstPeriodKey] || 0);
    const colors = data.map(count => count > 0 ? '#dc3545' : '#6c757d');
    
    const ctx = document.getElementById('defectsChart').getContext('2d');
    
    if (defectsChart) defectsChart.destroy();
    
    defectsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Количество дефектов',
                data: data,
                backgroundColor: colors,
                borderColor: colors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            layout: {
                    padding: {
                        top: 30    // дополнительный отступ сверху
                    }
                },
            plugins: {
                legend: { display: false
                    // position: 'top',
                    // align: 'center',
                    // offset: 220,
                    // labels: {
                    //     boxWidth: 20,
                    //     padding: 15,
                    //     font: {
                    //         size: 12
                    //     }
                    // }
                },
                
                tooltip: {
                    callbacks: {
                        afterLabel: (context) => {
                            const item = items[context.dataIndex];
                            return `Тип: ${item.type_display || item.type}`;
                        }
                    }
                },
                // Включаем отображение значений на столбцах
                datalabels: {
                    anchor: 'end',
                    align: 'top',
                    offset: -2, 
                    color: '#000000',
                    font: {
                        weight: 'bold',
                        size: 14
                    },
                    formatter: function(value, context) {
                        return value > 0 ? value : '';
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: { display: true, text: 'Количество дефектов' },
                    ticks: { stepSize: 1 }
                },
                x: {
                    ticks: { maxRotation: 45, minRotation: 45 }
                }
            }
        },
        plugins: [ChartDataLabels]  // Регистрируем плагин
    });
}

function updateChartByPeriod(periodKey) {
    if (!defectsChart) return;
    
    const items = window.analysisItems;
    const labels = items.map(item => {
        const name = item.name;
        return name.length > 30 ? name.substring(0, 27) + '...' : name;
    });
    
    let data;
    let label;
    
    if (periodKey === 'all') {
        data = items.map(item => item.all_count || 0);
        label = 'Всего дефектов';
    } else {
        data = items.map(item => item.periods[periodKey] || 0);
        label = window.periodsData[periodKey]?.name || periodKey;
    }
    
    const colors = data.map(count => count > 0 ? '#dc3545' : '#6c757d');
    
    defectsChart.data.datasets[0].data = data;
    defectsChart.data.datasets[0].label = label;
    defectsChart.data.datasets[0].backgroundColor = colors;
    defectsChart.update();
}

function showPeriodConfigModal(periodKey, periodName, dateFrom, dateTo) {
    console.log('Setting currentPeriodKey:', periodKey);  // Отладка
    currentPeriodKey = periodKey;
    
    // Преобразуем даты из YYYY-MM-DD в формат для input type="date"
    const fromInput = document.getElementById('periodConfigFrom');
    const toInput = document.getElementById('periodConfigTo');
    const nameInput = document.getElementById('periodConfigName');
    
    if (fromInput) fromInput.value = dateFrom;
    if (toInput) toInput.value = dateTo;
    if (nameInput) nameInput.value = periodName;
    
    const modal = new bootstrap.Modal(document.getElementById('periodConfigModal'));
    modal.show();
}

function savePeriodConfig() {
    if (!currentPeriodKey) return;
    
    const from = document.getElementById('periodConfigFrom').value;
    const to = document.getElementById('periodConfigTo').value;
    const name = document.getElementById('periodConfigName').value;
    
    if (from && to && name) {
        let url = new URL(window.location.href);
        
        // Сохраняем параметры текущего периода
        url.searchParams.set(`${currentPeriodKey}_from`, from);
        url.searchParams.set(`${currentPeriodKey}_to`, to);
        url.searchParams.set(`${currentPeriodKey}_name`, name);
        
        // Добавляем параметр активного периода
        url.searchParams.set('active_period', currentPeriodKey);
        
        window.location.href = url.toString();
    } else {
        alert('Заполните все поля');
    }
}

function handlePeriodClick(periodKey, element) {
    // Убираем активный класс у всех
    document.querySelectorAll('.period-header').forEach(h => h.classList.remove('active'));
    // Добавляем активный класс текущему
    element.classList.add('active');
    // Обновляем график
    updateChartByPeriod(periodKey);
}

function loadSet(setId) {
    fetch(`/analytics/selection/load-set/${setId}/`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                window.location.href = `/analytics/analysis/${setId}/`;
            } else {
                alert('Ошибка загрузки набора');
            }
        });
}

function showDefectsModal(element, event) {
    event.preventDefault();
    const type = element.dataset.type;
    const id = element.dataset.id;
    const name = element.dataset.name;
    
    document.getElementById('defectsModalTitle').innerHTML = `${name} (все дефекты)`;
    
    const modal = new bootstrap.Modal(document.getElementById('defectsModal'));
    modal.show();
    
    fetch(`/analytics/selection/item-defects/?type=${type}&id=${id}`)
        .then(response => response.json())
        .then(data => loadDefectsList(data));
}

function showDefectsModalPeriod(element, event) {
    event.preventDefault();
    
    const type = element.dataset.type;
    const id = element.dataset.id;
    const name = element.dataset.name;
    let dateFrom = element.dataset.dateFrom;
    let dateTo = element.dataset.dateTo;
    const periodKey = element.dataset.period;
    
    // Обработка "None"
    if (dateFrom === 'None' || !dateFrom) dateFrom = '';
    if (dateTo === 'None' || !dateTo) dateTo = '';
    
    // Если даты пустые, берем из window.periodsData
    if (!dateFrom && window.periodsData && window.periodsData[periodKey]) {
        dateFrom = window.periodsData[periodKey].from;
        dateTo = window.periodsData[periodKey].to;
        console.log('Using periodsData:', {periodKey, dateFrom, dateTo});
    }
    
    // Формируем название периода для заголовка
    const periodHeader = document.querySelector(`.period-header[data-period="${periodKey}"]`);
    let periodName = '';
    let dateRangeText = '';
    
    if (periodHeader) {
        periodName = periodHeader.querySelector('.period-name')?.textContent || periodKey;
        const dateRangeSpan = periodHeader.querySelector('.period-date-range');
        if (dateRangeSpan) {
            dateRangeText = dateRangeSpan.textContent;
        }
    }
    
    if (!dateRangeText && dateFrom && dateTo) {
        dateRangeText = `${formatDateForDisplay(dateFrom)} - ${formatDateForDisplay(dateTo)}`;
    }
    
    document.getElementById('defectsModalTitle').innerHTML = `${name} (${periodName}: ${dateRangeText})`;
    
    const modal = new bootstrap.Modal(document.getElementById('defectsModal'));
    modal.show();
    
    let url = `/analytics/selection/item-defects/?type=${type}&id=${id}`;
    if (dateFrom && dateTo) {
        url += `&date_from=${dateFrom}&date_to=${dateTo}`;
    }
    
    console.log('Fetch URL:', url);
    
    fetch(url)
        .then(response => response.json())
        .then(data => loadDefectsList(data));
}

function loadDefectsList(data) {
    const container = document.getElementById('defectsList');
    
    if (data.success && data.defects && data.defects.length > 0) {
        let html = '';
        data.defects.forEach(defect => {
            html += `
                <div class="defect-item" onclick="window.location.href='/defects/${defect.id}'">
                    <div class="d-flex justify-content-between align-items-start">
                        <div style="flex: 1;">
                            <div class="defect-date">📅 ${escapeHtml(defect.date)}</div>
                            <div class="defect-description">${escapeHtml(defect.description)}</div>
                            <div class="defect-meta">
                                👤 ${escapeHtml(defect.employee)} | 
                                📍 ${escapeHtml(defect.element_name)}
                            </div>
                        </div>
                        <div class="ms-3">
                            ${defect.repair_date ? 
                                `<span class="repaired-badge repaired">✅ Устранен ${defect.repair_date}</span>` : 
                                `<span class="repaired-badge not-repaired">⏳ Не устранен</span>`
                            }
                        </div>
                    </div>
                </div>
            `;
        });
        container.innerHTML = html;
    } else {
        container.innerHTML = '<div class="text-center py-5 text-muted">Нет дефектов за выбранный период</div>';
    }
}

function formatDateForDisplay(dateStr) {
    if (!dateStr) return '';
    const parts = dateStr.split('-');
    if (parts.length === 3) {
        return `${parts[2]}.${parts[1]}.${parts[0]}`;
    }
    return dateStr;
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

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

function deleteSet(setId) {
    if (confirm('Удалить сохраненный набор?')) {
        fetch(`/analytics/selection/delete-set/${setId}/`, {
            method: 'POST',
            headers: {'X-CSRFToken': getCookie('csrftoken')}
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                // Получаем ID текущего набора из URL
                const urlMatch = window.location.pathname.match(/\/analysis\/(\d+)/);
                const currentSetId = urlMatch ? parseInt(urlMatch[1]) : null;
                
                // Если удалили текущий набор - идем на конструктор
                if (currentSetId && currentSetId === setId) {
                    window.location.href = '/analytics/analysis/';
                } else {
                    // Если удалили другой набор - перезагружаем страницу
                    window.location.reload();
                }
            } else {
                alert('Ошибка удаления');
            }
        });
    }
}

// Экспортируем функции глобально
window.initChart = initChart;
window.updateChartByPeriod = updateChartByPeriod;
window.showPeriodConfigModal = showPeriodConfigModal;
window.savePeriodConfig = savePeriodConfig;
window.handlePeriodClick = handlePeriodClick;
window.loadSet = loadSet;
window.deleteSet = deleteSet;  
window.showDefectsModal = showDefectsModal;
window.showDefectsModalPeriod = showDefectsModalPeriod;
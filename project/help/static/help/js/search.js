// help/static/help/js/search.js

let searchTimeout;
const searchInput = document.getElementById('searchInput');
const searchResults = document.getElementById('searchResults');
const treeContainer = document.getElementById('treeContainer');

if (searchInput) {
    searchInput.addEventListener('input', function() {
        clearTimeout(searchTimeout);
        const query = this.value.trim();
        
        if (query.length >= 2) {
            searchTimeout = setTimeout(() => {
                performSearch(query);
            }, 300);
        } else if (query.length === 0) {
            clearResults();
        }
    });
}

function performSearch(query) {
    fetch(`/help/search/?q=${encodeURIComponent(query)}`, {
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.results && data.results.length > 0) {
            showResults(data);
            if (treeContainer) {
                treeContainer.style.display = 'none';
            }
        } else {
            clearResults();
            if (treeContainer) {
                treeContainer.style.display = 'block';
            }
        }
    })
    .catch(error => {
        console.error('Search error:', error);
    });
}

function showResults(data) {
    if (!searchResults) return;
    
    let html = `<div class="search-results">
        <h5>Результаты поиска (${data.results.length})</h5>`;
    
    data.results.forEach(item => {
        html += `
            <div class="search-result-item">
                <a href="${item.url}">
                    <strong>${escapeHtml(item.title)}</strong>
                </a>
                <span class="badge bg-secondary">${escapeHtml(item.category)}</span>
                <p class="small text-muted mt-1">${escapeHtml(item.excerpt)}</p>
            </div>
        `;
    });
    
    html += `</div>`;
    searchResults.innerHTML = html;
}

function clearResults() {
    if (searchResults) {
        searchResults.innerHTML = '';
    }
    if (treeContainer) {
        treeContainer.style.display = 'block';
    }
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}
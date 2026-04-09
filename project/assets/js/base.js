
function updateBodyPadding() {
    const navbar = document.querySelector('.navbar');
    const secondaryNav = document.querySelector('.secondary-nav');
    let paddingTop = 0;
    
    if (navbar) {
        paddingTop += navbar.offsetHeight;
    }
    if (secondaryNav && secondaryNav.style.display !== 'none') {
        paddingTop += secondaryNav.offsetHeight;
    }
    
    document.body.style.paddingTop = paddingTop + 'px';
}

// Запускаем при загрузке
document.addEventListener('DOMContentLoaded', updateBodyPadding);

// Запускаем при изменении размера окна
window.addEventListener('resize', updateBodyPadding);

// Наблюдаем за изменениями вторичного меню (если оно появляется динамически)
const observer = new MutationObserver(updateBodyPadding);
observer.observe(document.body, { childList: true, subtree: true });


document.addEventListener('DOMContentLoaded', function() {
    const scrollBtn = document.getElementById('scrollToTopBtn');
    
    window.addEventListener('scroll', function() {
        if (window.scrollY > 300) {
            scrollBtn.classList.add('show');
        } else {
            scrollBtn.classList.remove('show');
        }
    });
    
    scrollBtn.addEventListener('click', function() {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
});
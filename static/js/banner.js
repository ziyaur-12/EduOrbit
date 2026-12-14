const banner = document.querySelector('.showcase');
const slides = banner.querySelectorAll('.slide');
const dots = banner.querySelectorAll('.dot');
const controls = banner.querySelector('.banner-controls');
let current = 0;

function showSlide(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((slide, i) => {
        slide.hidden = i !== current;
        dots[i].setAttribute('aria-current', String(i === current));
    });
}

controls.hidden = false;
dots.forEach((dot, i) => dot.addEventListener('click', () => showSlide(i)));
controls.querySelectorAll('[data-step]').forEach(button => {
    button.addEventListener('click', () => showSlide(current + Number(button.dataset.step)));
});
banner.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') showSlide(current - 1);
    if (event.key === 'ArrowRight') showSlide(current + 1);
});

let start;
const stage = banner.querySelector('.slides');
stage.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    start = event;
    stage.setPointerCapture(event.pointerId);
});
stage.addEventListener('pointercancel', () => { start = null; });
stage.addEventListener('pointerup', event => {
    if (!start || start.pointerId !== event.pointerId) return;
    const dx = event.clientX - start.clientX;
    const dy = event.clientY - start.clientY;
    start = null;
    if (Math.abs(dx) > Math.max(42, Math.abs(dy) * 1.5)) showSlide(current + (dx < 0 ? 1 : -1));
});

const roles = document.querySelector('.roles');
const choices = roles.querySelectorAll('button');
roles.hidden = false;
roles.addEventListener('click', event => {
    const selected = event.target.closest('button');
    if (!selected) return;
    for (const button of choices) {
        const active = button === selected;
        button.setAttribute('aria-pressed', String(active));
        document.getElementById(button.getAttribute('aria-controls')).hidden = !active;
    }
});

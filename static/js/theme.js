(() => {
    const key = 'eduorbit.theme';
    const system = window.matchMedia('(prefers-color-scheme: dark)');
    const root = document.documentElement;
    const next = {system: 'light', light: 'dark', dark: 'system'};
    let preference = 'system';

    function apply(value) {
        preference = ['light', 'dark'].includes(value) ? value : 'system';
        root.dataset.theme = preference === 'system'
            ? (system.matches ? 'dark' : 'light') : preference;
        root.dataset.preference = preference;
        const picker = document.getElementById('theme');
        if (picker) {
            picker.setAttribute('aria-label', 'Theme: ' + preference + '. Switch to ' + next[preference]);
        }
    }

    // Resolve the palette before the stylesheet paints the page.
    try { preference = localStorage.getItem(key); } catch {}
    apply(preference);
    system.addEventListener('change', () => apply(preference));
    window.addEventListener('storage', event => {
        if (event.key === key || event.key === null) apply(event.newValue);
    });
    document.addEventListener('DOMContentLoaded', () => {
        const picker = document.getElementById('theme');
        apply(preference);
        picker.hidden = false;
        picker.addEventListener('click', () => {
            apply(next[preference]);
            try { localStorage.setItem(key, preference); } catch {}
        });
    });
})();

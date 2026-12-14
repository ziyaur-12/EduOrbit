(() => {
    const key = 'eduorbit.theme';
    const system = window.matchMedia('(prefers-color-scheme: dark)');
    const root = document.documentElement;
    let preference = 'system';

    function apply(value) {
        preference = ['light', 'dark'].includes(value) ? value : 'system';
        root.dataset.theme = preference === 'system'
            ? (system.matches ? 'dark' : 'light') : preference;
        root.dataset.preference = preference;
        const picker = document.getElementById('theme');
        if (picker) picker.value = preference;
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
        picker.value = preference;
        picker.parentElement.hidden = false;
        picker.addEventListener('change', () => {
            apply(picker.value);
            try { localStorage.setItem(key, preference); } catch {}
        });
    });
})();

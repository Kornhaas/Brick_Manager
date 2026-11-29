/* One explicit GET filter draft; stored/API status values remain unchanged. */
document.addEventListener('DOMContentLoaded', () => {
  const form = document.querySelector('[data-collection-filters]');
  if (!form) return;
  const spare = document.getElementById('spare-filter');
  const value = document.getElementById('spare-filter-value');
  const initial = new URLSearchParams(new FormData(form)).toString();
  const changed = () => {
    if (spare && value) value.value = spare.checked ? 'true' : 'false';
    document.getElementById('filter-draft').hidden = new URLSearchParams(new FormData(form)).toString() === initial;
  };
  form.addEventListener('input', changed);
  form.addEventListener('change', changed);
  form.addEventListener('submit', event => {
    changed();
    const feedback = document.getElementById('feedback');
    if (form.dataset.collectionFilters === 'parts' && ['saving', 'error', 'invalid'].includes(feedback?.dataset.state)) {
      event.preventDefault();
      document.getElementById('quantity-status').textContent = 'Bitte speichere offene Mengenänderungen oder korrigiere sie, bevor du die Filter anwendest.';
      document.getElementById('quantity-retry')?.focus();
    }
  });
});

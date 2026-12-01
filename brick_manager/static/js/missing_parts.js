/* Collapse groups in place; regroup through the guarded collection filter form. */
document.addEventListener('DOMContentLoaded', () => {
  const workspace = document.getElementById('missing-results');
  if (!workspace) return;
  window.addEventListener('beforeunload', event => {
    if (!['saving', 'error', 'invalid'].includes(document.getElementById('feedback')?.dataset.state)) return;
    event.preventDefault();
    event.returnValue = '';
  });
  workspace.addEventListener('click', event => {
    const switcher = event.target.closest('a[data-missing-group]');
    if (switcher) {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const form = document.getElementById('set-filter-form');
      const grouping = document.getElementById('group-filter');
      grouping.value = switcher.dataset.missingGroup;
      grouping.dispatchEvent(new Event('change', { bubbles: true }));
      form.action = switcher.href;
      form.requestSubmit();
      return;
    }
    const action = event.target.closest('[data-group-action]');
    if (!action) return;
    workspace.querySelectorAll('.missing-group').forEach(group => { group.open = action.dataset.groupAction === 'open'; });
  });
  workspace.addEventListener('quantity:saved', event => {
    const row = event.target.closest('.missing-row');
    if (!row) return;
    const missing = Math.max(0, Number(row.dataset.required) - event.detail.value);
    row.querySelector('.missing-count').textContent = String(missing);
    row.classList.toggle('is-complete', missing === 0);
    row.querySelector('.quantity-row-status').textContent = missing ? 'Gespeichert' : 'Vollständig gespeichert';
  });
});

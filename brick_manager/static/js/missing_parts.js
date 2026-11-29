/* Group navigation never submits or loses quantity inputs. */
document.addEventListener('DOMContentLoaded', () => {
  const workspace = document.getElementById('missing-results');
  if (!workspace) return;
  window.addEventListener('beforeunload', event => {
    if (!['saving', 'error', 'invalid'].includes(document.getElementById('feedback')?.dataset.state)) return;
    event.preventDefault();
    event.returnValue = '';
  });
  workspace.addEventListener('click', event => {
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

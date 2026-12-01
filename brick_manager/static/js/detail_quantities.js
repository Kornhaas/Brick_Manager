/* Typed dashboard edits: one batch in flight; keep newer user intent queued. */
document.addEventListener('DOMContentLoaded', () => {
    const table = document.getElementById('detailsTable') || document.querySelector('[data-quantity-workspace]');
    if (!table) return;
    const feedback = document.getElementById('feedback');
    const status = document.getElementById('quantity-status');
    const retry = document.getElementById('quantity-retry');
    const pending = new Map();
    const invalid = new Set();
    let busy = false;
    const keyOf = change => `${change.part_type}:${change.part_id}`;
    function report(state, message) {
        feedback.classList.remove('d-none'); feedback.dataset.state = state;
        status.textContent = message; retry.hidden = state !== 'error' || !pending.size;
    }
    async function save() {
        if (busy || !pending.size) return;
        busy = true;
        try {
            while (pending.size) {
                const batch = [...pending.values()]; pending.clear();
                report('saving', 'Änderungen werden gespeichert …');
                try {
                    const response = await fetch('/update_quantity', {
                        method: 'POST', headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({changes: batch.map(entry => entry.change)})
                    });
                    const payload = await response.json();
                    if (!response.ok) throw new Error(payload.error || 'Speichern fehlgeschlagen.');
                    if (!Array.isArray(payload.updates)) throw new Error('Die Speicherbestätigung fehlt.');
                    const updates = new Map(payload.updates.map(update => [keyOf(update), update]));
                    if (batch.some(entry => !Number.isSafeInteger(updates.get(keyOf(entry.change))?.have_quantity))) throw new Error('Die Speicherbestätigung ist unvollständig.');
                    for (const {input, change} of batch) {
                        const value = updates.get(keyOf(change)).have_quantity;
                        input.dataset.original = String(value);
                        input.dispatchEvent(new CustomEvent('quantity:saved', {bubbles: true, detail: {value}}));
                        if (!pending.has(keyOf(change)) && !invalid.has(keyOf(change)) && Number(input.value) === change.new_quantity) input.value = String(value);
                    }
                } catch (_) {
                    for (const entry of batch) {
                        const key = keyOf(entry.change);
                        if (!pending.has(key) && !invalid.has(key)) pending.set(key, entry);
                    }
                    report('error', 'Speichern fehlgeschlagen. Deine Eingaben bleiben erhalten. Bitte versuche es erneut.');
                    return;
                }
            }
            report(invalid.size ? 'invalid' : 'saved', invalid.size ? 'Nicht gespeichert: Gib eine ganze Zahl ab 0 ein.' : 'Änderungen gespeichert.');
        } finally { busy = false; }
    }
    document.addEventListener('input', event => {
        const input = event.target;
        if (!input?.matches?.('.update-quantity') || !table.contains(input)) return;
        const change = {part_id: Number(input.dataset.id), part_type: input.dataset.partType, new_quantity: Number(input.value)};
        const key = keyOf(change);
        if (!input.value.trim() || !Number.isSafeInteger(change.new_quantity) || change.new_quantity < 0) {
            invalid.add(key); pending.delete(key); input.setAttribute('aria-invalid', 'true');
            report('invalid', 'Nicht gespeichert: Gib eine ganze Zahl ab 0 ein.');
            return;
        }
        invalid.delete(key); input.setAttribute('aria-invalid', 'false');
        if (!busy && change.new_quantity === Number(input.dataset.original)) {
            if (!pending.size) report(invalid.size ? 'invalid' : 'saved', invalid.size ? 'Nicht gespeichert: Gib eine ganze Zahl ab 0 ein.' : 'Keine offenen Mengenänderungen.');
            return;
        }
        pending.set(key, {input, change}); save();
    });
    retry.addEventListener('click', save);
});

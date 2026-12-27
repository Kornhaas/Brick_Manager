/* One full sheet per download. Only explicit confirmation clears requests. */
document.addEventListener('DOMContentLoaded', () => {
    const byId = id => document.getElementById(id);
    const status = byId('marked-label-status');
    const list = byId('marked-label-list');
    const confirm = byId('marked-label-confirm');
    const cancel = byId('marked-label-cancel');
    const refresh = byId('marked-label-refresh');
    const token = document.querySelector('meta[name="warehouse-csrf"]').content;
    const sizes = [
        { format: 'avery_3474', name: 'Groß', capacity: 24, button: byId('marked-label-large') },
        { format: 'avery_3657', name: 'Klein', capacity: 40, button: byId('marked-label-small') }
    ];
    let marks = [];
    let pending = null;
    let busy = false;

    async function api(path, payload) {
        const response = await fetch('/warehouse/label-marks' + path, payload === undefined ? {} : {
            method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token },
            body: JSON.stringify(payload)
        });
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Druckanfrage fehlgeschlagen.');
        }
        return response;
    }

    function eligible(format) {
        return [
            ...marks.filter(mark => !mark.error && mark.label_format === format),
            ...marks.filter(mark => !mark.error && !mark.label_format)
        ];
    }

    function updateButtons() {
        refresh.disabled = busy || !!pending;
        list.inert = busy || !!pending;
        confirm.disabled = busy || !pending;
        confirm.textContent = pending
            ? `Druck bestätigen · ${pending.name} (${pending.marks.length})` : 'Druck bestätigen';
        cancel.hidden = !pending;
        cancel.disabled = busy;
        for (const { format, name, capacity, button } of sizes) {
            const count = eligible(format).length;
            const missing = capacity - count;
            button.textContent = missing > 0
                ? `${name} · ${count}/${capacity} · noch ${missing}`
                : `${name} drucken (${capacity}) · PDF`;
            button.disabled = busy || !!pending || missing > 0;
        }
    }

    async function run(action) {
        if (busy) return;
        busy = true;
        updateButtons();
        try { await action(); }
        catch (error) { status.textContent = error.message; }
        finally { busy = false; updateButtons(); }
    }

    async function load() {
        marks = [];
        list.replaceChildren();
        marks = (await (await api('')).json()).marks;
        for (const mark of marks) {
            const item = document.createElement('li');
            item.className = 'list-group-item d-flex flex-wrap align-items-center gap-2 px-0';
            const size = {avery_3657: 'Klein (3657)', avery_3474: 'Groß (3474)'}[mark.label_format];
            item.textContent = mark.label + ' · ' + (size || 'Größe frei') + (mark.error ? ' · ' + mark.error : '');
            const remove = document.createElement('button');
            remove.type = 'button';
            remove.textContent = 'Vormerkung entfernen';
            remove.className = 'btn btn-sm btn-outline-secondary';
            remove.addEventListener('click', () => run(async () => {
                await api('/remove', { key: mark.key, generation: mark.generation });
                await load();
            }));
            item.append(remove);
            list.append(item);
        }
        const flexible = marks.filter(mark => !mark.error && !mark.label_format).length;
        const errors = marks.filter(mark => mark.error).length;
        status.textContent = `${marks.length} vorgemerkt. ${eligible('avery_3474').length - flexible} groß, ${eligible('avery_3657').length - flexible} klein, ${flexible} mit freier Größe.`
            + (errors ? ` ${errors} fehlerhafte Vormerkungen werden ausgelassen.` : '');
    }

    async function download({ format, name, capacity }) {
        const selected = eligible(format).slice(0, capacity)
            .map(({ key, generation, fingerprint }) => ({ key, generation, fingerprint }));
        if (pending || selected.length !== capacity) return;
        status.textContent = `PDF für ${name} wird erstellt …`;
        const value = id => Number(byId(id)?.value || 0);
        const response = await api('/sheet', {
            marks: selected, label_format: format, start_position: 1,
            horizontal_offset_mm: value('label-horizontal-offset'),
            vertical_offset_mm: value('label-vertical-offset')
        });
        const url = URL.createObjectURL(await response.blob());
        const link = document.createElement('a');
        link.href = url;
        link.download = `Etiketten_${format}.pdf`;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        pending = { marks: selected, name };
        status.textContent = `Ein Bogen mit ${capacity} Etiketten erstellt. Nach Bestätigung bleiben ${marks.length - capacity} Vormerkungen übrig.`;
    }

    for (const size of sizes) {
        size.button.addEventListener('click', () => run(() => download(size)));
    }
    confirm.addEventListener('click', () => {
        if (!pending || !window.confirm(`Ist der Bogen „${pending.name}“ mit allen ${pending.marks.length} Etiketten erfolgreich gedruckt?`)) return;
        return run(async () => {
            await api('/printed', { marks: pending.marks });
            pending = null;
            await load();
        });
    });
    cancel.addEventListener('click', () => {
        pending = null;
        return run(load);
    });
    refresh.addEventListener('click', () => run(load));
    run(load);
});

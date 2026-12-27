/* Explicit warehouse reprints; download never confirms physical printing. */
document.addEventListener('DOMContentLoaded', () => {
    const status = document.getElementById('marked-label-status');
    const list = document.getElementById('marked-label-list');
    const download = document.getElementById('marked-label-download');
    const confirm = document.getElementById('marked-label-confirm');
    const refresh = document.getElementById('marked-label-refresh');
    const token = document.querySelector('meta[name="warehouse-csrf"]').content;
    let marks = []; let downloaded = [];
    async function api(path, payload) {
        const response = await fetch(`/warehouse/label-marks${path}`, payload === undefined ? {} : {
            method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token }, body: JSON.stringify(payload)
        });
        if (!response.ok) { const error = await response.json(); throw new Error(error.error || 'Druckanfrage fehlgeschlagen.'); }
        return response;
    }
    const format = document.getElementById('label-format');
    const currentFormat = () => format?.value || 'avery_3474';
    const batch = () => marks.filter(mark => !mark.label_format || mark.label_format === currentFormat());
    function updateBatch() {
        const ready = batch();
        download.disabled = !ready.length || ready.some(mark => mark.error);
        status.textContent = `${ready.length} von ${marks.length} Vormerkungen für das gewählte Format. Andere Größen separat drucken.`;
    }
    format?.addEventListener('change', () => {
        downloaded = [];
        confirm.disabled = true;
        updateBatch();
    });
    async function load() {
        downloaded = []; confirm.disabled = true;
        marks = (await (await api('')).json()).marks;
        if (format && !batch().length && marks.length) {
            format.value = marks[0].label_format;
            format.dispatchEvent(new Event('change'));
        }
        list.replaceChildren();
        for (const mark of marks) {
            const item = document.createElement('li'); item.className = 'list-group-item d-flex flex-wrap align-items-center gap-2 px-0'; const size = {avery_3657: ' · Klein (3657)', avery_3474: ' · Groß (3474)'}[mark.label_format] || '';
            item.textContent = mark.label + size + (mark.error ? ` · ${mark.error}` : ''); const remove = document.createElement('button'); remove.type = 'button'; remove.textContent = 'Vormerkung entfernen'; remove.className = 'btn btn-sm btn-outline-secondary';
            remove.addEventListener('click', async () => {
                remove.disabled = true;
                try { await api('/remove', { key: mark.key, generation: mark.generation }); await load(); }
                catch (error) { status.textContent = error.message; remove.disabled = false; }
            });
            item.append(remove); list.append(item);
        }
        updateBatch();
    }
    refresh.addEventListener('click', () => load().catch(error => { status.textContent = error.message; }));
    download.addEventListener('click', async () => {
        download.disabled = true; confirm.disabled = true; downloaded = [];
        const sheetFormat = currentFormat();
        const selected = batch().map(mark => ({ key: mark.key, generation: mark.generation, fingerprint: mark.fingerprint }));
        try {
            const value = id => Number(document.getElementById(id)?.value || 0);
            const response = await api('/sheet', { marks: selected, label_format: sheetFormat, start_position: value('label-start-position') || 1, horizontal_offset_mm: value('label-horizontal-offset'), vertical_offset_mm: value('label-vertical-offset') });
            const url = URL.createObjectURL(await response.blob()); const link = document.createElement('a'); link.href = url; link.download = 'marked_brick_labels.pdf'; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
            if (currentFormat() !== sheetFormat) return;
            downloaded = selected; confirm.disabled = false;
            status.textContent = 'PDF erstellt. Erst nach erfolgreichem Druck bestätigen; Vormerkungen bleiben bis dahin erhalten.';
        } catch (error) { status.textContent = error.message; }
        finally { download.disabled = !batch().length || batch().some(mark => mark.error); }
    });
    confirm.addEventListener('click', async () => {
        if (!downloaded.length || !window.confirm(`Sind alle ${downloaded.length} Etiketten der zuletzt erstellten PDF erfolgreich gedruckt?`)) return;
        confirm.disabled = true;
        try { await api('/printed', { marks: downloaded }); await load(); }
        catch (error) { status.textContent = error.message; }
    });
    load().catch(error => { status.textContent = error.message; });
});

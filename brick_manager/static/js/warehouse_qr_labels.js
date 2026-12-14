(() => {
    const form = document.querySelector('#qr-targets').form;
    const rows = [...form.querySelectorAll('.qr-target')];
    const search = document.querySelector('#qr-search');
    const status = document.querySelector('#qr-selection');

    function update() {
        const needle = search.value.trim().toLocaleLowerCase('de');
        let visible = 0;
        let selected = 0;
        for (const row of rows) {
            row.hidden = !row.textContent.toLocaleLowerCase('de').includes(needle);
            if (!row.hidden) visible++;
            if (row.querySelector('input').checked) selected++;
        }
        status.textContent = `${visible} angezeigt · ${selected} ausgewählt`;
        form.querySelector('[type=submit]').disabled = selected === 0;
        document.querySelector('#qr-select-visible').disabled = visible === 0;
    }

    search.addEventListener('input', update);
    form.addEventListener('change', update);
    document.querySelector('#qr-select-visible').addEventListener('click', () => {
        rows.filter(row => !row.hidden).forEach(row => row.querySelector('input').checked = true);
        update();
    });
    document.querySelector('#qr-clear').addEventListener('click', () => {
        rows.forEach(row => row.querySelector('input').checked = false);
        update();
    });
    document.querySelector('#qr-filter-tools').hidden = false;
    update();
})();

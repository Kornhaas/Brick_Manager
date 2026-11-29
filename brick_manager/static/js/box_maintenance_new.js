let editModal, deleteModal;
let currentDeleteId = null;

document.addEventListener('DOMContentLoaded', function() {
    // Initialize modals
    editModal = new bootstrap.Modal(document.getElementById('editModal'));
    deleteModal = new bootstrap.Modal(document.getElementById('deleteModal'));

    // Initialize all location selects
    loadLocations();

    // Batch label queue
    setupLabelQueue();

    // Einzelne Box handlers
    setupSingleBoxView();

    // Ortsübersicht handlers
    setupLocationOverview();

    // Ebenenübersicht handlers
    setupLevelOverview();

    // Edit and Delete handlers
    setupEditAndDelete();
});

function loadLocations() {
    fetch('/box_maintenance/filter_data')
        .then(response => response.json())
        .then(data => {
            const selects = [
                document.getElementById('location'),
                document.getElementById('locationOverviewSelect'),
                document.getElementById('levelLocationSelect')
            ];

            selects.forEach(select => {
                data.locations.forEach(location => {
                    const option = document.createElement('option');
                    option.value = location;
                    option.textContent = location;
                    select.appendChild(option);
                });
            });

            // Populate edit modal location select
            const editLocationSelect = document.getElementById('editLocation');
            data.locations.forEach(location => {
                const option = document.createElement('option');
                option.value = location;
                option.textContent = location;
                editLocationSelect.appendChild(option);
            });
        })
        .catch(error => console.error('Error loading locations:', error));
}

function setupSingleBoxView() {
    const locationSelect = document.getElementById('location');
    const levelSelect = document.getElementById('level');
    const boxSelect = document.getElementById('box');
    const form = document.getElementById('singleBoxForm');
    const generateLabelBtn = document.getElementById('generateLabelBtn');

    locationSelect.addEventListener('change', function() {
        levelSelect.disabled = true;
        boxSelect.disabled = true;
        levelSelect.innerHTML = '<option value="">Ebene auswählen</option>';
        boxSelect.innerHTML = '<option value="">Box auswählen</option>';
        generateLabelBtn.disabled = true;

        if (this.value) {
            fetch(`/box_maintenance/filter_data?location=${this.value}`)
                .then(response => response.json())
                .then(data => {
                    data.levels.forEach(level => {
                        const option = document.createElement('option');
                        option.value = level;
                        option.textContent = level;
                        levelSelect.appendChild(option);
                    });
                    levelSelect.disabled = false;
                });
        }
    });

    levelSelect.addEventListener('change', function() {
        boxSelect.disabled = true;
        boxSelect.innerHTML = '<option value="">Box auswählen</option>';
        generateLabelBtn.disabled = true;

        if (this.value && locationSelect.value) {
            fetch(`/box_maintenance/filter_data?location=${locationSelect.value}&level=${this.value}`)
                .then(response => response.json())
                .then(data => {
                    data.boxes.forEach(box => {
                        const option = document.createElement('option');
                        option.value = box;
                        option.textContent = box;
                        boxSelect.appendChild(option);
                    });
                    boxSelect.disabled = false;
                });
        }
    });

    boxSelect.addEventListener('change', function() {
        generateLabelBtn.disabled = !this.value;
    });

    form.addEventListener('submit', function(e) {
        e.preventDefault();
        const location = locationSelect.value;
        const level = levelSelect.value;
        const box = boxSelect.value;

        const container = document.getElementById('singleBoxContents');
        showLoadingSpinner(container, 'Boxinhalt wird geladen …');

        fetch(`/box_maintenance/contents?location=${location}&level=${level}&box=${box}`)
            .then(response => response.json())
            .then(data => {
                displaySingleBoxContents(data, location, level, box);
            })
            .catch(error => {
                console.error('Error loading box contents:', error);
                container.innerHTML = '<div class="alert alert-danger">Der Boxinhalt konnte nicht geladen werden. Bitte versuche es erneut.</div>';
            });
    });

    generateLabelBtn.addEventListener('click', function() {
        const location = locationSelect.value;
        const level = levelSelect.value;
        const box = boxSelect.value;

        fetch('/box_maintenance/label', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ location, level, box })
        })
        .then(response => response.blob())
        .then(blob => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `box_label_${box}.jpg`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        });
    });
}

function setupLocationOverview() {
    const viewBtn = document.getElementById('viewLocationBtn');
    viewBtn.addEventListener('click', function() {
        const location = document.getElementById('locationOverviewSelect').value;
        if (!location) return;

        const container = document.getElementById('locationOverviewContents');
        showLoadingSpinner(container, 'Ortsübersicht wird geladen …');

        fetch(`/box_maintenance/location_overview/${location}`)
            .then(response => response.json())
            .then(data => {
                displayLocationOverview(data);
            })
            .catch(error => {
                console.error('Error loading location overview:', error);
                container.innerHTML = '<div class="alert alert-danger">Die Ortsübersicht konnte nicht geladen werden. Bitte versuche es erneut.</div>';
            });
    });
}

function setupLevelOverview() {
    const locationSelect = document.getElementById('levelLocationSelect');
    const levelSelect = document.getElementById('levelLevelSelect');
    const viewBtn = document.getElementById('viewLevelBtn');

    locationSelect.addEventListener('change', function() {
        levelSelect.disabled = true;
        levelSelect.innerHTML = '<option value="">Ebene auswählen</option>';
        viewBtn.disabled = true;

        if (this.value) {
            fetch(`/box_maintenance/filter_data?location=${this.value}`)
                .then(response => response.json())
                .then(data => {
                    data.levels.forEach(level => {
                        const option = document.createElement('option');
                        option.value = level;
                        option.textContent = level;
                        levelSelect.appendChild(option);
                    });
                    levelSelect.disabled = false;
                });
        }
    });

    levelSelect.addEventListener('change', function() {
        viewBtn.disabled = !this.value;
    });

    viewBtn.addEventListener('click', function() {
        const location = locationSelect.value;
        const level = levelSelect.value;
        if (!location || !level) return;

        const container = document.getElementById('levelOverviewContents');
        showLoadingSpinner(container, 'Ebenenübersicht wird geladen …');

        fetch(`/box_maintenance/level_overview/${location}/${level}`)
            .then(response => response.json())
            .then(data => {
                displayLevelOverview(data);
            })
            .catch(error => {
                console.error('Error loading level overview:', error);
                container.innerHTML = '<div class="alert alert-danger">Die Ebenenübersicht konnte nicht geladen werden. Bitte versuche es erneut.</div>';
            });
    });
}

function displaySingleBoxContents(contents, location, level, box) {
    const container = document.getElementById('singleBoxContents');
    if (contents.length === 0) {
        const message = document.createElement('div');
        message.className = 'alert alert-info';
        message.textContent = 'Diese Box enthält keine zugeordneten Teile.';
        container.replaceChildren(message);
        return;
    }
    const card = document.createElement('div');
    card.className = 'card shadow-sm';
    const header = document.createElement('div');
    header.className = 'card-header';
    const heading = document.createElement('h5');
    heading.className = 'mb-0';
    heading.textContent = `Boxinhalt: ${location} - ${level} - ${box}`;
    header.appendChild(heading);
    const body = document.createElement('div');
    body.className = 'card-body';
    const responsive = document.createElement('div');
    responsive.className = 'table-responsive';
    const table = document.createElement('table');
    table.className = 'table table-hover';
    const tableHead = document.createElement('thead');
    const headerRow = document.createElement('tr');
    ['Bild', 'Teilenummer', 'Name', 'Kategorie', 'Aktionen'].forEach(label => {
        const cell = document.createElement('th');
        cell.textContent = label;
        headerRow.appendChild(cell);
    });
    tableHead.appendChild(headerRow);
    const tableBody = document.createElement('tbody');
    contents.forEach(part => {
        const row = document.createElement('tr');
        const imageCell = document.createElement('td');
        const image = document.createElement('img');
        image.src = part.img_url;
        image.alt = part.name;
        image.style.cssText = 'max-width: 60px; height: auto;';
        imageCell.appendChild(image);
        row.append(imageCell);
        [part.part_num, part.name, part.category].forEach(value => {
            const cell = document.createElement('td');
            cell.textContent = value;
            row.appendChild(cell);
        });
        const actions = document.createElement('td');
        [['btn-warning edit-btn', 'fas fa-edit', 'Bearbeiten'], ['btn-danger delete-btn', 'fas fa-trash', 'Löschen']].forEach(([classes, iconClass, label]) => {
            const button = document.createElement('button');
            button.className = `btn btn-sm ${classes}`;
            button.dataset.id = part.storage_id;
            button.dataset.part = part.part_num;
            if (label === 'Bearbeiten') Object.assign(button.dataset, { location, level, box });
            const icon = document.createElement('i');
            icon.className = iconClass;
            button.append(icon, document.createTextNode(` ${label}`));
            actions.appendChild(button);
        });
        row.appendChild(actions);
        tableBody.appendChild(row);
    });
    table.append(tableHead, tableBody);
    responsive.appendChild(table);
    body.appendChild(responsive);
    card.append(header, body);
    container.replaceChildren(card);

    // Attach event listeners to edit/delete buttons
    attachActionButtons();
}

function displayLocationOverview(boxes) {
    const container = document.getElementById('locationOverviewContents');
    if (boxes.length === 0) {
        container.innerHTML = '<div class="alert alert-info">An diesem Ort wurden keine Boxen gefunden.</div>';
        return;
    }

    let html = `
        <div class="card shadow-sm">
            <div class="card-header">
                <h5 class="mb-0">Boxen am Ort: ${boxes[0].location}</h5>
            </div>
            <div class="card-body">
                <div class="row">
    `;

    boxes.forEach(box => {
        const multiplePartsHtml = box.part_count > 1
            ? `<span class="badge bg-warning text-dark position-absolute top-0 end-0 m-2">+${box.part_count - 1} weitere</span>`
            : '';

        html += `
            <div class="col-md-4 col-lg-3 mb-3">
                <div class="card h-100 border-success box-card">
                    <div class="position-relative">
                        <img src="${box.img_url}" class="card-img-top" alt="Teilevorschau" style="height: 150px; object-fit: contain; padding: 10px;">
                        ${multiplePartsHtml}
                    </div>
                    <div class="card-body">
                        <h6 class="card-title"><i class="fas fa-box"></i> Ebene ${box.level} - Box ${box.box}</h6>
                        <p class="card-text">
                            <span class="badge bg-success">${box.part_count} ${box.part_count === 1 ? 'Teil' : 'Teile'}</span>
                        </p>
                        <button class="btn btn-sm btn-primary view-box-btn"
                                data-location="${box.location}"
                                data-level="${box.level}"
                                data-box="${box.box}">
                            Details ansehen
                        </button>
                    </div>
                </div>
            </div>
        `;
    });

    html += `
                </div>
            </div>
        </div>
    `;

    container.innerHTML = html;

    // Attach click handlers to view buttons
    document.querySelectorAll('.view-box-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const location = this.dataset.location;
            const level = this.dataset.level;
            const box = this.dataset.box;

            // Switch to single box tab and load contents
            document.getElementById('single-box-tab').click();
            document.getElementById('location').value = location;
            document.getElementById('location').dispatchEvent(new Event('change'));

            setTimeout(() => {
                document.getElementById('level').value = level;
                document.getElementById('level').dispatchEvent(new Event('change'));

                setTimeout(() => {
                    document.getElementById('box').value = box;
                    document.getElementById('singleBoxForm').dispatchEvent(new Event('submit'));
                }, 300);
            }, 300);
        });
    });
}

function displayLevelOverview(boxes) {
    const container = document.getElementById('levelOverviewContents');
    if (boxes.length === 0) {
        container.innerHTML = '<div class="alert alert-info">Auf dieser Ebene wurden keine Boxen gefunden.</div>';
        return;
    }

    let html = `
        <div class="card shadow-sm">
            <div class="card-header">
                <h5 class="mb-0">Boxes in ${boxes[0].location} - Ebene ${boxes[0].level}</h5>
            </div>
            <div class="card-body">
                <div class="row">
    `;

    boxes.forEach(box => {
        const multiplePartsHtml = box.part_count > 1
            ? `<span class="badge bg-warning text-dark position-absolute top-0 end-0 m-2">+${box.part_count - 1} weitere</span>`
            : '';

        html += `
            <div class="col-md-3 col-lg-2 mb-3">
                <div class="card h-100 border-info box-card">
                    <div class="position-relative">
                        <img src="${box.img_url}" class="card-img-top" alt="Teilevorschau" style="height: 120px; object-fit: contain; padding: 10px;">
                        ${multiplePartsHtml}
                    </div>
                    <div class="card-body text-center">
                        <h5 class="card-title"><i class="fas fa-box"></i> Box ${box.box}</h5>
                        <p class="card-text">
                            <span class="badge bg-info">${box.part_count} ${box.part_count === 1 ? 'Teil' : 'Teile'}</span>
                        </p>
                        <button class="btn btn-sm btn-primary view-box-btn"
                                data-location="${box.location}"
                                data-level="${box.level}"
                                data-box="${box.box}">
                            Details ansehen
                        </button>
                    </div>
                </div>
            </div>
        `;
    });

    html += `
                </div>
            </div>
        </div>
    `;

    container.innerHTML = html;

    // Attach click handlers
    document.querySelectorAll('.view-box-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const location = this.dataset.location;
            const level = this.dataset.level;
            const box = this.dataset.box;

            document.getElementById('single-box-tab').click();
            document.getElementById('location').value = location;
            document.getElementById('location').dispatchEvent(new Event('change'));

            setTimeout(() => {
                document.getElementById('level').value = level;
                document.getElementById('level').dispatchEvent(new Event('change'));

                setTimeout(() => {
                    document.getElementById('box').value = box;
                    document.getElementById('singleBoxForm').dispatchEvent(new Event('submit'));
                }, 300);
            }, 300);
        });
    });
}

function attachActionButtons() {
    document.querySelectorAll('.edit-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const storageId = this.dataset.id;
            const partNum = this.dataset.part;
            const location = this.dataset.location;
            const level = this.dataset.level;
            const box = this.dataset.box;

            document.getElementById('editStorageId').value = storageId;
            document.getElementById('editPartNum').value = partNum;
            document.getElementById('editPartNumDisplay').value = partNum;
            document.getElementById('editLocation').value = location;
            document.getElementById('editLevel').value = level;
            document.getElementById('editBox').value = box;

            editModal.show();
        });
    });

    document.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            currentDeleteId = this.dataset.id;
            document.getElementById('deletePartNum').textContent = this.dataset.part;
            deleteModal.show();
        });
    });
}

function setupEditAndDelete() {
    document.getElementById('saveEditBtn').addEventListener('click', function() {
        const storageId = document.getElementById('editStorageId').value;
        const location = document.getElementById('editLocation').value;
        const level = document.getElementById('editLevel').value;
        const box = document.getElementById('editBox').value;

        fetch('/box_maintenance/update_part_location', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                storage_id: storageId,
                location: location,
                level: level,
                box: box
            })
        })
        .then(response => response.json())
        .then(data => {
            editModal.hide();
            alert('Lagerort aktualisiert.');
            // Refresh current view
            document.getElementById('singleBoxForm').dispatchEvent(new Event('submit'));
        })
        .catch(error => {
            console.error('Error updating location:', error);
            alert('Der Lagerort konnte nicht aktualisiert werden.');
        });
    });

    document.getElementById('confirmDeleteBtn').addEventListener('click', function() {
        fetch(`/box_maintenance/delete_part/${currentDeleteId}`, {
            method: 'DELETE'
        })
        .then(response => response.json())
        .then(data => {
            deleteModal.hide();
            alert('Lagerortzuordnung für das Teil entfernt.');
            // Refresh current view
            document.getElementById('singleBoxForm').dispatchEvent(new Event('submit'));
        })
        .catch(error => {
            console.error('Error deleting part:', error);
            alert('Die Lagerortzuordnung konnte nicht entfernt werden.');
        });
    });
}

function showLoadingSpinner(container, message = 'Wird geladen …') {
    container.innerHTML = `
        <div class="text-center py-5">
            <div class="spinner-border text-primary" role="status" style="width: 3rem; height: 3rem;">
                <span class="visually-hidden">Wird geladen …</span>
            </div>
            <p class="mt-3 text-muted">${message}</p>
        </div>
    `;
}

function setupLabelQueue() {
    const queueBody = document.getElementById('label-queue-body');
    const message = document.getElementById('label-queue-message');
    const progress = document.getElementById('label-sheet-progress');
    const startPosition = document.getElementById('label-start-position');
    const labelFormat = document.getElementById('label-format');
    const labelFormatDescription = document.getElementById('label-format-description');
    const horizontalOffset = document.getElementById('label-horizontal-offset');
    const verticalOffset = document.getElementById('label-vertical-offset');
    const selectMissingButton = document.getElementById('select-missing-labels');
    const selectAllDisplayedButton = document.getElementById('select-all-displayed');
    const clearSelectionButton = document.getElementById('clear-label-selection');
    const generateButton = document.getElementById('generate-label-sheet');
    const confirmButton = document.getElementById('confirm-label-sheet');
    const locationFilter = document.getElementById('label-location-filter');
    const levelFilter = document.getElementById('label-level-filter');
    const boxFilter = document.getElementById('label-box-filter');
    const statusFilter = document.getElementById('label-status-filter');
    let boxes = [];
    let downloadedBoxes = [];

    const formats = {
        avery_3474: { capacity: 24, description: 'Avery 3474: 24 Etiketten pro A4-Bogen (70 × 37 mm).' },
        avery_3657: { capacity: 40, description: 'Avery Zweckform 3657: 40 Etiketten pro A4-Bogen (48,5 × 25,4 mm).' }
    };

    function currentFormat() {
        return formats[labelFormat.value] || formats.avery_3474;
    }

    function applyFormat() {
        const format = currentFormat();
        startPosition.max = String(format.capacity);
        if (Number(startPosition.value) > format.capacity) startPosition.value = String(format.capacity);
        labelFormatDescription.textContent = format.description;
        updateProgress();
    }

    function selectedBoxes() {
        return Array.from(queueBody.querySelectorAll('.label-queue-checkbox:checked'))
            .map(checkbox => boxes[Number(checkbox.dataset.index)]);
    }

    function boxReference(box) {
        return { location: box.location, level: box.level, box: box.box };
    }

    function updateProgress() {
        const selected = selectedBoxes().length;
        const capacity = currentFormat().capacity;
        const firstSlot = Math.max(1, Math.min(capacity, Number(startPosition.value) || 1));
        const occupiedSlots = firstSlot - 1 + selected;
        const sheets = selected ? Math.ceil(occupiedSlots / capacity) : 0;
        const remaining = selected ? (capacity - (occupiedSlots % capacity)) % capacity : capacity + 1 - firstSlot;
        progress.textContent = selected
            ? `${selected} ausgewählt · ${sheets} Bogen · ${remaining} frei auf dem letzten Bogen`
            : `${remaining} freie Positionen auf dem ersten Bogen`;
        generateButton.disabled = selected === 0;
        downloadedBoxes = [];
        confirmButton.disabled = true;
    }

    function selectNextMissingSheet() {
        const capacity = currentFormat().capacity;
        const firstSlot = Math.max(1, Math.min(capacity, Number(startPosition.value) || 1));
        let available = capacity + 1 - firstSlot;
        queueBody.querySelectorAll('.label-queue-checkbox').forEach(checkbox => {
            const box = boxes[Number(checkbox.dataset.index)];
            const visible = !checkbox.closest('tr').hidden;
            checkbox.checked = visible && !box.label_printed && available > 0;
            if (checkbox.checked) available -= 1;
        });
        updateProgress();
    }

    function selectAllDisplayed() {
        queueBody.querySelectorAll('.label-queue-checkbox').forEach(checkbox => {
            checkbox.checked = !checkbox.closest('tr').hidden;
        });
        updateProgress();
    }

    function clearSelection() {
        queueBody.querySelectorAll('.label-queue-checkbox').forEach(checkbox => {
            checkbox.checked = false;
        });
        updateProgress();
    }

    function populateFilter(select, values, emptyLabel) {
        select.replaceChildren();
        const emptyOption = document.createElement('option');
        emptyOption.value = '';
        emptyOption.textContent = emptyLabel;
        select.appendChild(emptyOption);
        [...new Set(values)].sort((left, right) =>
            left.localeCompare(right, undefined, { numeric: true })
        ).forEach(value => {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = value;
            select.appendChild(option);
        });
    }

    function applyFilters() {
        const location = locationFilter.value;
        const level = levelFilter.value;
        const boxSearch = boxFilter.value.trim().toLowerCase();
        const status = statusFilter.value;
        let visibleCount = 0;
        let visibleMissingCount = 0;

        queueBody.querySelectorAll('tr').forEach(row => {
            const box = boxes[Number(row.dataset.index)];
            const matches = (!location || box.location === location) &&
                (!level || box.level === level) &&
                (!boxSearch || box.box.toLowerCase().includes(boxSearch)) &&
                (!status || (status === 'printed') === box.label_printed);
            row.hidden = !matches;
            if (matches) {
                visibleCount += 1;
                if (!box.label_printed) visibleMissingCount += 1;
            }
        });
        message.className = `alert ${visibleMissingCount ? 'alert-warning' : 'alert-success'} mt-3 mb-0`;
        message.textContent = `${visibleCount} von ${boxes.length} Boxen angezeigt · ${visibleMissingCount} Etiketten fehlen.`;
        updateProgress();
    }

    function renderQueue() {
        queueBody.replaceChildren();
        boxes.forEach((box, index) => {
            const row = document.createElement('tr');
            row.dataset.index = index;
            const checkboxCell = document.createElement('td');
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.className = 'form-check-input label-queue-checkbox';
            checkbox.dataset.index = index;
            checkbox.checked = false;
            checkbox.setAttribute('aria-label', `Etikett für Box ${box.box} drucken`);
            checkbox.addEventListener('change', updateProgress);
            checkboxCell.appendChild(checkbox);
            row.appendChild(checkboxCell);

            [box.location, box.level, box.box, box.part_count].forEach(value => {
                const cell = document.createElement('td');
                cell.textContent = value;
                row.appendChild(cell);
            });
            const statusCell = document.createElement('td');
            const badge = document.createElement('span');
            badge.className = box.label_printed ? 'badge text-bg-success' : 'badge text-bg-warning';
            badge.textContent = box.label_printed ? 'Gedruckt' : 'Fehlt';
            statusCell.appendChild(badge);
            row.appendChild(statusCell);
            queueBody.appendChild(row);
        });
        populateFilter(locationFilter, boxes.map(box => box.location), 'Alle Orte');
        populateFilter(levelFilter, boxes.map(box => box.level), 'Alle Ebenen');
        applyFilters();
    }

    function loadQueue() {
        fetch('/box_maintenance/label_queue')
            .then(response => {
                if (!response.ok) throw new Error('Etikettenliste konnte nicht geladen werden.');
                return response.json();
            })
            .then(data => {
                boxes = data.boxes.filter(box =>
                    ['location', 'level', 'box'].every(field =>
                        typeof box[field] === 'string' && box[field].trim() !== ''
                    )
                );
                renderQueue();
            })
            .catch(error => {
                message.className = 'alert alert-danger mt-3 mb-0';
                message.textContent = BrickUI.message(error.message, error.message === 'Failed to fetch' ? 'Die Verbindung ist fehlgeschlagen. Bitte versuche es erneut.' : 'Der Etikettenvorgang konnte nicht abgeschlossen werden. Bitte prüfe die Auswahl und versuche es erneut.');
            });
    }

    selectMissingButton.addEventListener('click', selectNextMissingSheet);
    selectAllDisplayedButton.addEventListener('click', selectAllDisplayed);
    clearSelectionButton.addEventListener('click', clearSelection);
    startPosition.addEventListener('change', updateProgress);
    labelFormat.addEventListener('change', applyFormat);
    [locationFilter, levelFilter, statusFilter].forEach(filter =>
        filter.addEventListener('change', applyFilters)
    );
    boxFilter.addEventListener('input', applyFilters);

    document.getElementById('download-cut-lines')?.addEventListener('click', function() {
        if (!horizontalOffset.reportValidity() || !verticalOffset.reportValidity()) return;
        const params = new URLSearchParams({
            label_format: labelFormat.value,
            horizontal_offset_mm: horizontalOffset.value || '0',
            vertical_offset_mm: verticalOffset.value || '0'
        });
        window.location.href = `/box_maintenance/label_sheet/cut_lines?${params}`;
    });

    generateButton.addEventListener('click', function() {
        const selected = selectedBoxes();
        const payload = {
            boxes: selected.map(boxReference),
            label_format: labelFormat.value,
            start_position: Number(startPosition.value),
            horizontal_offset_mm: Number(horizontalOffset.value),
            vertical_offset_mm: Number(verticalOffset.value)
        };
        generateButton.disabled = true;
        fetch('/box_maintenance/label_sheet', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        })
            .then(async response => {
                if (!response.ok) {
                    const contentType = response.headers.get('Content-Type') || '';
                    if (contentType.includes('application/json')) {
                        const data = await response.json();
                        if (typeof BrickUI.message(data.error) === 'string' && BrickUI.message(data.error)) {
                            throw new Error(BrickUI.message(data.error));
                        }
                    }
                    throw new Error('Etikettenbogen konnte nicht erstellt werden.');
                }
                return response.blob();
            })
            .then(blob => {
                const url = URL.createObjectURL(blob);
                const link = document.createElement('a');
                link.href = url;
                link.download = `${payload.label_format}_box_labels_x${payload.horizontal_offset_mm}_y${payload.vertical_offset_mm}.pdf`;
                link.click();
                URL.revokeObjectURL(url);
                downloadedBoxes = selected.map(boxReference);
                confirmButton.disabled = false;
                message.className = 'alert alert-info mt-3 mb-0';
                message.textContent = 'PDF geladen. Erst nach erfolgreichem Druck bestätigen.';
            })
            .catch(error => {
                message.className = 'alert alert-danger mt-3 mb-0';
                message.textContent = BrickUI.message(error.message, error.message === 'Failed to fetch' ? 'Die Verbindung ist fehlgeschlagen. Bitte versuche es erneut.' : 'Der Etikettenvorgang konnte nicht abgeschlossen werden. Bitte prüfe die Auswahl und versuche es erneut.');
            })
            .finally(() => {
                generateButton.disabled = selectedBoxes().length === 0;
            });
    });

    confirmButton.addEventListener('click', function() {
        if (!downloadedBoxes.length || !confirm('Wurden alle ausgewählten Etiketten erfolgreich gedruckt?')) return;
        fetch('/box_maintenance/label_sheet/printed', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ boxes: downloadedBoxes })
        })
            .then(response => {
                if (!response.ok) throw new Error('Der erfolgreiche Druck konnte nicht bestätigt werden.');
                return response.json();
            })
            .then(loadQueue)
            .catch(error => {
                message.className = 'alert alert-danger mt-3 mb-0';
                message.textContent = BrickUI.message(error.message, error.message === 'Failed to fetch' ? 'Die Verbindung ist fehlgeschlagen. Bitte versuche es erneut.' : 'Der Etikettenvorgang konnte nicht abgeschlossen werden. Bitte prüfe die Auswahl und versuche es erneut.');
            });
    });

    applyFormat();
    loadQueue();
}

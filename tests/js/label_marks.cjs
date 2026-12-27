const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const vm = require('node:vm');

function rows(count, label_format) {
    return Array.from({length: count}, (_, i) => ({
        label_format, key: (label_format || 'free') + i, generation: 'g', fingerprint: 'f'
    }));
}

async function setup(marks) {
    const element = () => ({
        addEventListener(event, callback) { this[event] = callback; },
        append() {}, replaceChildren() {}, click() {}
    });
    const nodes = {};
    const document = {
        ...element(), createElement: element, querySelector: () => ({content: 'test'}),
        getElementById: id => nodes[id] ??= element()
    };
    document.getElementById('label-start-position').value = '17';
    document.getElementById('label-horizontal-offset').value = '1.5';
    const requests = [];
    const fetch = async (path, options) => {
        if (options.body) {
            const payload = JSON.parse(options.body);
            requests.push([path, payload]);
            if (path.endsWith('/printed')) {
                const keys = new Set(payload.marks.map(m => m.key));
                marks = marks.filter(m => !keys.has(m.key));
            }
        }
        return {ok: true, json: async () => ({marks}), blob: async () => new Blob()};
    };
    vm.runInNewContext(readFileSync('brick_manager/static/js/label_marks.js','utf8'),
        {document, fetch, window: {confirm: () => true}, URL, setTimeout: fn => fn()});
    document.DOMContentLoaded();
    await new Promise(resolve => setImmediate(resolve));
    const button = name => nodes['marked-label-' + name];
    return {requests, large:button('large'), small:button('small'), confirm:button('confirm'), cancel:button('cancel')};
}

test('one sheet prioritizes fixed sizes, confirms exactly its snapshot and keeps the remainder', async () => {
    const {requests, large, small, confirm} = await setup([
        ...rows(27), ...rows(19,'avery_3474'), ...rows(17,'avery_3657')
    ]);
    assert.equal(small.disabled,false);
    await large.click();
    const sheet = requests[0][1];
    assert.equal(sheet.start_position,1);
    assert.equal(sheet.horizontal_offset_mm,1.5);
    assert.equal(sheet.label_format,'avery_3474');
    assert.equal(sheet.marks.length,24);
    assert.equal(sheet.marks[18].key,'avery_347418');
    assert.equal(sheet.marks[23].key,'free4');
    assert.equal(small.disabled,true);
    await confirm.click();
    assert.equal(requests[1][0],'/warehouse/label-marks/printed');
    assert.deepEqual(requests[1][1].marks,sheet.marks);
    assert.equal(large.disabled,true);
    assert.equal(small.disabled,true);
    assert.match(small.textContent,/39\/40/);
});

test('cancel keeps requests and allows choosing another full sheet', async () => {
    const {requests, small, large, confirm, cancel} = await setup(rows(41));
    await small.click();
    assert.equal(requests[0][1].marks.length,40);
    assert.equal(requests[0][1].label_format,'avery_3657');
    await cancel.click();
    assert.equal(confirm.disabled,true);
    await large.click();
    assert.equal(requests[1][0],'/warehouse/label-marks/sheet');
    assert.equal(requests[1][1].marks[0].key,'free0');
});

test('two full sheets have disjoint selections, invalid entries do not fill gaps', async () => {
    const {requests, large, small, confirm} = await setup([
        {error:'invalid',key:'bad'}, ...rows(48,'avery_3474'), ...rows(39,'avery_3657')
    ]);
    assert.equal(small.disabled,true);
    await large.click();
    await confirm.click();
    await large.click();
    assert.equal(requests[2][1].marks[0].key,'avery_347424');
    await confirm.click();
    assert.equal(large.disabled,true);
    assert.equal(small.disabled,true);
});

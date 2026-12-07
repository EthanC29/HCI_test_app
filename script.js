'use strict';
// Experiment configuration (diameters in physical millimetres).
const TARGET_SIZES_MM = [5, 7.5, 10, 15, 20, 25, 30];
const NUMBER_OF_SETS = 5, TARGETS_PER_SET = 20, PRACTICE_TARGETS = 10, PRACTICE_SIZE_MM = 15;
const $ = id => document.getElementById(id);
const arena = $('arena'), target = $('target');
const fields = ['experiment_id', 'participant_id', 'input_method', 'device_type', 'session_number', 'experiment_datetime', 'pixels_per_mm', 'screen_width_px', 'screen_height_px', 'set_number', 'target_number', 'attempt_number', 'target_diameter_mm', 'target_diameter_px', 'target_x_px', 'target_y_px', 'average_target_distance_mm', 'selection_x_px', 'selection_y_px', 'appearance_timestamp', 'selection_timestamp', 'elapsed_time_ms', 'successful_selection', 'distance_from_center_mm', 'miss_distance_mm', 'task_completion_time_ms', 'set_elapsed_time_ms', 'set_completion_time_ms', 'experiment_active_elapsed_ms', 'experiment_completion_time_ms', 'pointer_type'];
const storageKey = 'hci-results-v1';
let rows = [], storageOK = true;
try { rows = JSON.parse(localStorage.getItem(storageKey) || '[]'); if (!Array.isArray(rows)) throw Error('Invalid stored data'); } catch (e) { rows = []; storageOK = false; }
let run, active = false, barWidth = 190;
function show(id) { for (const s of document.querySelectorAll('main > section')) s.hidden = s.id !== id; }
function status(s) { $('status').textContent = s; }
function persist() { try { localStorage.setItem(storageKey, JSON.stringify(rows)); return true; } catch (e) { storageOK = false; return false; } }
function shuffled(a) { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1));[a[i], a[j]] = [a[j], a[i]]; } return a; }
function round(n) { return Math.round(n * 1000) / 1000; }
function launch(practice) {
    const ppm = Number($('ppm').value), participant = $('participant').value.trim(), session = $('session').value.trim();
    if (!participant || !session || !Number.isFinite(ppm) || ppm <= 0) { status('Enter participant, session and valid calibration.'); return; }
    const sizes = practice ? [PRACTICE_SIZE_MM] : shuffled(TARGET_SIZES_MM).slice(0, NUMBER_OF_SETS);
    run = { practice, sizes, count: practice ? PRACTICE_TARGETS : TARGETS_PER_SET, set: 0, totalActive: 0, params: { experiment_id: globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}`, participant_id: participant, input_method: $('method').value, device_type: $('device').value, session_number: session, experiment_datetime: new Date().toISOString(), pixels_per_mm: ppm } };
    startSet();
}
function startSet() {
    show('arena'); run.w = arena.clientWidth; run.h = arena.clientHeight; run.d = run.sizes[run.set] * run.params.pixels_per_mm;
    if (run.d >= Math.min(run.w, run.h)) { active = false; show('params'); status('Target too large for experiment area. Check calibration.'); return; }
    run.n = 0; run.previous = null; run.distance = 0; run.setStart = performance.now(); nextTarget();
}
function nextTarget() {
    run.n++; run.attempt = 0; const r = run.d / 2; run.x = r + Math.random() * (run.w - run.d); run.y = r + Math.random() * (run.h - run.d);
    if (run.previous) run.distance += Math.hypot(run.x - run.previous.x, run.y - run.previous.y) / run.params.pixels_per_mm;
    run.average = run.n === 1 ? 0 : run.distance / (run.n - 1); run.previous = { x: run.x, y: run.y };
    Object.assign(target.style, { width: `${run.d}px`, height: `${run.d}px`, left: `${run.x - r}px`, top: `${run.y - r}px` });
    run.appearance = new Date().toISOString(); run.t = performance.now(); active = true;
}
arena.addEventListener('pointerdown', e => {
    if (!active || !e.isPrimary || e.button !== 0) return; e.preventDefault();
    const now = performance.now(), stamp = new Date().toISOString(), rect = arena.getBoundingClientRect(), x = e.clientX - rect.left, y = e.clientY - rect.top;
    const dist = Math.hypot(x - run.x, y - run.y), mm = dist / run.params.pixels_per_mm, hit = dist <= run.d / 2, elapsed = now - run.t, setElapsed = now - run.setStart;
    const setDone = hit && run.n === run.count, done = setDone && run.set === run.sizes.length - 1; run.attempt++;
    if (!run.practice) rows.push({ ...run.params, screen_width_px: run.w, screen_height_px: run.h, set_number: run.set + 1, target_number: run.n, attempt_number: run.attempt, target_diameter_mm: run.sizes[run.set], target_diameter_px: round(run.d), target_x_px: round(run.x), target_y_px: round(run.h - run.y), average_target_distance_mm: round(run.average), selection_x_px: round(x), selection_y_px: round(run.h - y), appearance_timestamp: run.appearance, selection_timestamp: stamp, elapsed_time_ms: round(elapsed), successful_selection: Number(hit), distance_from_center_mm: round(mm), miss_distance_mm: hit ? '' : round(mm), task_completion_time_ms: hit ? round(elapsed) : '', set_elapsed_time_ms: round(setElapsed), set_completion_time_ms: setDone ? round(setElapsed) : '', experiment_active_elapsed_ms: round(run.totalActive + setElapsed), experiment_completion_time_ms: done ? round(run.totalActive + setElapsed) : '', pointer_type: e.pointerType });
    if (!hit) return; if (!setDone) { nextTarget(); return; }
    active = false; run.totalActive += setElapsed; if (!run.practice) persist();
    if (done) { show('params'); status(run.practice ? 'Practice completed.' : `Experiment completed. Export CSV now.${storageOK ? '' : ' Browser storage unavailable; do not close this page.'}`); } else { $('message').textContent = `Set ${run.set + 1} of ${run.sizes.length} completed`; run.set++; show('interim'); }
});
$('continue').onclick = startSet; $('start').onclick = () => launch(false); $('test').onclick = () => launch(true);
$('calibrate').onclick = () => { show('calibration'); const p = Number($('ppm').value); if (p > 0) barWidth = p * 50; drawBar(); };
function drawBar() { barWidth = Math.max(10, Math.min(barWidth, $('calibration').clientWidth - 40)); $('bar').style.width = `${barWidth}px`; }
$('adjust').onclick = e => { if (e.target.dataset.d) { barWidth += Number(e.target.dataset.d); drawBar(); } };
$('savecal').onclick = () => { $('ppm').value = barWidth / 50; show('params'); };
function csvCell(v) { let s = String(v ?? ''); if (typeof v === 'string' && /^[=+\-@\t\r]/.test(s)) s = "'" + s; return '"' + s.replaceAll('"', '""') + '"'; }
$('export').onclick = () => { if (!rows.length) { status('No recorded results yet.'); return; } const csv = [fields.join(','), ...rows.map(r => fields.map(f => csvCell(r[f])).join(','))].join('\r\n'); const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' })); const a = document.createElement('a'); a.href = url; a.download = 'experiment_results.csv'; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 30000); status('CSV export requested. Check your Downloads or Files app.'); };
$('purge').onclick = () => {

    if (!rows.length) {
        status('No recorded data to purge.');
        return;
    }

    const confirmed = confirm(
        `Are you sure you want to permanently delete all ${rows.length} recorded attempts?`
    );

    if (!confirmed) {
        return;
    }

    try {
        localStorage.removeItem(storageKey);
        rows.length = 0;

        status('All recorded experiment data has been purged.');

    } catch (error) {
        status('Unable to purge stored data.');
    }
};
window.addEventListener('resize', () => { if (active && (arena.clientWidth !== run.w || arena.clientHeight !== run.h)) { active = false; if (!run.practice) persist(); show('params'); status('Experiment interrupted by screen size change. Partial recorded data retained; recalibrate and restart.'); } });
status(`${rows.length} recorded attempts available for export.`);

// Load previously saved link
const linkInput = document.getElementById("customLink");

linkInput.value = localStorage.getItem("customLink") || "";

// Save link whenever it is edited
linkInput.addEventListener("input", () => {
    localStorage.setItem("customLink", linkInput.value);
});

// Open the saved link
document.getElementById("openLink").onclick = () => {

    let url = linkInput.value.trim();

    if (!url) {
        alert("Please enter a link.");
        return;
    }

    if (!/^[a-z][a-z0-9+.-]*:/i.test(url)) {
        url = "https://" + url;
    }

    try {
        const parsed = new URL(url);

        if (!["http:", "https:"].includes(parsed.protocol)) {
            throw new Error("Invalid protocol");
        }

        window.open(parsed.href, "_blank", "noopener,noreferrer");

    } catch (error) {
        alert("Please enter a valid website URL.");
    }
};
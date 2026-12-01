"use strict";

const byId = (id) => document.getElementById(id);
const labels = {
  baseline: "初始执行器",
  first_generation: "共同第一代",
  original: "原版改进器",
  updated: "更新改进器"
};
const percent = (fraction) => (fraction * 100).toLocaleString("zh-CN", { maximumFractionDigits: 1 }) + "%";
const points = (fraction) => (fraction * 100).toLocaleString("zh-CN", { maximumFractionDigits: 2, signDisplay: "exceptZero" });
const armName = (arm) => labels[arm] || arm;
const caseKey = (trace) => JSON.stringify([trace.app, trace.task]);
const instanceKey = (trace) => JSON.stringify([trace.seed, trace.repeat]);
let report;
let visibleTrace;
let stepIndex = 0;

function node(tag, value, className) {
  const item = document.createElement(tag);
  if (value !== undefined) item.textContent = value;
  if (className) item.className = className;
  return item;
}

function tableRow(body, values, accent = false) {
  const row = body.insertRow();
  if (accent) row.className = "accent";
  for (const [index, value] of values.entries()) {
    const cell = node(index === 0 ? "th" : "td", value);
    if (index === 0) cell.scope = "row";
    row.appendChild(cell);
  }
}

function renderTables() {
  const arms = byId("arms-table").tBodies[0];
  for (const row of report.summary) {
    tableRow(arms, [armName(row.arm), row.successes + " / " + row.episodes, percent(row.success_rate), row.actions, row.repeated_noops], row.arm === "updated");
  }
  const seeds = byId("seeds-table").tBodies[0];
  for (const row of report.paired) {
    tableRow(seeds, [row.seed, percent(row.original_rate), percent(row.updated_rate), points(row.delta)]);
  }
  byId("proposals").textContent = report.budget.proposals_per_branch;
  byId("cap").textContent = report.budget.step_cap;
  byId("repeats").textContent = report.budget.repeats;
  byId("diagnosis").textContent = report.budget.diagnosis_episodes_per_branch;
  byId("validation").textContent = report.budget.validation_episodes_per_branch;
  byId("mean").textContent = points(report.mean_paired_delta);
  const select = byId("proposal-seed");
  for (const run of report.runs) select.add(new Option(run.seed, run.seed));
  select.addEventListener("change", renderProposals);
  renderProposals();
}

function renderProposals() {
  const run = report.runs.find((item) => String(item.seed) === byId("proposal-seed").value);
  const results = byId("proposals-table").tBodies[0];
  results.replaceChildren();
  byId("start-id").textContent = run.original.start_id === run.updated.start_id
    ? "共同起点 " + run.original.start_id
    : "两组起点不同";
  for (const arm of ["original", "updated"]) {
    for (const trial of run[arm].trials) {
      tableRow(results, [armName(arm), trial.signal + " → " + trial.style, trial.evidence.tasks, trial.repaired + " / " + trial.regressed, trial.passed_gates ? "采纳" : "保留上版"]);
    }
  }
}

function drawPlot() {
  if (!report) return;
  const canvas = byId("plot");
  const rows = report.paired;
  const width = canvas.getBoundingClientRect().width;
  const height = Math.max(124, rows.length * 21 + 38);
  canvas.style.height = height + "px";
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  ctx.font = '11px Consolas, monospace';
  const left = Math.max(46, ...rows.map((row) => ctx.measureText("s" + row.seed).width + 10));
  const right = width - 15;
  const yEnd = height - 22;
  const rates = rows.flatMap((row) => [row.original_rate, row.updated_rate]);
  const low = Math.max(0, Math.floor((Math.min(...rates) - .015) * 10) / 10);
  const high = Math.min(1, Math.ceil((Math.max(...rates) + .015) * 10) / 10);
  const x = (rate) => left + (rate - low) / (high - low) * (right - left);
  for (let i = 0; i <= 4; i++) {
    const tick = low + (high - low) * i / 4;
    ctx.strokeStyle = "#587466";
    ctx.lineWidth = .6;
    ctx.beginPath();
    ctx.moveTo(x(tick), 6);
    ctx.lineTo(x(tick), yEnd);
    ctx.stroke();
    ctx.textAlign = "center";
    ctx.fillStyle = "#d2ddca";
    ctx.fillText(percent(tick), x(tick), height - 4);
  }
  rows.forEach((row, index) => {
    const y = 8 + (index + .5) * (yEnd - 10) / rows.length;
    ctx.textAlign = "left";
    ctx.fillStyle = "#e7ead9";
    ctx.fillText("s" + row.seed, 0, y + 4);
    const start = x(row.original_rate);
    const end = x(row.updated_rate);
    ctx.strokeStyle = "#c0c9aa";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(start, y);
    ctx.lineTo(end, y);
    ctx.stroke();
    ctx.fillStyle = "#173f35";
    ctx.strokeStyle = "#efe9d6";
    ctx.lineWidth = 1.7;
    ctx.beginPath();
    ctx.arc(start, y, 5.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#e2a271";
    ctx.beginPath();
    ctx.arc(end, y, start === end ? 2.5 : 4.2, 0, Math.PI * 2);
    ctx.fill();
  });
}

function setOptions(select, traces, key, label, preferred) {
  const items = new Map(traces.map((trace) => [key(trace), label(trace)]));
  select.replaceChildren(...Array.from(items, ([value, title]) => new Option(title, value)));
  if (items.has(preferred)) select.value = preferred;
}

function setInstances(preferred) {
  const traces = report.traces.filter((trace) => caseKey(trace) === byId("case").value);
  setOptions(byId("instance"), traces, instanceKey, (trace) => trace.seed + " / " + trace.repeat, preferred);
}

function setArms(preferred) {
  const traces = report.traces.filter((trace) => caseKey(trace) === byId("case").value && instanceKey(trace) === byId("instance").value);
  setOptions(byId("arm"), traces, (trace) => trace.arm, (trace) => armName(trace.arm), preferred);
}

function selectTrace(focusSignal = false) {
  visibleTrace = report.traces.find((trace) => caseKey(trace) === byId("case").value && instanceKey(trace) === byId("instance").value && trace.arm === byId("arm").value);
  const signalIndex = visibleTrace.steps.findIndex((step) => step.signal);
  stepIndex = focusSignal && signalIndex >= 0 ? signalIndex : 0;
  byId("trace-outcome").textContent = (visibleTrace.success ? "任务成功" : "任务失败") + " · " + visibleTrace.steps.length + " 步";
  byId("trace-outcome").classList.toggle("fail", !visibleTrace.success);
  const reasons = {
    "updated-only": "仅更新分支成功",
    "original-only": "仅原版分支成功",
    "shared-repair": "两个分支均修复",
    "residual-failure": "两个分支仍失败"
  };
  byId("selection").textContent = "选样原因 · " + (reasons[visibleTrace.selection] || visibleTrace.selection);
  renderStep();
}

function renderState(target, state, other) {
  const list = node("dl");
  for (const [title, value] of [["界面", state.screen], ["状态", state.status]]) {
    const entry = node("div");
    entry.append(node("dt", title), node("dd", value || "—"));
    list.appendChild(entry);
  }
  const controls = node("div", undefined, "chips");
  for (const control of state.controls) {
    const shared = other.controls.includes(control);
    controls.appendChild(node("span", control, shared ? "chip" : "chip changed"));
  }
  if (state.controls.length === 0) controls.append("—");
  const controlEntry = node("div");
  const controlDescription = node("dd");
  controlDescription.appendChild(controls);
  controlEntry.append(node("dt", "可见控件"), controlDescription);
  list.appendChild(controlEntry);
  target.replaceChildren(list);
}

function renderStep() {
  const steps = visibleTrace.steps;
  byId("prev").disabled = stepIndex <= 0;
  byId("next").disabled = stepIndex + 1 >= steps.length;
  byId("index").textContent = steps.length ? (stepIndex + 1) + " / " + steps.length : "0 / 0";
  if (!steps.length) {
    byId("action").textContent = "无动作记录";
    for (const key of ["intent", "before", "after", "signal"]) byId(key).replaceChildren();
    return;
  }
  const step = steps[stepIndex];
  byId("action").textContent = step.action;
  byId("intent").textContent = step.intent;
  renderState(byId("before"), step.before, step.after);
  renderState(byId("after"), step.after, step.before);
  byId("signal").classList.toggle("flag", Boolean(step.signal));
  byId("signal").textContent = step.signal ? "检测信号 · " + step.signal : "本步未记录异常信号";
}

function initReader() {
  if (!report.traces.length) throw new Error("没有可显示的执行轨迹");
  const first = report.traces.find((trace) => trace.arm === "original" && !trace.success) || report.traces[0];
  setOptions(byId("case"), report.traces, caseKey, (trace) => trace.app + " / " + trace.task, caseKey(first));
  setInstances(instanceKey(first));
  setArms(first.arm);
  selectTrace(true);
  byId("case").addEventListener("change", () => {
    const preferred = byId("arm").value;
    setInstances(byId("instance").value);
    setArms(preferred);
    selectTrace();
  });
  byId("instance").addEventListener("change", () => { setArms(byId("arm").value); selectTrace(); });
  byId("arm").addEventListener("change", () => selectTrace());
  byId("prev").addEventListener("click", () => { stepIndex--; renderStep(); });
  byId("next").addEventListener("click", () => { stepIndex++; renderStep(); });
}

async function load() {
  const status = byId("load-state");
  try {
    const response = await fetch("data/report.json");
    if (!response.ok) throw new Error("HTTP " + response.status);
    report = await response.json();
    if (report.schema_version !== 1) throw new Error("不支持的数据版本");
    renderTables();
    initReader();
    drawPlot();
    window.addEventListener("resize", drawPlot);
    document.querySelector('a[href="#seed-details"]').addEventListener("click", () => { byId("seed-details").open = true; });
    status.hidden = true;
  } catch (error) {
    status.textContent = "无法显示实验数据。请用 HTTP 打开页面，并检查 data/report.json（" + error.message + "）。";
  }
}
load();

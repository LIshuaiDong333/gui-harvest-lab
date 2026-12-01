"use strict";
async function start() {
  const response = await fetch("frames/evidence.json");
  if (!response.ok) throw new Error("加载数据失败，请重试。");
  const data = await response.json();
  const select = document.querySelector("#step");
  const names = ["初始页面", "更换集合", "按下保存", "确认写入"];
  let method = "seed";
  function render(rebuild) {
    const row = data.trials.find(r => r.record === "Reading list" && r.repeat === 1 && r.harness === method);
    const prev = Number(select.value || 0);
    if (rebuild) {
      select.replaceChildren(...row.frames.map(i => new Option(names[i], i)));
      select.value = String(Math.min(prev, row.steps.length));
    }
    const n = Number(select.value);
    const shot = document.querySelector("#shot");
    shot.src = "frames/" + method + "-" + n + ".png";
    shot.alt = "Reading list 实测截图：" + names[n];
    let note = n ? "上一步前后发生变化的画面占比 " + (row.screen_change[n - 1] * 100).toFixed(2) + "%。" : "记录当前保存在 Intake。";
    if (n === row.steps.length) note += row.passed ? " 重新加载后，记录已进入 Reference。" : " 此时策略结束。重新加载后，记录仍在 Intake。";
    document.querySelector("#caption").textContent = note;
  }
  for (const button of document.querySelectorAll("[data-method]")) {
    button.onclick = () => {
      method = button.dataset.method;
      for (const item of document.querySelectorAll("[data-method]")) item.setAttribute("aria-pressed", String(item === button));
      render(true);
    };
  }
  select.onchange = () => render(false);
  const labels = {search:"搜索", validation:"验证", test:"保留测试"};
  for (const [split, scores] of Object.entries(data.summary)) {
    const tr = document.createElement("tr");
    for (const value of [labels[split], scores.seed.passed + " / " + scores.seed.runs, scores.candidate.passed + " / " + scores.candidate.runs]) {
      const cell = document.createElement("td"); cell.textContent = value; tr.append(cell);
    }
    document.querySelector("#metrics").append(tr);
  }
  const misses = data.trials.filter(r => r.split === "test" && r.harness === "candidate" && !r.passed);
  const locked = misses.filter(r => r.fixture === "locked").length;
  document.querySelector("#test-note").textContent = "修订策略在保留测试中仍有 " + misses.length + " 次失败，其中 " + locked + " 次发生在只读记录上。";
  render(true);
}
start().catch(error => { document.querySelector("#error").textContent = error.message; });

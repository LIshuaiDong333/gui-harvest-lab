"use strict";
(async function promotionFloor() {
  const el = id => document.getElementById(id);
  function row(cells) {
    const tr = document.createElement("tr");
    for (const text of cells) tr.insertCell().textContent = text;
    return tr;
  }
  try {
    const response = await fetch("data/promotion-floor.json");
    if (!response.ok) throw new Error("门槛重放数据未加载。");
    const {runs} = await response.json();
    for (const run of runs) el("floor-seed").add(new Option(run.seed, run.seed));
    function render() {
      const floor = el("floor-choice").value;
      const seed = el("floor-seed").value;
      const cases = runs.filter(run => seed === "all" || String(run.seed) === seed);
      let wins = 0, total = 0, added = 0, lost = 0;
      const results = [], decisions = [];
      for (const run of cases) {
        const arm = run.arms[floor], accepted = arm.trials.filter(t => t.passed_gates).length;
        wins += arm.heldout.successes;
        total += arm.heldout.episodes;
        added += arm.added; lost += arm.lost;
        results.push(row([run.seed, accepted + " / " + arm.trials.length, arm.heldout.successes + " / " + arm.heldout.episodes, arm.added, arm.lost]));
        arm.trials.forEach((trial, i) => {
          decisions.push(row([run.seed + " / " + (i + 1), trial.signal ? trial.signal + " → " + trial.style : "无候选",
            trial.repaired ?? "—", trial.regressed ?? "—", trial.passed_gates ? "采纳" : "保留父代"]));
        });
      }
      el("floor-rows").replaceChildren(...results);
      el("floor-decisions").replaceChildren(...decisions);
      el("floor-impact").textContent = "留出测试成功 " + wins + " / " + total + " 次。相比原门槛，有 " + added + " 次由失败变成功，" + lost + " 次由成功变失败。";
    }
    el("floor-choice").addEventListener("change", render);
    el("floor-seed").addEventListener("change", render);
    render();
  } catch (error) {
    el("floor-impact").textContent = "门槛重放暂不可用。请打开重放数据核对。";
  }
})();

const skills = [
  { key: "solve-guide", label: "解题引导", color: "#205ca5" },
  { key: "grade-homework", label: "作业批改", color: "#24724e" },
  { key: "mistake-explanation", label: "错题讲解", color: "#a23e56" },
];
const hours = document.querySelector("#hours");
const status = document.querySelector("#status");

function chart(id, samples, series, unit = "", fixedMax = null) {
  const first = Math.floor(Date.now() / 1000) - Number(hours.value) * 3600;
  const last = Math.max(Math.floor(Date.now() / 1000), samples.at(-1)?.time ?? 0);
  const values = series.map(({value}) => samples.map(({time, metrics}) => [time, metrics ? value(metrics) : null]));
  const max = fixedMax ?? Math.max(1, ...values.flatMap(points => points.map(([, y]) => y ?? 0)));
  const x = time => 90 + Math.max(0, (time - first) / (last - first)) * 660;
  const y = v => 200 - v / max * 170;

  // Missing samples split curves; a completed zero remains visible.
  const lines = values.map((points, index) => {
    let previous = null;
    let path = "";
    for (const [t, value] of points) {
      if (value === null) { previous = null; continue; }
      path += (previous !== null && t - previous <= 30 ? "L" : "M") + x(t) + " " + y(value) + " ";
      previous = t;
    }
    const color = series[index].color;
    const latest = points.at(-1);
    const dot = latest && latest[1] !== null ? `<circle cx="${x(latest[0])}" cy="${y(latest[1])}" r="4" fill="${color}" />` : "";
    return `<path d="${path}" stroke="${color}" stroke-width="2" fill="none" />${dot}`;
  });
  const ticks = [0, max / 2, max].map(v => `<line x1="90" x2="750" y1="${y(v)}" y2="${y(v)}" stroke="#d7e2ee"/>
    <text x="4" y="${y(v) + 6}">${Number(v.toFixed(1))}${unit}</text>`);
  const timeFormat = t => new Date(t * 1000).toLocaleTimeString("zh-CN", {hour: "2-digit", minute: "2-digit"});
  const legend = series.map(({label, color}, i) => {
    const current = values[i].at(-1)?.[1];
    return `<span><svg class="key" viewBox="0 0 8 8" aria-hidden="true"><circle cx="4" cy="4" r="4" fill="${color}"/></svg>${label} ${current == null ? "缺测" : Number(current.toFixed(1)) + unit}</span>`;
  });
  document.getElementById(id).innerHTML = `
    <svg viewBox="0 0 780 240" role="img" aria-label="${series.map(s => s.label).join("、")}时间曲线">
      ${ticks.join("")}${lines.join("")}
      <text x="90" y="231">${timeFormat(first)}</text>
      <text x="690" y="231">${timeFormat(last)}</text>
    </svg><div class="legend">${legend.join("")}</div>`;
}

let newest = 0;
async function refresh() {
  const sequence = ++newest;
  try {
    const response = await fetch("/timeline?hours=" + hours.value, {signal: AbortSignal.timeout(5000)});
    if (!response.ok) throw new Error();
    const {samples, alerts} = await response.json();
    if (sequence !== newest) return;
    chart("calls", samples, skills.map(s => ({
      ...s, value: m => Object.values(m.skill_invocations[s.key]).reduce((x, y) => x + y, 0),
    })));
    chart("failure", samples, skills.map(s => ({
      ...s, value: m => {
        const {succeeded, failed} = m.skill_invocations[s.key];
        return succeeded + failed ? failed * 100 / (succeeded + failed) : null;
      },
    })), "%", 100);
    chart("latency", samples, [{label: "接口 P95", color: "#205ca5", value: m => m.http_p95_ms}]);
    chart("queue", samples, [{label: "待批改任务", color: "#24724e", value: m => m.grade_queue_depth}]);
    const latest = samples.at(-1);
    status.textContent = !latest ? "等待首个样本" :
      `${latest.ready ? "依赖就绪" : "就绪检查失败"} · ${new Date(latest.time * 1000).toLocaleString("zh-CN")}` +
      (latest.metrics?.sample_limited ? " · 高流量时仅使用最新 20000 条完成记录" : "") +
      (!latest.metrics ? " · 指标缺测" : "");
    const notices = alerts.map(({fired, recovered}) => {
      const item = document.createElement("li");
      const timestamp = value => new Date(value * 1000).toLocaleString("zh-CN");
      item.textContent = `${timestamp(fired)} 就绪连续失败${recovered ? "，恢复于 " + timestamp(recovered) : "，待处理"}`;
      return item;
    });
    if (notices.length === 0) {
      const item = document.createElement("li"); item.textContent = "暂无告警"; notices.push(item);
    }
    document.querySelector("#notices").replaceChildren(...notices);
  } catch {
    if (sequence === newest) status.textContent = "采样暂时不可用，稍后自动重试";
  }
}
hours.addEventListener("change", refresh);
setInterval(refresh, 15000);
refresh();

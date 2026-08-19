(() => {
  "use strict";
  const data = window.CANARY_DATA || [];
  const select = document.querySelector("#run-select");
  const text = value => value == null ? "—" : (typeof value === "object" ? JSON.stringify(value) : String(value));
  const badge = status => `<span class="badge ${status}">${status}</span>`;
  const escape = value => text(value).replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[char]));

  function render(run) {
    const counts = run.status_counts;
    document.querySelector("#summary-line").textContent = `PASS ${counts.PASS} / REVIEW ${counts.REVIEW} / FAIL ${counts.FAIL}`;
    document.querySelector("#comparison").textContent = `Compared with ${run.comparison_run || "no prior run"} · observed ${run.metadata.observed_at}`;
    document.querySelector("#row-count").textContent = run.row_count;
    document.querySelector("#new-count").textContent = run.diff.counts.new;
    document.querySelector("#removed-count").textContent = run.diff.counts.removed;
    document.querySelector("#changed-count").textContent = run.diff.counts.changed_rows;
    document.querySelector("#schema-count").textContent = run.diff.counts.schema;
    document.querySelector("#control").textContent = `planted ${run.control.planted} kinds / caught ${run.control.caught} / missed ${run.control.missed} / false alarms ${run.control.false_alarms}`;

    const changed = [];
    for (const item of run.diff.changed) changed.push(`<div class="diff-card"><strong>${escape(item.order_id)}</strong><span>${escape(item.field)}: ${escape(item.before)} → ${escape(item.after)}</span></div>`);
    for (const item of run.diff.schema) changed.push(`<div class="diff-card"><strong>Schema ${escape(item.kind)}</strong><span>${escape(item.before)} → ${escape(item.after)}</span></div>`);
    if (run.diff.counts.removed) changed.unshift(`<div class="diff-card"><strong>${run.diff.counts.removed} rows removed</strong><span>${escape(run.diff.removed.slice(0,8).join(", "))}${run.diff.removed.length > 8 ? "…" : ""}</span></div>`);
    document.querySelector("#diff-list").innerHTML = changed.length ? changed.join("") : '<p class="empty">No row, value, or schema change from the comparison run.</p>';

    const ordered = [...run.checks].sort((a,b) => (a.status === "PASS") - (b.status === "PASS"));
    document.querySelector("#checks-body").innerHTML = ordered.map(item => `<tr><td>${escape(item.name)}</td><td>${escape(item.expected)}</td><td>${escape(item.current)}</td><td>${escape(item.previous)}</td><td>${badge(item.status)}</td><td>${escape(item.what_to_review)}</td></tr>`).join("");
  }

  for (const run of data) {
    const option = document.createElement("option");
    option.value = run.run_id;
    option.textContent = run.run_id;
    select.append(option);
  }
  select.addEventListener("change", () => render(data.find(run => run.run_id === select.value)));
  if (data.length) {
    select.value = data[data.length - 1].run_id;
    render(data[data.length - 1]);
  }
})();


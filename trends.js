(() => {
  const section = document.querySelector("#trend");
  if (!tests.length) return;
  section.hidden = false;
  const filter = section.querySelector("select");
  const chart = section.querySelector(".bars");
  const note = section.querySelector("output");
  const attempts = tests.slice(0, 20).reverse();
  for (const topic of new Set(
    attempts.flatMap((t) => Object.keys(t.subjects || {})),
  ))
    filter.add(new Option(topic, topic));
  function draw() {
    chart.replaceChildren();
    const series = attempts
      .map((t) => ({ t, stat: filter.value ? t.subjects?.[filter.value] : t }))
      .filter((x) => x.stat?.count > 0);
    const correct = series.reduce((n, x) => n + x.stat.correct, 0);
    const count = series.reduce((n, x) => n + x.stat.count, 0);
    section.querySelector("h3").textContent = count
      ? Math.round((100 * correct) / count) +
        "% accuracy · " +
        correct +
        " of " +
        count +
        " correct"
      : "No attempts yet";
    note.textContent = "";
    for (const { t, stat } of series) {
      const pct = Math.round((100 * stat.correct) / stat.count);
      const text = [
        t.date,
        filter.value || t.topic,
        stat.correct + "/" + stat.count + " correct (" + pct + "%)",
      ].join(" · ");
      const bar = document.createElement("button");
      bar.type = "button";
      bar.setAttribute("aria-label", text);
      bar.style.setProperty("--value", pct + "%");
      bar.onclick = () => {
        for (const b of chart.children)
          b.setAttribute("aria-pressed", String(b === bar));
        note.textContent = text;
      };
      chart.append(bar);
    }
    chart.lastElementChild?.click();
  }
  filter.onchange = draw;
  draw();
})();

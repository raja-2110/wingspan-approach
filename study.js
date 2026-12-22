const query = document.querySelector("#query");
const subject = document.querySelector("#subject");
const matches = document.querySelector("#matches");
const stop = new Set(
  "what how when why is are the and a an does do in of for on to explain which".split(
    " ",
  ),
);
const tokens = (text) =>
  new Set(
    (text.toLowerCase().match(/[a-z0-9]+/g) || []).filter((t) => !stop.has(t)),
  );
const bank = QUESTION_BANK.map((q, i) => ({
  q,
  id: i + 1,
  terms: tokens([q.question, q.answer, q.explanation].join(" ")),
}));
const frequency = new Map();
for (const { terms } of bank)
  for (const t of terms) frequency.set(t, (frequency.get(t) || 0) + 1);
for (const topic of AVAILABLE_TOPICS) subject.add(new Option(topic, topic));
function search(random = false) {
  const words = tokens(query.value);
  const found = bank
    .filter(({ q }) => !subject.value || q.topic === subject.value)
    .map((item) => {
      let score = 0;
      for (const word of words)
        if (item.terms.has(word))
          score += Math.log(1 + bank.length / frequency.get(word));
      return { ...item, score };
    })
    .filter((item) => !words.size || item.score)
    .sort((a, b) => b.score - a.score);
  matches.replaceChildren();
  const shown =
    random && found.length
      ? [found[Math.floor(Math.random() * found.length)]]
      : found;
  document.querySelector("#count").textContent = found.length
    ? "Showing " + shown.length + " of " + found.length + " matches"
    : "No matches. Try another keyword or subject.";
  for (const { q, id } of shown) {
    const card = document.createElement("article");
    const tag = document.createElement("small");
    tag.textContent = q.topic + " / " + id;
    const heading = document.createElement("h3");
    heading.textContent = q.question;
    const detail = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = "Show answer";
    const answer = document.createElement("p");
    answer.textContent = q.answer + " — " + q.explanation;
    detail.append(summary, answer);
    const explain = document.createElement("button");
    explain.className = "tutor";
    explain.textContent = "Explain with AI";
    const response = document.createElement("p");
    response.setAttribute("role", "status");
    explain.onclick = async () => {
      explain.disabled = true;
      response.textContent = "Preparing explanation…";
      try {
        const res = await api("explain", { id });
        if (res.status === 401) {
          response.textContent = "Sign in via the account logbook first.";
          return;
        }
        if (!res.ok) throw Error();
        response.textContent =
          "AI study note · " +
          (await res.json()).text +
          " Verify against official references.";
      } catch {
        response.textContent =
          "AI unavailable. The original explanation is above.";
      } finally {
        explain.disabled = false;
      }
    };
    detail.append(explain, response);
    card.append(tag, heading, detail);
    matches.append(card);
  }
}
query.oninput = subject.onchange = () => search();
document.querySelector("#surprise").onclick = () => search(true);
const selected = new URLSearchParams(location.search).get("subject");
if (AVAILABLE_TOPICS.includes(selected)) subject.value = selected;
search(!subject.value);

function api(action, data) {
  return fetch("/api/" + action, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Wingspan": "1" },
    body: JSON.stringify(data),
  });
}
api("features", {})
  .then((res) => res.json())
  .then((features) => {
    if (features.tutor) {
      document.body.classList.add("with-tutor");
      document.querySelector("#mode").textContent =
        "Optional AI explanations send only the selected bank entry to OpenAI. Sign in to use them.";
    }
  })
  .catch(() => {});

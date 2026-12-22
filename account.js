const recoverPanel = document.querySelector("#recover"),
  secret = document.querySelector("#secret"),
  issue = document.querySelector("#issue"),
  restore = document.querySelector("#restore");
issue.onsubmit = (e) => {
  e.preventDefault();
  secret.textContent = "";
  call("code", Object.fromEntries(new FormData(issue)));
  issue.reset();
};
restore.onsubmit = (e) => {
  e.preventDefault();
  call("reset", Object.fromEntries(new FormData(restore)));
  restore.reset();
};
const auth = document.querySelector("#auth");
const form = document.querySelector("#entry");
const message = document.querySelector("#message");
const book = document.querySelector("#book");
const records = document.querySelector("#records");
let user, flights;
function clearView() {
  secret.textContent = "";
  recoverPanel.hidden = false;
  issue.reset();
  restore.reset();
  records.replaceChildren();
  book.hidden = true;
  auth.hidden = false;
  form.reset();
  user = null;
  flights = [];
}
async function call(action, data = {}) {
  message.textContent = "";
  try {
    const res = await fetch("/api/" + action, {
      method: "POST",
      headers: { "X-Wingspan": "1", "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      if ([401, 403].includes(res.status)) clearView();
      if (action === "list" && res.status === 401) return;
      throw Error(
        {
          400: "Check your entries and try again.",
          401: "Sign in again or check your credentials.",
          403: "Your session changed. Sign in again.",
          409: "Choose another username.",
          429: "Too many attempts. Wait one minute.",
        }[res.status] ||
          "Account service unavailable. Use the Wingspan server for account access.",
      );
    }
    const result = await res.json();
    if (action === "code") {
      secret.textContent = "Save this code now · " + result.code;
      return;
    }
    if (action === "reset") {
      message.textContent =
        "Password changed. Sign in and generate a fresh code.";
      recoverPanel.open = false;
    }
    clearView();
    auth.reset();
    if (!result.user) return;
    user = result.user;
    flights = result.flights;
    recoverPanel.hidden = true;
    book.hidden = false;
    auth.hidden = true;
    document.querySelector("#who").textContent =
      user +
      " · " +
      flights.reduce((sum, f) => sum + Number(f.hours), 0).toFixed(1) +
      " flight hours";
    for (const f of flights) {
      const row = document.createElement("article");
      const remove = document.createElement("button");
      remove.textContent = "Delete";
      remove.onclick = () => {
        if (confirm("Delete this flight?"))
          call("delete", { account: user, id: f.id });
      };
      const line = document.createElement("p");
      line.textContent = [
        f.date,
        f.aircraft,
        f.registration,
        "PIC " + f.pilot,
      ].join(" / ");
      row.append(f.route + " · " + f.hours + " h", line, remove);
      records.append(row);
    }
  } catch (err) {
    message.textContent = err.message;
    if (action === "list") clearView();
  }
}
auth.onsubmit = (e) => {
  e.preventDefault();
  call(e.submitter.value, Object.fromEntries(new FormData(auth)));
};
form.onsubmit = (e) => {
  e.preventDefault();
  call("save", { ...Object.fromEntries(new FormData(form)), account: user });
};
document.querySelector("#logout").onclick = () => call("logout");
document.querySelector("#export").onclick = () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(flights, null, 2)], { type: "application/json" }),
  );
  link.download = "account-flights.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
window.addEventListener("pageshow", () => {
  clearView();
  auth.hidden = true;
  call("list");
});

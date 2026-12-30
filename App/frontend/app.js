const API_BASE = "http://localhost:8000"; // change after deploying
const ROW_LIMIT = 50;
const $ = (id) => document.getElementById(id);

// sessionStorage survives a refresh and is cleared when the tab is closed
let history = JSON.parse(sessionStorage.getItem("history") || "[]");
let tables = {};
let busy = false;

// kept for a future feature; not sent to the API yet
function newThread() { sessionStorage.setItem("thread_id", crypto.randomUUID()); }
if (!sessionStorage.getItem("thread_id")) newThread();

function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text; // textContent prevents HTML injection
    if (className) node.className = className;
    return node;
}

function show(role, text) {
    $("empty").hidden = true;
    const node = el("div", text, "msg " + role);
    $("chat").append(node);
    $("chat").scrollTop = $("chat").scrollHeight;
    return node;
}

function save(role, text) {
    history.push({ role, text });
    sessionStorage.setItem("history", JSON.stringify(history));
}

function toText(output) {
    if (typeof output === "string") return output.replace(/\*\*/g, "");
    if (Array.isArray(output)) return output.map((b) => b.text || JSON.stringify(b)).join("\n");
    return JSON.stringify(output, null, 2);
}

async function request(path, options) {
    const res = await fetch(API_BASE + path, options);
    if (res.status === 429) throw new Error("Too many requests. Wait a minute and try again.");
    if (!res.ok) throw new Error(`The server returned an error (${res.status}). Try again.`);
    const body = await res.json();
    // your backend currently spells the key "reponse", so accept both
    if (body && body.response !== undefined) return body.response;
    if (body && body.reponse !== undefined) return body.reponse;
    return body;
}

function renderTables() {
    const term = $("search").value.trim().toLowerCase();
    const matches = Object.entries(tables).filter(([name]) => name.toLowerCase().includes(term));
    $("tables").replaceChildren(...matches.map(([name, rows]) => {
        const section = el("section");
        const title = el("h3", name);
        const shown = rows.length > ROW_LIMIT ? ` · showing ${ROW_LIMIT}` : "";
        title.append(el("small", `${rows.length.toLocaleString("en-US")} rows${shown}`));
        section.append(title);
        if (!rows.length) return section;
        const columns = Object.keys(rows[0]);
        const table = el("table");
        const head = table.createTHead().insertRow();
        columns.forEach((c) => head.append(el("th", c)));
        const body = table.createTBody();
        rows.slice(0, ROW_LIMIT).forEach((row) => {
            const tr = body.insertRow();
            columns.forEach((c) => tr.append(el("td", String(row[c] == null ? "" : row[c]))));
        });
        const wrap = el("div", undefined, "scroll");
        wrap.append(table);
        section.append(wrap);
        return section;
    }));
    if (!matches.length) $("tables").textContent = "No tables found.";
}

async function loadTables() {
    try {
        let data = await request("/all-tables");
        if (typeof data === "string") data = JSON.parse(data);
        const valid = data && !Array.isArray(data) && typeof data === "object" && Object.values(data).every(Array.isArray);
        if (!valid) throw new Error("Unexpected format: " + JSON.stringify(data).slice(0, 200));
        tables = data;
        renderTables();
    } catch (err) {
        console.error(err);
        $("tables").textContent = "Couldn't load the tables. " + err.message;
    }
}

async function ask(question) {
    if (busy || !question) return;
    busy = true;
    $("new").disabled = $("send").disabled = true;
    $("question").value = "";
    show("user", question);
    save("user", question);
    const reply = show("agent", "Thinking…");
    try {
        // /ask reads the question from a query parameter named "query"
        const url = "/ask?query=" + encodeURIComponent(question);
        const answer = toText(await request(url, { method: "POST" }));
        reply.textContent = answer;
        save("agent", answer);
        loadTables(); // the question may have added or edited rows
    } catch (err) {
        reply.textContent = err instanceof TypeError ? "Can't reach the server. Check that the API is running." : err.message;
    }
    busy = false;
    $("new").disabled = false;
    $("send").disabled = !$("question").value.trim();
}

$("form").addEventListener("submit", (e) => {
    e.preventDefault();
    ask($("question").value.trim());
});
$("question").addEventListener("input", () => { $("send").disabled = busy || !$("question").value.trim(); });
document.querySelectorAll(".example").forEach((b) => b.addEventListener("click", () => ask(b.textContent)));
$("new").addEventListener("click", () => {
    history = [];
    sessionStorage.removeItem("history");
    newThread();
    document.querySelectorAll(".msg").forEach((m) => m.remove());
    $("empty").hidden = false;
});
$("open").addEventListener("click", () => document.body.classList.remove("closed"));
$("close").addEventListener("click", () => document.body.classList.add("closed"));
$("refresh").addEventListener("click", loadTables);
$("search").addEventListener("input", renderTables);

if (window.innerWidth <= 800) document.body.classList.add("closed");
history.forEach((m) => show(m.role, m.text));
loadTables();

function confirmQuery(info) {
    const dialog = $("approval");
    $("approval-question").textContent = info.question;
    $("approval-query").textContent = info.query;
    dialog.returnValue = ""; // Escape then counts as Cancel
    dialog.showModal();
    return new Promise((resolve) => {
        dialog.addEventListener("close", () => resolve(dialog.returnValue === "yes"), { once: true });
    });
}

const sendRequest = request;
request = async function(path, options) {
    let output = await sendRequest(path, options);
    while (output && output.approval) {
        const approved = await confirmQuery(output.approval);
        output = await sendRequest("/approve", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ thread_id: output.approval.thread_id, approved }),
        });
    }
    return output;
};
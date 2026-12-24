const service = document.body.dataset.module;
const library = service === "library";
const form = document.querySelector("#query");
const { start_date: start, end_date: end } = form.elements;
const statusLine = document.querySelector("#status");
function thisYear() {
  const year = new Date().getFullYear();
  start.value = year + "-01-01";
  end.value = year + "-12-31";
  end.setCustomValidity("");
}
function syncResume() {
  const report = reportSession.read(service);
  document.querySelector("#resume").hidden = !report;
  document.querySelector("#resumePeriod").textContent = report
    ? report.start + " — " + report.end
    : "";
}
sessionStorage.removeItem("thu-query-idserial");
sessionStorage.removeItem("thu-report-owner");
if (new URLSearchParams(location.search).get("login") === "new") {
  sessionStorage.removeItem("thu-tab-session");
  for (const module of ["dining", "library"]) sessionStorage.removeItem(reportSession.key(module));
  sessionStorage.removeItem("thu-report-scope");
  history.replaceState(null, "", library ? "/?module=library" : "/");
}
thisYear();
for (const field of [start, end]) {
  const key = "thu-query-" + field.name;
  if (sessionStorage.getItem(key)) field.value = sessionStorage.getItem(key);
  field.addEventListener("input", () => {
    sessionStorage.setItem(key, field.value);
    syncResume();
  });
}
window.addEventListener("pageshow", syncResume);
document.querySelector("#year").onclick = () => {
  thisYear();
  for (const field of [start, end])
    sessionStorage.setItem("thu-query-" + field.name, field.value);
};
for (const field of [start, end])
  field.oninput = () => end.setCustomValidity("");
form.onsubmit = async (event) => {
  event.preventDefault();
  if (start.value > end.value) {
    end.setCustomValidity("结束日期须在开始日期之后");
    end.reportValidity();
    return;
  }
  const button = form.querySelector("[type=submit]");
  if (button.disabled) return;
  button.disabled = true;
  statusLine.textContent = "正在前往学校网站…";
  try {
    const data = new FormData(form);
    let key = sessionStorage.getItem("thu-tab-session");
    if (!key) {
      key = crypto.randomUUID();
      sessionStorage.setItem("thu-tab-session", key);
    }
    if (typeof window.thuDaysQuery === "function") {
      const accepted = await window.thuDaysQuery(service, start.value, end.value, key);
      if (!accepted) throw new Error("已有查询正在进行，请稍后重试。");
      return;
    }
    statusLine.textContent = "正在查询。如学校需要认证，请在新开的 Chrome 窗口完成登录。";
    data.set("session_key", key);
    const response = await fetch(library ? "/api/library" : "/api/analyze", {
      method: "POST",
      body: data,
    });
    if (!response.ok) throw new Error("查询服务暂时无法响应，请重试。");
    const result = await response.json();
    finishQuery(result, false);
  } catch (error) {
    statusLine.textContent = error.message;
  } finally {
    button.disabled = false;
  }
};

function finishQuery(result, sameTab = true) {
  if (!result.success) {
    statusLine.textContent = result.error || "查询失败，请重试。";
    return;
  }
  reportSession.save(result.report, service, result.report_scope);
  const target = library ? "/library" : "/report";
  if (sameTab) location.replace(target);
  else location.assign(target);
}

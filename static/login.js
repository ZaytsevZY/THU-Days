const service = document.body.dataset.module;
const library = service === "library";
const form = document.querySelector("#query");
const { start_date: start, end_date: end, idserial: student } = form.elements;
const statusLine = document.querySelector("#status");
function thisYear() {
  const year = new Date().getFullYear();
  start.value = year + "-01-01";
  end.value = year + "-12-31";
  end.setCustomValidity("");
}
function syncResume() {
  const sameAccount =
    !sessionStorage.getItem("thu-report-owner") ||
    student.value.trim() === sessionStorage.getItem("thu-report-owner");
  const report = sameAccount && reportSession.read(service);
  document.querySelector("#resume").hidden = !report;
  document.querySelector("#reauth").hidden =
    !sameAccount || !sessionStorage.getItem("thu-report-owner");
  document.querySelector("#resumePeriod").textContent = report
    ? report.start + " — " + report.end
    : "";
}
thisYear();
for (const field of [student, start, end]) {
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
  if (!student.value.trim()) {
    student.focus();
    return;
  }
  if (start.value > end.value) {
    end.setCustomValidity("结束日期须在开始日期之后");
    end.reportValidity();
    return;
  }
  const button = form.querySelector("[type=submit]");
  if (button.disabled) return;
  const fresh = event.submitter?.id === "reauth";
  button.disabled = true;
  document.querySelector("#reauth").disabled = true;
  statusLine.textContent =
    "正在查询。如学校需要认证，请在新开的 Chrome 窗口完成登录。";
  try {
    const data = new FormData(form);
    data.set("idserial", student.value.trim());
    let key = sessionStorage.getItem("thu-tab-session");
    if (!key) {
      key = crypto.randomUUID();
      sessionStorage.setItem("thu-tab-session", key);
    }
    data.set("session_key", key);
    data.set("reauthenticate", String(fresh));
    const response = await fetch(library ? "/api/library" : "/api/analyze", {
      method: "POST",
      body: data,
    });
    if (!response.ok) throw new Error("查询服务暂时无法响应，请重试。");
    const result = await response.json();
    if (!result.success) throw new Error(result.error || "查询失败，请重试。");
    reportSession.save(result.report, service, data.get("idserial"));
    location.assign(library ? "/library" : "/report");
  } catch (error) {
    statusLine.textContent = error.message;
  } finally {
    button.disabled = false;
    document.querySelector("#reauth").disabled = false;
  }
};

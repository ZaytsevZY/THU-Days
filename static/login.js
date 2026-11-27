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
  const report = reportSession.read();
  const resume = document.querySelector("#resume");
  resume.hidden = !report;
  document.querySelector("#loginLabel").textContent =
    report ? "重新登录并查询" : "登录并查看账单";
  document.querySelector("#resumePeriod").textContent =
    report ? report.start + " — " + report.end : "";
  const preview = document.querySelector(".example");
  preview.textContent = new URLSearchParams(location.search).get("from") === "example"
    ? "返回样例账单" : "仅预览样例";
}
thisYear();
window.addEventListener("pageshow", syncResume);
document.querySelector("#year").onclick = thisYear;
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
  button.disabled = true;
  statusLine.textContent = "请在新开的 Chrome 窗口完成清华统一身份认证。";
  try {
    const data = new FormData(form);
    data.set("idserial", student.value.trim());
    const response = await fetch("/api/analyze", {
      method: "POST",
      body: data,
    });
    if (!response.ok) throw new Error("查询服务暂时无法响应，请重试。");
    const result = await response.json();
    if (!result.success) throw new Error(result.error || "查询失败，请重试。");
    reportSession.save(result.report);
    location.assign("/report");
  } catch (error) {
    statusLine.textContent = error.message;
  } finally {
    button.disabled = false;
  }
};

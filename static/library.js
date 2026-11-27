const el = (tag, cls, txt) => {
  const n = document.createElement(tag);
  n.className = cls || "";
  if (txt !== undefined) n.textContent = txt;
  return n;
};
const $ = (id) => document.getElementById(id);
const pad = (n) => String(n).padStart(2, "0");
const sec = (time) =>
  time.split(":").reduce((sum, n) => sum * 60 + Number(n), 0);
const example = JSON.parse($("exampleData").textContent);
const report = example || reportSession.read("library");
if (report) $("period").textContent = report.start + " — " + report.end;
if (report?.rows.length) {
  document.querySelector(".layout").hidden = false;
  render(report.rows);
} else {
  $("empty").hidden = false;
  $("empty").textContent = report
    ? "所选日期内没有已使用的座位预约。"
    : "当前标签页还没有预约报告，请返回查询。";
}

function render(records) {
  function groupBy(rows, key) {
    const groups = new Map();
    for (const row of rows) {
      const value = key(row);
      if (!groups.has(value)) groups.set(value, []);
      groups.get(value).push(row);
    }
    return groups;
  }
  const ranked = (groups) =>
    [...groups].sort(
      (a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], "zh"),
    );
  const libraries = ranked(groupBy(records, (r) => r[4]));
  const [mainHall, primary] = libraries[0];
  const byDate = new Map();
  let startSum = 0;
  for (const [day, start, seat, end, hall, room, endDay] of records) {
    if (!byDate.has(day)) byDate.set(day, []);
    byDate.get(day).push([start, seat, end, hall, room, endDay]);
    startSum += sec(start);
  }
  const floors = ranked(groupBy(primary, (r) => r[5]));
  const seats = ranked(groupBy(primary, (r) => r[5] + "|" + r[2]));
  const [favKey, favRows] = seats[0];
  const [room, seat] = favKey.split("|");
  $("intro").textContent =
    (example ? "模拟样例 · " : "") +
    records.length +
    " 条已使用预约，分布在 " +
    libraries.length +
    " 个馆、" +
    byDate.size +
    " 个预约日。";
  $("stamp").textContent =
    libraries.length === 1 ? "个人座位票" : "最常预约的馆";
  $("mainHall").textContent = mainHall;
  $("hallSummary").textContent =
    libraries.length === 1
      ? "最常预约" + floors[0][0]
      : primary.length +
        " / " +
        records.length +
        " 条预约　·　占 " +
        Math.round((primary.length / records.length) * 100) +
        "%";
  $("fav").textContent = seat;
  $("favCount").textContent = room + " · 共预约 " + favRows.length + " 次";
  for (const [n, label] of [
    [new Set(primary.map((r) => r[0])).size, "预约日"],
    [primary.length, "本馆记录"],
    [seats.length, "不同座位"],
  ]) {
    const box = el("div");
    box.append(el("b", "", n), el("span", "", label));
    $("stats").append(box);
  }
  for (const [name, rows] of floors) {
    const row = el("div", "floor");
    row.append(el("span", "", name), el("b", "", rows.length + " 条"));
    $("floors").append(row);
  }
  const duration = primary.reduce(
    (sum, r) =>
      sum +
      (Date.parse(r[6]) - Date.parse(r[0])) / 1000 +
      sec(r[3]) -
      sec(r[1]),
    0,
  );
  const minutes = Math.round(duration / primary.length / 60);
  $("note").textContent =
    "本馆平均预约跨度约 " +
    Math.floor(minutes / 60) +
    " 小时 " +
    (minutes % 60) +
    " 分钟，按系统结算时间统计。";
  if (libraries.length > 1) {
    $("minor").hidden = false;
    $("calendarTitle").textContent = "全馆预约日历";
    for (const [name, rows] of libraries.slice(1)) {
      const details = el("details"),
        summary = el("summary");
      summary.append(el("span", "", name), el("b", "", rows.length + " 次"));
      const spaces = ranked(groupBy(rows, (r) => r[5] + " · " + r[2]));
      details.append(
        summary,
        ...spaces.map(([place, visits]) =>
          el("p", "", place + "　" + visits.length + " 次"),
        ),
      );
      $("minor").append(details);
    }
  }
  const dates = [...byDate.keys()].sort();
  const years = [...new Set(dates.map((key) => key.slice(0, 4)))].reverse();
  const yearChoice = $("yearChoice");
  years.forEach((year) => yearChoice.append(new Option(year + " 年", year)));
  yearChoice.disabled = years.length === 1;
  let openMonth = null;
  function selectDay(key) {
    for (const b of $("dateChoices").children)
      b.setAttribute("aria-pressed", String(b.dataset.date === key));
    for (const cell of $("cal").querySelectorAll(".chosen"))
      cell.classList.remove("chosen");
    $("cal")
      .querySelector('[data-date="' + key + '"]')
      .classList.add("chosen");
    const list = el("ul");
    for (const [start, seat, end, hall, room, endDay] of byDate.get(key)) {
      list.append(
        el(
          "li",
          "",
          start +
            " — " +
            (key === endDay ? "" : endDay + " ") +
            end +
            "（结算）　" +
            hall.split(" · ")[0] +
            " · " +
            room +
            "　" +
            seat,
        ),
      );
    }
    $("detail").replaceChildren(
      el("strong", "", key.replaceAll("-", ".")),
      list,
    );
  }
  function closeMonth() {
    for (const row of $("cal").querySelectorAll("[aria-expanded=true]"))
      row.setAttribute("aria-expanded", "false");
    for (const cell of $("cal").querySelectorAll(".chosen"))
      cell.classList.remove("chosen");
    $("monthInspect").hidden = true;
    openMonth = null;
  }
  $("collapseMonth").onclick = () => {
    const row = openMonth;
    closeMonth();
    row?.focus();
  };
  function inspectMonth(row, month, bookedDays, preferred) {
    closeMonth();
    openMonth = row;
    row.setAttribute("aria-expanded", "true");
    $("monthInspect").hidden = false;
    const total = bookedDays.reduce(
      (sum, key) => sum + byDate.get(key).length,
      0,
    );
    $("monthTitle").textContent =
      month +
      " 月 · " +
      (total
        ? bookedDays.length + " 天，" + total + " 次预约"
        : "本月没有预约记录");
    $("dateChoices").replaceChildren();
    $("detail").replaceChildren();
    for (const key of bookedDays) {
      const button = el("button", "", Number(key.slice(-2)) + " 日");
      button.dataset.date = key;
      button.onclick = () => selectDay(key);
      $("dateChoices").append(button);
    }
    if (total)
      selectDay(bookedDays.includes(preferred) ? preferred : bookedDays[0]);
  }
  let calendarMode =
    new URLSearchParams(location.search).get("view") === "matrix"
      ? "matrix"
      : "calendar";
  function renderYear(preserve = false) {
    const selected = preserve === true ? openMonth?.dataset.month : null;
    const selectedDay =
      preserve === true
        ? $("cal").querySelector(".chosen")?.dataset.date
        : null;
    closeMonth();
    const year = Number(yearChoice.value);
    const compact = calendarMode === "matrix";
    $("cardsView").setAttribute("aria-pressed", String(!compact));
    $("matrixView").setAttribute("aria-pressed", String(compact));
    const cal = $("cal");
    cal.className = compact ? "yearGrid" : "miniYear";
    cal.replaceChildren();
    if (compact) {
      const axis = el("div", "yearAxis");
      axis.append(el("span", "", "月"));
      for (let d = 1; d <= 31; d++)
        axis.append(
          el("span", "", [1, 5, 10, 15, 20, 25, 31].includes(d) ? d : ""),
        );
      axis.append(el("span", "", "次数"));
      cal.append(axis);
    }
    for (let month = 1; month <= 12; month++) {
      const last = new Date(year, month, 0).getDate();
      const row = el("button", compact ? "yearRow" : "miniMonth");
      row.dataset.month = month;
      const days = [];
      let total = 0;
      row.type = "button";
      row.setAttribute("aria-expanded", "false");
      row.setAttribute("aria-controls", "monthInspect");
      const heading = el(
        "span",
        compact ? "monthName" : "miniHead",
        month + "月",
      );
      row.append(heading);
      if (!compact) {
        for (const weekday of "一二三四五六日")
          row.append(el("span", "weekday", weekday));
        const offset = (new Date(year, month - 1, 1).getDay() + 6) % 7;
        for (let i = 0; i < offset; i++) row.append(el("span"));
      }
      for (let day = 1; day <= (compact ? 31 : last); day++) {
        const cell = el(
          "span",
          day <= last ? "dot" : "dot void",
          compact ? "" : day,
        );
        if (day <= last) {
          const key = year + "-" + pad(month) + "-" + pad(day);
          const count = byDate.get(key)?.length || 0;
          cell.dataset.date = key;
          cell.dataset.level = Math.min(3, count);
          cell.title = key + " · " + count + " 次预约";
          if (count) {
            days.push(key);
            total += count;
          }
        }
        row.append(cell);
      }
      if (compact) row.append(el("span", "total", total));
      else heading.append(el("small", "total", total + " 次"));
      row.setAttribute(
        "aria-label",
        year +
          "年" +
          month +
          "月，" +
          days.length +
          "个预约日，" +
          total +
          "次预约",
      );
      row.onclick = (event) =>
        inspectMonth(row, month, days, event.target.dataset.date);
      cal.append(row);
      if (selected === row.dataset.month)
        inspectMonth(row, month, days, selectedDay);
    }
  }
  for (const [id, view] of [
    ["cardsView", "calendar"],
    ["matrixView", "matrix"],
  ]) {
    $(id).onclick = () => {
      calendarMode = view;
      const url = new URL(location.href);
      url.searchParams.set("view", view);
      history.replaceState(null, "", url);
      renderYear(true);
    };
  }
  yearChoice.onchange = renderYear;
  renderYear();
  function hourlyCounts(rows) {
    const bins = Array.from({ length: 24 }, () => ({ start: 0, finish: 0 }));
    for (const [, start, , end] of rows) {
      bins[Math.floor(sec(start) / 3600)].start++;
      bins[Math.floor(sec(end) / 3600)].finish++;
    }
    return bins;
  }

  const bins = hourlyCounts(records);
  const peak = Math.max(...bins.map((bin) => Math.max(bin.start, bin.finish)));
  const step = Math.max(1, Math.ceil(peak / 3));
  const maxCount = step * 3;
  for (let tick = 0; tick <= 3; tick++) {
    const mark = el("span", "", tick * step);
    mark.style.bottom = (tick / 3) * 100 + "%";
    $("ticks").append(mark);
  }

  const avg = Math.round(startSum / records.length / 60);
  const summary =
    "共 " +
    records.length +
    " 条预约，平均 " +
    pad(Math.floor(avg / 60)) +
    ":" +
    pad(avg % 60) +
    " 开始。" +
    (records.every((r) => r[3] === records[0][3])
      ? "全部按 " +
        records[0][3] +
        " 结算，计入 " +
        records[0][3].slice(0, 2) +
        " 时。"
      : "结束时段按系统结算时间归类。");
  $("hourNote").textContent = summary;
  bins.forEach(({ start, finish }, hour) => {
    const button = el("button", "histBin");
    button.type = "button";
    for (const [cls, num] of [
      ["start", start],
      ["finish", finish],
    ]) {
      const bar = el("i", cls);
      bar.style.height = (100 * num) / maxCount + "%";
      button.append(bar);
    }
    const label =
      pad(hour) +
      ":00–" +
      pad(hour + 1) +
      ":00　开始 " +
      start +
      " 条 · 结束（结算） " +
      finish +
      " 条";
    button.title = label;
    button.setAttribute("aria-label", label);
    button.onpointerenter =
      button.onfocus =
      button.onclick =
        () => {
          $("hourNote").textContent = label;
        };
    button.onpointerleave = () => {
      if (document.activeElement !== button)
        $("hourNote").textContent = summary;
    };
    button.onblur = () => {
      $("hourNote").textContent = summary;
    };
    $("plot").append(button);
    $("axis").append(
      el("span", "", hour % 3 === 0 || hour === 23 ? pad(hour) : ""),
    );
  });
  // Merge intervals within each date before adding their starts and ends to the clock.
  function coverageSteps(intervalsByDay) {
    const changes = new Map();
    function addInterval(start, end) {
      changes.set(start, (changes.get(start) || 0) + 1);
      changes.set(end, (changes.get(end) || 0) - 1);
    }
    for (const intervals of intervalsByDay.values()) {
      intervals.sort((a, b) => a[0] - b[0]);
      let [left, right] = intervals[0];
      for (const [nextStart, nextEnd] of intervals.slice(1)) {
        if (nextStart <= right) right = Math.max(right, nextEnd);
        else {
          addInterval(left, right);
          left = nextStart;
          right = nextEnd;
        }
      }
      addInterval(left, right);
    }
    let days = 0;
    return [...changes]
      .sort((a, b) => a[0] - b[0])
      .map(([time, delta]) => {
        days += delta;
        return { time, days };
      });
  }
  const coverageDays = new Map();
  for (const [startDay, start, , end, , , endDay] of records) {
    const first = Date.parse(startDay),
      last = Date.parse(endDay);
    for (let day = first; day <= last; day += 86400000) {
      const left = day === first ? sec(start) : 0,
        right = day === last ? sec(end) : 86400;
      if (right === left && first !== last) continue;
      if (!coverageDays.has(day)) coverageDays.set(day, []);
      coverageDays.get(day).push([left, right]);
    }
  }
  const steps = coverageSteps(coverageDays);
  const axisStep = 3 * 3600;
  const leftSec = Math.floor(steps[0].time / axisStep) * axisStep;
  const rightSec = Math.max(
    leftSec + axisStep,
    Math.ceil(steps.at(-1).time / axisStep) * axisStep,
  );
  const fraction = (t) => (t - leftSec) / (rightSec - leftSec);
  const y = (days) => 100 * (1 - days / coverageDays.size);
  let line = "M 0 100";
  for (const point of steps)
    line += " H " + 1000 * fraction(point.time) + " V " + y(point.days);
  line += " H 1000";
  $("curve").setAttribute("d", line);
  $("area").setAttribute("d", line + " V 100 H 0 Z");
  $("scaleMax").textContent = coverageDays.size + " 天";
  for (let t = leftSec; t <= rightSec; t += axisStep)
    $("clockAxis").append(el("span", "", pad(t / 3600) + ":00"));
  for (const button of [$("coverageMode"), $("countMode")]) {
    button.onclick = () => {
      const cover = button.id === "coverageMode";
      $("coverage").hidden = !cover;
      $("countsPanel").hidden = cover;
      $("coverageMode").setAttribute("aria-pressed", String(cover));
      $("countMode").setAttribute("aria-pressed", String(!cover));
    };
  }
}

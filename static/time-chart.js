function createTimeChart(report) {
  const graph = $("#timeGraph");
  const mode = $("#timeMode");
  const hint = $("#timeHint");
  const metricButtons = [...document.querySelectorAll("[data-metric]")];
  const weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"];
  const colors = ["#edeae9", "#e6dced", "#cfb9db", "#ac89bd", "#845b99", "#643978"];
  const legacy = !report.groups.some((group) => group.time_slots);
  let metric = "amount";
  let hall;
  let months, week, datedCount, timedCount;
  const clock = (hour) => String(hour).padStart(2, "0");
  const interval = (hour) => clock(hour) + ":00–" + clock(hour + 1) + ":00";

  function add(table, key, pair) {
    const total = table[key] ||= [0, 0];
    total[0] += pair[0];
    total[1] += pair[1];
  }
  function value(pair) {
    return pair[metric === "amount" ? 1 : 0];
  }
  function formatted(number) {
    return metric === "amount" ? money(number) : number + " 笔";
  }
  function inspect(button, label) {
    button.type = "button";
    button.title = label;
    button.setAttribute("aria-label", label);
    button.onfocus = button.onpointerenter = button.onclick = () => {
      hint.textContent = label;
    };
  }
  function heatmap() {
    const heat = element("div", "heatmap");
    heat.append(element("span", "hourUnit", "时"));
    for (let hour = 0; hour < 24; hour++) {
      heat.append(element("span", "hourLabel", clock(hour)));
    }
    const max = Math.max(...week.flat().map(value));
    const cells = [];
    weekdays.forEach((weekday, day) => {
      heat.append(element("span", "weekLabel", weekday));
      week[day].forEach((pair, hour) => {
        const n = value(pair);
        const level = max ? Math.ceil((colors.length - 1) * n / max) : 0;
        const cell = element("button", "heatCell");
        cell.style.backgroundColor = colors[level];
        const label = weekday + " " + interval(hour) + " · " + formatted(n);
        inspect(cell, label);
        cell.tabIndex = cells.length ? -1 : 0;
        cells.push(cell);
        heat.append(cell);
      });
    });
    // A single tab stop enters the matrix. Arrow keys follow its two axes.
    heat.onfocusin = (event) => {
      const active = heat.querySelector("button[tabindex='0']");
      if (active) active.tabIndex = -1;
      event.target.tabIndex = 0;
    };
    heat.onkeydown = (event) => {
      const index = cells.indexOf(event.target);
      const day = Math.floor(index / 24);
      const hour = index % 24;
      const targets = {
        ArrowLeft: day * 24 + Math.max(0, hour - 1),
        ArrowRight: day * 24 + Math.min(23, hour + 1),
        ArrowUp: Math.max(0, day - 1) * 24 + hour,
        ArrowDown: Math.min(6, day + 1) * 24 + hour,
      };
      if (index < 0 || !(event.key in targets)) return;
      event.preventDefault();
      cells[targets[event.key]].focus();
    };
    const legend = element("div", "heatLegend");
    legend.append(element("span", "", "0"));
    for (const color of colors) {
      const swatch = element("i");
      swatch.style.backgroundColor = color;
      legend.append(swatch);
    }
    legend.append(element("span", "", formatted(max)));
    graph.append(heat, legend);
    hint.textContent = "每格为查询期内该星期、该小时的合计。点选格子可查看数值。";
  }
  function hourly() {
    const totals = Array.from({length: 24}, (_, hour) =>
      week.reduce((sum, day) => sum + value(day[hour]), 0)
    );
    const peak = Math.max(...totals);
    const chart = element("div", "hourChart");
    const axis = element("div", "hourAxis");
    axis.append(element("span", "", formatted(peak)), element("span", "", "0"));
    const plot = element("div", "hourPlot");
    const labels = element("div", "hourTicks");
    totals.forEach((total, hour) => {
      const button = element("button", "hourBar");
      const fill = element("span", "hourFill");
      fill.style.height = (peak ? 100 * total / peak : 0) + "%";
      inspect(button, interval(hour) + " · " + formatted(total));
      button.append(fill);
      plot.append(button);
      labels.append(element("span", "hourLabel", clock(hour)));
    });
    chart.append(axis, plot, element("span", "hourUnit", "时"), labels);
    graph.append(chart);
    hint.textContent = "每根柱子汇总查询期内所有日期在该小时的消费。";
  }
  function monthly() {
    const entries = Object.entries(months).sort(([a], [b]) => a.localeCompare(b));
    const max = Math.max(1, ...entries.map(([, pair]) => value(pair)));
    const bars = element("div", "monthBars");
    for (const [month, pair] of entries) {
      const n = value(pair);
      const row = element("div", "monthBar");
      const track = element("span", "monthTrack");
      const bar = element("i");
      bar.style.width = n / max * 100 + "%";
      track.append(bar);
      row.append(element("span", "", month), track, element("strong", "", formatted(n)));
      bars.append(row);
    }
    graph.append(bars);
    hint.textContent = legacy ? "这份已保存的账单仅含各月总支出。重新查询后可查看小时统计。" : "按月份汇总查询时段内的消费，仅列出有消费的月份。";
  }
  function render() {
    graph.replaceChildren();
    metricButtons.forEach((btn) => {
      btn.disabled = legacy && btn.dataset.metric === "count";
      btn.setAttribute("aria-pressed", String(btn.dataset.metric === metric));
    });
    if (!Object.keys(months).length || (mode.value !== "month" && !timedCount)) {
      const message = legacy && hall ? "这份已保存的账单仅含所有食堂的月度汇总。" : "当前范围没有可用于此视图的消费时间记录。";
      graph.append(element("p", "timeEmpty", message));
      hint.textContent = "";
      return;
    }
    if (mode.value === "week") heatmap();
    else if (mode.value === "hour") hourly();
    else monthly();
    if (!legacy) {
      const missing = (hall || report).count - (mode.value === "month" ? datedCount : timedCount);
      if (missing > 0) hint.textContent += " 有 " + missing + " 笔缺少对应时间。";
    }
  }
  if (legacy) {
    mode.value = "month";
    for (const opt of mode.options) opt.disabled = opt.value !== "month";
  }
  mode.onchange = render;
  metricButtons.forEach((btn) => btn.onclick = () => {
    metric = btn.dataset.metric;
    render();
  });
  return (selectedHall) => {
    hall = selectedHall;
    months = {};
    datedCount = timedCount = 0;
    week = Array.from({length: 7}, () => Array.from({length: 24}, () => [0, 0]));
    for (const group of hall ? [hall] : report.groups) {
      for (const [stamp, pair] of Object.entries(group.time_slots || {})) {
        const date = stamp.slice(0, 10);
        add(months, date.slice(0, 7), pair);
        datedCount += pair[0];
        if (stamp.length > 10) {
          const weekday = (new Date(date + "T00:00:00Z").getUTCDay() + 6) % 7;
          add(week[weekday], Number(stamp.slice(11)), pair);
          timedCount += pair[0];
        }
      }
    }
    if (legacy && !hall) {
      for (const [month, cents] of Object.entries(report.monthly || {})) months[month] = [0, cents];
    }
    $("#timeScope").textContent = hall?.name || "所有食堂";
    render();
  };
}

const $ = (selector) => document.querySelector(selector);
const money = (cents) => "¥" + (cents / 100).toFixed(2);
const rate = (value, total) => ((100 * value) / total).toFixed(1) + "%";
function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

const sample = JSON.parse($("#exampleData").textContent);
const report = sample || reportSession.read();
if (report && Array.isArray(report.groups) && report.count > 0) {
  showReport(report);
} else {
  const message = report
    ? "所选时间内没有符合条件的餐饮消费记录。"
    : "请先查询校园卡账单，或打开真实数据预览。";
  const empty = $("#empty");
  empty.hidden = false;
  empty.append(element("p", "", message));
  const link = element("a", "emptyLink", "返回查询 →");
  link.href = "/";
  empty.append(link);
}

function showReport(report) {
  const palette = [
    "#87bda2",
    "#bace89",
    "#eab385",
    "#90bdc9",
    "#c2afd0",
    "#e8c780",
    "#ceb3a3",
  ];
  const frames = [
    "#365f49",
    "#556735",
    "#825738",
    "#3e6573",
    "#67516f",
    "#806835",
    "#705644",
  ];
  const halls = report.groups.map((h, i) => ({ ...h, index: i }));
  const stalls = halls
    .flatMap((h) =>
      h.stalls.map((s, order) => ({
        ...s,
        hall: h.name,
        index: h.index,
        order,
      })),
    )
    .sort((a, b) => b.amount - a.amount || a.name.localeCompare(b.name, "zh"));
  let chart = "tree";
  const scope = $("#scope");
  const graph = $("#graph");
  const hint = $("#hint");
  $("#content").hidden = false;
  $("#period").textContent =
    (sample ? "真实流水预览　/　" : "") + report.start + " — " + report.end;
  for (const [name, value] of [
    ["总支出", money(report.total)],
    ["消费笔数", report.count],
    ["食堂数", halls.length],
  ]) {
    const metric = element("span", "", name);
    metric.append(element("strong", "", value));
    $("#metrics").append(metric);
  }
  for (const h of halls)
    $("#hallChoices").append(new Option(h.name, String(h.index)));
  const updateTimeScope = createTimeChart(report);

  function selection() {
    const hall = halls.find((h) => String(h.index) === scope.value);
    if (hall)
      return {
        items: stalls.filter((s) => s.index === hall.index),
        total: hall.amount,
        count: hall.count,
        hall,
      };
    return {
      items: scope.value === "stalls" ? stalls : halls,
      total: report.total,
      count: report.count,
    };
  }
  let overview = "grouped";
  function focusHall(index) {
    scope.value = String(index);
    refresh();
  }
  function color(item) {
    const base = palette[item.index % palette.length];
    if (item.order === undefined) return base;
    const weight = [0, 0.2, -0.08, 0.3, 0.12, -0.04, 0.34, 0.08, 0.26][
      item.order % 9
    ];
    return (
      "#" +
      base
        .slice(1)
        .match(/../g)
        .map((channel) => {
          const v = parseInt(channel, 16);
          return Math.round(
            weight < 0 ? v * (1 + weight) : v + (255 - v) * weight,
          )
            .toString(16)
            .padStart(2, "0");
        })
        .join("")
    );
  }
  function description(d, total) {
    return [
      d.hall,
      d.name,
      money(d.amount),
      d.count + " 笔",
      rate(d.amount, total),
    ]
      .filter(Boolean)
      .join(" · ");
  }
  function ticketRow(d, position, tag = "div", child = false) {
    const row = element(tag, child ? "row child" : "row");
    if (!child) {
      const medal = ["gold", "silver", "bronze"][position] || "";
      row.append(element("span", "mark " + medal, position + 1));
    }
    const label = element("span", "item", d.name);
    if (scope.value === "stalls") label.append(element("small", "", d.hall));
    row.append(
      label,
      element("span", "", d.count),
      element("span", "", (d.amount / 100).toFixed(2)),
    );
    return row;
  }
  function drawReceipt({ items, count, total, hall }) {
    const grouped = scope.value === "grouped";
    $("#ticketTitle").textContent = hall
      ? hall.name + "档口明细票"
      : {
          grouped: "食堂分组明细票",
          halls: "食堂汇总票",
          stalls: "档口排行票",
        }[scope.value];
    $("#ticketDate").textContent = report.start + " — " + report.end;
    $("#ticketLabel").textContent = grouped
      ? "食堂小计 / 档口"
      : hall || scope.value === "stalls"
        ? "档口"
        : "食堂";
    $("#ticketTotal").textContent = money(total);
    $("#ticketCount").textContent = count;
    const rows = items.map((d, i) => {
      if (!grouped) return ticketRow(d, i);
      const group = element("details", "group");
      group.open = i === 0;
      group.append(ticketRow(d, i, "summary"));
      d.stalls.forEach((s) => group.append(ticketRow(s, 0, "div", true)));
      return group;
    });
    $("#receipt").replaceChildren(...rows);
    $("#receipt").scrollTop = 0;
  }
  function attachInfo(node, item, total, drill) {
    const text = description(item, total);
    node.title = drill ? text + " · 展开档口" : text;
    node.setAttribute("aria-label", node.title);
    node.onpointerenter = node.onfocus = () => {
      hint.textContent = text;
    };
    node.onclick = () => {
      if (drill) focusHall(item.index);
      else hint.textContent = text;
    };
  }
  function drawTree(state, animate) {
    const grouped = scope.value === "grouped";
    const entries = grouped
      ? halls.map((h) => ({
          ...h,
          children: h.stalls.map((s, order) => ({
            ...s,
            hall: h.name,
            index: h.index,
            order,
          })),
        }))
      : state.items;
    const root = d3
      .hierarchy({ children: entries })
      .sum((d) => (d.children ? 0 : d.amount));
    const layout = d3
      .treemap()
      .tile((node, x0, y0, x1, y1) => {
        const tile =
          grouped && node.depth === 0 ? d3.treemapBinary : d3.treemapSquarify;
        tile(node, x0, y0, x1, y1);
      })
      .size([Math.floor(graph.getBoundingClientRect().width), graph.clientHeight])
      .round(true)
      .paddingInner((n) => (grouped && n.depth === 0 ? 5 : 2));
    if (grouped) {
      layout
        .paddingTop((n) =>
          n.depth === 1 ? Math.min(21, (n.y1 - n.y0) * 0.32) : 0,
        )
        .paddingLeft((n) => (n.depth === 1 ? 2 : 0))
        .paddingRight((n) => (n.depth === 1 ? 2 : 0))
        .paddingBottom((n) => (n.depth === 1 ? 2 : 0));
    }
    layout(root);
    function block(n, cls, background, drill) {
      const button = element("button", cls + (animate ? " treeIn" : ""));
      const w = n.x1 - n.x0,
        h = n.y1 - n.y0;
      Object.assign(button.style, {
        left: n.x0 + "px",
        top: n.y0 + "px",
        width: w + "px",
        height: h + "px",
        background,
      });
      attachInfo(button, n.data, state.total, drill);
      graph.append(button);
      return button;
    }
    // Fit the native font metrics after all labels are mounted, including the
    // reserved header strip above each group's tiles.
    const candidates = [];
    function label(node, name, detail, availableWidth, availableHeight) {
      if (availableWidth <= 0 || availableHeight <= 0) return;
      const box = element("span", "treeLabel");
      const primary = element("b", "", name);
      box.append(primary, element("small", "", detail));
      node.append(box);
      candidates.push({ box, primary, availableWidth, availableHeight });
    }
    if (grouped) {
      for (const n of root.children) {
        if (n.x1 <= n.x0 || n.y1 <= n.y0) continue;
        const frame = block(
          n,
          "frame",
          frames[n.data.index % frames.length],
          true,
        );
        const headerHeight =
          Math.min(...n.children.map((child) => child.y0)) - n.y0;
        label(
          frame,
          n.data.name,
          money(n.value),
          n.x1 - n.x0 - 10,
          headerHeight - 2,
        );
      }
    }
    for (const n of root.leaves()) {
      const w = n.x1 - n.x0,
        h = n.y1 - n.y0;
      if (w < 1 || h < 1) continue;
      const d = n.data;
      const tile = block(
        n,
        "tile",
        color(d),
        grouped || scope.value === "halls",
      );
      const font = w > 130 && h > 80 ? 18 : w > 75 && h > 39 ? 14 : 11;
      const inset = font === 11 ? 2 : 6;
      tile.style.fontSize = font + "px";
      tile.style.setProperty("--inset", inset + "px");
      label(
        tile,
        d.name,
        grouped ? money(d.amount) : rate(d.amount, state.total),
        w - 2 * inset,
        h - 2 * inset,
      );
    }
    const removals = [];
    for (const {
      box,
      primary,
      availableWidth,
      availableHeight,
    } of candidates) {
      const fits = (el) =>
        el.offsetWidth + 1 <= availableWidth &&
        el.offsetHeight + 1 <= availableHeight;
      if (!fits(primary)) removals.push(box);
      else if (!fits(box)) removals.push(box.lastElementChild);
    }
    removals.forEach((el) => el.remove());
  }
  function drawBars(state, animate) {
    const scroller = element("div", "barScroll"),
      grid = element("div", "barGrid");
    graph.append(scroller);
    scroller.append(grid);
    const max = Math.max(...state.items.map((i) => i.amount));
    state.items.forEach((d, i) => {
      const bar = element("button", "barbtn");
      const track = element("span", "track"),
        fill = element("span", "fill");
      fill.style.height = (85 * d.amount) / max + "%";
      fill.style.background = color(d);
      if (animate) fill.style.animationDelay = Math.min(i, 9) * 24 + "ms";
      else fill.style.animation = "none";
      fill.append(element("small", "", money(d.amount)));
      track.append(fill);
      bar.append(track, element("b", "", d.name));
      attachInfo(
        bar,
        d,
        state.total,
        scope.value === "grouped" || scope.value === "halls",
      );
      grid.append(bar);
    });
  }
  function renderGraph(animate = false) {
    const state = selection();
    graph.replaceChildren();
    if (chart === "tree") drawTree(state, animate);
    else drawBars(state, animate);
    $("#chartUnit").textContent =
      chart === "tree" ? "面积按消费金额" : "柱高按消费金额";
    hint.textContent =
      scope.value === "grouped" && chart === "tree"
        ? "外框是食堂，框内是档口。点击可查看该食堂的明细。"
        : scope.value === "grouped" || scope.value === "halls"
          ? "点击食堂可查看园内各档口。"
          : "点选图中项目可查看金额、笔数和占比。";
  }
  function refresh() {
    const state = selection();
    if (!state.hall) overview = scope.value;
    $("#allHalls").hidden = !state.hall;
    drawReceipt(state);
    updateTimeScope(state.hall);
    renderGraph(true);
  }
  for (const button of document.querySelectorAll("[data-chart]"))
    button.onclick = () => {
      if (chart === button.dataset.chart) return;
      chart = button.dataset.chart;
      for (const b of document.querySelectorAll("[data-chart]"))
        b.setAttribute("aria-pressed", String(chart === b.dataset.chart));
      renderGraph(true);
    };
  $("#allHalls").onclick = () => {
    scope.value = overview;
    refresh();
    scope.focus();
  };
  scope.onchange = refresh;
  refresh();
  let lastSize = graph.clientWidth + "," + graph.clientHeight;
  new ResizeObserver(() => {
    const size = graph.clientWidth + "," + graph.clientHeight;
    if (size !== lastSize) {
      lastSize = size;
      renderGraph();
    }
  }).observe(graph);
}

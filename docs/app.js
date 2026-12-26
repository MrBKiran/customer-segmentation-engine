// colour follows the segment's name, so it stays put when the date changes
const COLOURS = { "Recent, repeat, high-spend": 1, "Lapsed, repeat, high-spend": 2, "Recent, occasional, high-spend": 3,
  "Lapsed, occasional, high-spend": 4, "Recent, repeat, low-spend": 5, "Recent, occasional, low-spend": 6,
  "Lapsed, repeat, low-spend": 7, "Lapsed, occasional, low-spend": 8 };
const colour = (name) => {
  const tier = Number(name.match(/ \(tier (\d)\)$/)?.[1] || 1);
  return `var(--s${tier === 1 ? COLOURS[name.replace(/ \(tier \d\)$/, "")] : 7})`;
};
const count = (v) => Math.round(v).toLocaleString("en-US");
const pounds = (v) => "£" + count(v);
const day = (iso) => new Date(iso + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

loadData().then((m) => {
  let at = m.snapshots.findIndex((s) => s.date === "2011-10-01");
  const me = { recency: 20, frequency: 3, monetary: 800 };
  const number = (key, label) => el("label", {}, label, el("input", { type: "number", min: 0, value: me[key],
    oninput: (e) => { me[key] = Math.max(Number(e.target.value) || 0, 0); render(); } }));

  $(".controls").append(
    el("label", {}, "Look at customers as of", el("span", { id: "date-out", style: "display:block;font-size:1.2rem" }),
      el("input", { type: "range", min: 0, max: m.snapshots.length - 1, value: at, "aria-label": "Analysis date",
        oninput: (e) => { at = Number(e.target.value); render(); } })),
    el("h3", {}, "Where would a customer fall?"),
    number("recency", "Days since their last purchase"), number("frequency", "Number of orders"), number("monetary", "Total spent (£)"),
    el("p", { id: "placed" }));

  function chart(snap, mine) {
    const W = 640, H = 340, L = 44, B = 296;
    const maxR = Math.max(...snap.segments.map((s) => s.recency_days)) * 1.15;
    const maxF = Math.log(Math.max(...snap.segments.map((s) => s.frequency)) * 1.6);
    const x = (d) => W - 30 - (d / maxR) * (W - 30 - L);  // more recent to the right
    const y = (f) => B - 54 - (Math.log(f) / maxF) * (B - 100);  // room for a circle above the axis
    const biggest = Math.max(...snap.segments.map((s) => s.customers));
    const svg = sv("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Segments by how recently and how often they buy" });
    for (const f of [1, 2, 4, 8, 16]) {
      if (Math.log(f) > maxF) continue;
      svg.append(sv("line", { x1: L, x2: W, y1: y(f), y2: y(f), stroke: "var(--line)" }), sv("text", { x: L - 8, y: y(f) + 4, "text-anchor": "end" }, f));
    }
    snap.segments.forEach((s, i) => {
      const r = 14 + 34 * Math.sqrt(s.customers / biggest);
      svg.append(tooltip(sv("circle", { cx: x(s.recency_days), cy: y(s.frequency), r, fill: colour(s.name), "fill-opacity": 0.8,
        stroke: i === mine ? "var(--ink)" : "var(--surface)", "stroke-width": i === mine ? 4 : 2 }),
        `${s.name}\n${count(s.customers)} customers\nlast bought ${count(s.recency_days)} days ago\n${count(s.frequency)} orders, ${pounds(s.monetary)}`),
      sv("text", { class: "ink", x: x(s.recency_days), y: y(s.frequency) - r - 6, "text-anchor": "middle" }, i + 1));
    });
    svg.append(sv("line", { x1: L, x2: W, y1: B, y2: B, stroke: "var(--muted)" }),
      sv("text", { x: L, y: B + 20 }, `longer ago (${count(maxR)} days)`), sv("text", { x: W, y: B + 20, "text-anchor": "end" }, "bought recently"),
      sv("text", { x: 0, y: 14 }, "orders (median)"));
    return svg;
  }

  function render() {
    const snap = m.snapshots[at];
    const mine = Seg.nearest(snap, me.recency, me.frequency, me.monetary);
    $("#date-out").textContent = day(snap.date);
    $("#placed").replaceChildren("Nearest segment: ", el("strong", {}, `${mine + 1}. ${snap.segments[mine].name}`));
    $("#result").replaceChildren(
      el("div", { class: "figure" }, `${snap.segments.length} segments`),
      el("p", {}, `${count(snap.customers)} customers had bought something before ${day(snap.date)}. Circle size is the number of customers.`),
      chart(snap, mine),
      table(["Segment", "Customers", "Last bought", "Orders", "Spend", "Share of revenue", "Bought again in 30 days"],
        snap.segments.map((s, i) => [
          el("span", {}, el("span", { style: `display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:8px;background:${colour(s.name)}` }), `${i + 1}. ${s.name}`),
          count(s.customers), `${count(s.recency_days)} days`, count(s.frequency), pounds(s.monetary), `${Math.round(s.revenue_share * 100)}%`,
          s.repeat_30d === null ? "not yet known" : `${Math.round(s.repeat_30d * 100)}%`])),
      el("p", { class: "small muted" }, "Days, orders and spend are medians for each segment."),
      el("button", { type: "button", class: "primary", onclick: () => download(`segments_${snap.date}.csv`,
        toCSV(snap.segments.map(({ centre, ...rest }) => rest))) }, "Download this summary"));
  }

  const a = m.audit;
  $("#evidence").append(el("h2", {}, "What was left out"),
    el("p", {}, `Of ${count(a.rows)} invoice lines, ${count(a.kept)} are completed purchases by a known customer.`),
    table(["Excluded", "Lines"], [["No customer ID", count(a.missing_customer_id)], ["Cancellations", count(a.cancellation_lines)],
      ["Returns (quantity zero or below)", count(a.nonpositive_quantity_lines)], ["Price zero or below", count(a.nonpositive_price_lines)]]),
    el("p", { style: "margin-top:12px" }, "Segments describe past behaviour. The 30-day figure is what happened next, not a prediction. Only summaries are published here, never individual customers."));
  render();
});

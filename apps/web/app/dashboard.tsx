import { useState } from "react";
import {
  Inbox,
  Sparkles,
  CalendarClock,
  CheckCheck,
  ArrowRight,
  CalendarDays,
  ChevronDown,
} from "lucide-react";
import { Table, type Data, type Row } from "./shared";
const colors = ["#3478f6", "#8259eb", "#16b6a4", "#f6a646", "#a3afc3"];
function line(nums: number[], w: number, h: number, max: number) {
  const step = w / (nums.length - 1);
  return nums
    .map((n, i) => {
      const y = h - (h * n) / max,
        x = i * step;
      return i
        ? "C" +
            (x - step * 0.56) +
            " " +
            (h - (h * nums[i - 1]) / max) +
            " " +
            (x - step * 0.44) +
            " " +
            y +
            " " +
            x +
            " " +
            y
        : "M0 " + y;
    })
    .join(" ");
}
export default function Dashboard({
  data,
  open,
  go,
}: {
  data: Data;
  open: (r: Row) => void;
  go: (s: number, ids?: number[]) => void;
}) {
  const [days, setDays] = useState(7);
  const now = new Date(data.now);
  const end = new Date(now);
  end.setHours(24, 0, 0, 0);
  const bins = Array.from({ length: days }, (_, i) => {
    const date = new Date(end);
    date.setDate(date.getDate() - days + i);
    return {
      date,
      rows: data.rows.filter(
        (r) => new Date(r.received).toDateString() === date.toDateString(),
      ),
    };
  });
  const rows = bins.flatMap((b) => b.rows),
    series = bins.map((b) => b.rows.length),
    max = Math.max(4, Math.ceil(Math.max(...series) / 4) * 4);
  const stats: [string, typeof Inbox, string, (r: Row) => boolean, number][] = [
    ["Total inquiries", Inbox, "#3478f6", () => true, 1],
    [
      "Pending review",
      Sparkles,
      "#8757ec",
      (r) => ["New", "In review"].includes(r.status),
      2,
    ],
    ["Approved replies", CheckCheck, "#0aa982", (r) => r.approved, 1],
    ["Follow-ups", CalendarClock, "#ed9320", (r) => !!r.due, 3],
  ];
  const groups = [
    ...Array.from(new Set(rows.map((r) => r.kind)))
      .sort(
        (a, b) =>
          rows.filter((r) => r.kind === b).length -
          rows.filter((r) => r.kind === a).length,
      )
      .slice(0, 4),
    "Other",
  ];
  let angle = 0;
  const slices = groups.map((g, i) => {
    const n = rows.filter((r) =>
      i === 4 ? !groups.includes(r.kind) : r.kind === g,
    ).length;
    const start = angle;
    angle += (360 * n) / (rows.length || 1);
    return {
      n,
      g,
      fill:
        colors[i] +
        " " +
        start +
        "deg " +
        Math.max(start, angle - 1.5) +
        "deg, white " +
        Math.max(start, angle - 1.5) +
        "deg " +
        angle +
        "deg",
    };
  });
  return (
    <>
      <div className="heading">
        <div>
          <h1>Dashboard</h1>
          <p>Here’s what’s happening with your customer inquiries.</p>
        </div>
        <label className="range">
          <CalendarDays />
          <select
            aria-label="Reporting period"
            value={days}
            onChange={(e) => setDays(+e.target.value)}
          >
            {[7, 14, 30].map((n) => (
              <option value={n} key={n}>
                Last {n} days
              </option>
            ))}
          </select>
          <ChevronDown />
        </label>
      </div>
      <div className="stats">
        {stats.map(([title, Icon, color, test, page], i) => {
          const a = bins.map((b) => b.rows.filter(test).length);
          return (
            <button
              className="card stat"
              key={title}
              onClick={() =>
                go(
                  page,
                  rows.filter(test).map((r) => r.id),
                )
              }
            >
              <div className="flex items-center gap-2.5">
                <span
                  className="tile"
                  style={{ background: color + "16", color }}
                >
                  <Icon />
                </span>
                {title}
              </div>
              <div className="flex justify-between items-end mt-3">
                <b>{rows.filter(test).length}</b>
                <svg
                  width="44%"
                  height="35"
                  viewBox="0 0 100 36"
                  preserveAspectRatio="none"
                >
                  <defs>
                    <linearGradient id={"g" + i} x2="0" y2="1">
                      <stop stopColor={color} stopOpacity=".2" />
                      <stop offset="1" stopColor={color} stopOpacity="0" />
                    </linearGradient>
                  </defs>
                  <path
                    d={
                      line(a, 100, 33, Math.max(...a, 1) + 0.1) + " L100 36 H0Z"
                    }
                    fill={"url(#g" + i + ")"}
                  />
                  <path
                    d={line(a, 100, 33, Math.max(...a, 1) + 0.1)}
                    fill="none"
                    stroke={color}
                    strokeWidth="2"
                  />
                </svg>
              </div>
            </button>
          );
        })}
      </div>
      <div className="charts">
        <section className="card graph">
          <div className="flex justify-between items-center">
            <h2>Inquiry volume</h2>
            <small>
              <i /> Inquiries
            </small>
          </div>
          <div className="plot">
            {[0, 1, 2, 3, 4].map((i) => (
              <div className="gridline" style={{ top: i * 25 + "%" }} key={i}>
                <span>{max - (i * max) / 4}</span>
              </div>
            ))}
            <svg viewBox="0 0 600 180" preserveAspectRatio="none">
              <defs>
                <linearGradient id="blue" x2="0" y2="1">
                  <stop stopColor="#4086ff" stopOpacity=".24" />
                  <stop offset="1" stopColor="#4086ff" stopOpacity=".015" />
                </linearGradient>
              </defs>
              <path
                fill="url(#blue)"
                d={line(series, 600, 180, max) + " V180 H0Z"}
              />
              <path
                fill="none"
                stroke="#3278f6"
                strokeWidth="3"
                vectorEffect="non-scaling-stroke"
                d={line(series, 600, 180, max)}
              />
            </svg>
            {bins.map(({ date, rows }, i) => (
              <div
                key={i}
                className="point"
                style={{
                  left: (i * 100) / (days - 1) + "%",
                  top: (1 - rows.length / max) * 100 + "%",
                }}
                title={date.toDateString() + " · " + rows.length + " inquiries"}
              >
                {(days === 7 || i % Math.ceil(days / 6) === 0) && (
                  <span
                    style={{
                      top:
                        "calc(var(--height) * " +
                        rows.length / max +
                        " + 18px)",
                    }}
                  >
                    {date.toLocaleDateString(
                      "en-US",
                      days === 7
                        ? { weekday: "short" }
                        : { month: "numeric", day: "numeric" },
                    )}
                  </span>
                )}
              </div>
            ))}
          </div>
        </section>
        <section className="card graph">
          <h2>Inquiry categories</h2>
          <div className="distribution">
            <div
              className="donut"
              style={{
                background: rows.length
                  ? "conic-gradient(" +
                    slices.map((x) => x.fill).join(",") +
                    ")"
                  : "#eee",
              }}
            >
              <div>
                <b>{rows.length}</b>
                <p>Total</p>
              </div>
            </div>
            <div className="legend">
              {slices.map(({ g, n }, i) => (
                <div key={g}>
                  <i style={{ background: colors[i] }} />
                  {g}
                  <strong>{n}</strong>
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>
      <section className="card overflow-hidden">
        <div className="sectionTitle">
          <h2>Recent inquiries</h2>
          <button className="link" onClick={() => go(1)}>
            View inbox <ArrowRight />
          </button>
        </div>
        <Table rows={data.rows.slice(0, 5)} open={open} now={data.now} />
      </section>
    </>
  );
}

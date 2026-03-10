import { useMemo } from "react";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import { Line, Bar } from "react-chartjs-2";
import type { ChartSpec } from "./types";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
);

const COLORS = [
  { line: "#3b82f6", fill: "rgba(59,130,246,0.1)" },
  { line: "#10b981", fill: "rgba(16,185,129,0.1)" },
  { line: "#a78bfa", fill: "rgba(167,139,250,0.1)" },
  { line: "#f59e0b", fill: "rgba(245,158,11,0.1)" },
  { line: "#ef4444", fill: "rgba(239,68,68,0.1)" },
  { line: "#06b6d4", fill: "rgba(6,182,212,0.1)" },
];

interface Props {
  spec: ChartSpec;
}

export default function ChartBlock({ spec }: Props) {
  const { chartData, chartOptions, ChartComponent } = useMemo(() => {
    const type = spec.type || "line";
    const ChartComponent = type === "bar" ? Bar : Line;

    const datasets = (spec.datasets || []).map((ds, i) => {
      const color = COLORS[i % COLORS.length];
      return {
        label: ds.label || `Series ${i + 1}`,
        data: ds.data || [],
        borderColor: color.line,
        backgroundColor: type === "bar" ? color.line + "99" : color.fill,
        borderWidth: type === "bar" ? 0 : 2,
        pointRadius: type === "bar" ? 0 : 3,
        pointBackgroundColor: color.line,
        pointBorderColor: "#16161a",
        pointBorderWidth: 1.5,
        fill: type === "line",
        tension: 0.3,
      };
    });

    const chartData = {
      labels: spec.labels || [],
      datasets,
    };

    const chartOptions = {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { intersect: false, mode: "index" as const },
      plugins: {
        title: {
          display: !!spec.title,
          text: spec.title || "",
          color: "#d4d4d8",
          font: { size: 13, weight: 600 as const },
          padding: { bottom: 12 },
        },
        legend: {
          display: datasets.length > 1,
          position: "top" as const,
          labels: {
            color: "#a1a1aa",
            font: { size: 11 },
            boxWidth: 12,
            boxHeight: 2,
            padding: 12,
          },
        },
        tooltip: {
          backgroundColor: "#1e1e24",
          titleColor: "#fafafa",
          bodyColor: "#a1a1aa",
          borderColor: "#27272a",
          borderWidth: 1,
          cornerRadius: 8,
          padding: 10,
          titleFont: { size: 12, weight: 600 as const },
          bodyFont: { size: 11 },
          displayColors: true,
          boxWidth: 8,
          boxHeight: 8,
          boxPadding: 4,
        },
      },
      scales: {
        x: {
          grid: { color: "#1e1e24" },
          ticks: {
            color: "#52525b",
            font: { size: 10 },
            maxRotation: 45,
            maxTicksLimit: 12,
          },
          border: { color: "#27272a" },
        },
        y: {
          grid: { color: "#1e1e24" },
          ticks: {
            color: "#52525b",
            font: { size: 10 },
            callback: (v: string | number) =>
              typeof v === "number" ? `$${v.toLocaleString()}` : v,
          },
          border: { color: "#27272a" },
        },
      },
    };

    return { chartData, chartOptions, ChartComponent };
  }, [spec]);

  return (
    <div className="bg-[#0f0f12] border border-[#1e1e24] rounded-[10px] p-4 pb-3 my-2.5 h-[280px]">
      <ChartComponent data={chartData} options={chartOptions} />
    </div>
  );
}

import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
} from "chart.js";
import { Doughnut, Bar } from "react-chartjs-2";

ChartJS.register(
  ArcElement,
  Tooltip,
  Legend,
  CategoryScale,
  LinearScale,
  BarElement,
  Title
);

function VisualizationSection({ darkMode, result }) {
  const textColor = darkMode ? "#e2e8f0" : "#0f172a";
  const mutedTextColor = darkMode ? "#94a3b8" : "#475569";
  const gridColor = darkMode
    ? "rgba(148,163,184,0.15)"
    : "rgba(148,163,184,0.2)";

  const cardClass = darkMode
    ? "border-slate-800 bg-slate-900 text-slate-100"
    : "border-slate-200 bg-white text-slate-900";

  const subCardClass = darkMode
    ? "border-slate-800 bg-slate-950"
    : "border-slate-200 bg-slate-50";

  const stats = result?.dataset_stats ?? null;
  const hasLiveStats = Boolean(stats);

  const hamCount = stats?.ham_count ?? 0;
  const spamCount = stats?.spam_count ?? 0;
  const hamPercentage = stats?.ham_percentage ?? 0;
  const spamPercentage = stats?.spam_percentage ?? 0;

  const distributionData = {
    labels: ["Ham", "Spam"],
    datasets: [
      {
        label: "Dataset Distribution",
        data: [hamCount, spamCount],
        backgroundColor: ["#10b981", "#ef4444"],
        borderColor: darkMode ? "#020617" : "#ffffff",
        borderWidth: 2,
      },
    ],
  };

  const distributionOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          color: textColor,
        },
      },
      title: {
        display: true,
        text: "Dataset Distribution (Counts)",
        color: textColor,
      },
    },
  };

  const percentageData = {
    labels: ["Ham %", "Spam %"],
    datasets: [
      {
        label: "Percentage (%)",
        data: [hamPercentage, spamPercentage],
        backgroundColor: ["#10b981", "#ef4444"],
      },
    ],
  };

  const percentageOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          color: textColor,
        },
      },
      title: {
        display: true,
        text: "Dataset Class Percentages",
        color: textColor,
      },
    },
    scales: {
      x: {
        ticks: {
          color: mutedTextColor,
        },
        grid: {
          color: gridColor,
        },
      },
      y: {
        beginAtZero: true,
        max: 100,
        ticks: {
          color: mutedTextColor,
        },
        grid: {
          color: gridColor,
        },
      },
    },
  };

  const predictionConfidenceData =
    result &&
    typeof result.spamScore === "number" &&
    typeof result.safeScore === "number"
      ? {
          labels: ["Spam Risk", "Safe Score"],
          datasets: [
            {
              label: "Confidence (%)",
              data: [result.spamScore, result.safeScore],
              backgroundColor: ["#ef4444", "#10b981"],
            },
          ],
        }
      : null;

  const predictionConfidenceOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          color: textColor,
        },
      },
      title: {
        display: true,
        text: "Current Prediction Confidence",
        color: textColor,
      },
    },
    scales: {
      x: {
        ticks: {
          color: mutedTextColor,
        },
        grid: {
          color: gridColor,
        },
      },
      y: {
        beginAtZero: true,
        max: 100,
        ticks: {
          color: mutedTextColor,
        },
        grid: {
          color: gridColor,
        },
      },
    },
  };

  return (
    <section
      className={`min-w-0 rounded-2xl border p-5 shadow-sm transition-colors ${cardClass}`}
    >
      <div className="mb-5">
        <h2 className="text-xl font-semibold">Visualizations</h2>
        <p
          className={`mt-1 text-sm ${
            darkMode ? "text-slate-400" : "text-slate-600"
          }`}
        >
          These charts present live dataset distribution and the confidence of
          the latest prediction.
        </p>
      </div>

      {!hasLiveStats ? (
        <div
          className={`rounded-2xl border p-4 text-sm ${
            darkMode
              ? "border-slate-800 bg-slate-950 text-slate-300"
              : "border-slate-200 bg-slate-50 text-slate-600"
          }`}
        >
          Analyze a message to load the live ham/spam distribution from the backend datasets.
        </div>
      ) : (
        <div className="grid gap-6 2xl:grid-cols-2">
          <div className={`min-w-0 rounded-2xl border p-4 ${subCardClass}`}>
            <div className="h-[280px] w-full sm:h-[320px] lg:h-[360px]">
              <Doughnut data={distributionData} options={distributionOptions} />
            </div>
          </div>

          <div className={`min-w-0 rounded-2xl border p-4 ${subCardClass}`}>
            <div className="h-[280px] w-full sm:h-[320px] lg:h-[360px]">
              <Bar data={percentageData} options={percentageOptions} />
            </div>
          </div>

          {predictionConfidenceData && (
            <div
              className={`min-w-0 rounded-2xl border p-4 2xl:col-span-2 ${subCardClass}`}
            >
              <div className="h-[280px] w-full sm:h-[320px] lg:h-[360px]">
                <Bar
                  data={predictionConfidenceData}
                  options={predictionConfidenceOptions}
                />
              </div>
            </div>
          )}
        </div>
      )}

      {result && stats && (
        <div
          className={`mt-6 rounded-2xl border p-4 ${
            darkMode
              ? "border-slate-800 bg-slate-950 text-slate-200"
              : "border-slate-200 bg-slate-50 text-slate-700"
          }`}
        >
          <h3 className="text-base font-semibold">Latest Dataset Insight</h3>
          <p className="mt-2 text-sm">
            The merged datasets currently contain{" "}
            <span className="font-semibold">{stats.total_messages}</span>{" "}
            messages, with <span className="font-semibold">{stats.ham_count}</span>{" "}
            ham ({stats.ham_percentage}%) and{" "}
            <span className="font-semibold">{stats.spam_count}</span> spam (
            {stats.spam_percentage}%).
          </p>
        </div>
      )}
    </section>
  );
}

export default VisualizationSection;
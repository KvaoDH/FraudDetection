import { useMemo, useState } from "react";
import Navbar from "./components/NavBar";
import HeroSection from "./components/HeroSection";
import MessageForm from "./components/MessageForm";
import ResultCard from "./components/ResultCard";
import SafetyTips from "./components/SafetyTips";
import RecentChecks from "./components/RecentChecks";
import VisualizationSection from "./components/VisualizationSection";

function App() {
  const [darkMode, setDarkMode] = useState(false);
  const [message, setMessage] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState([]);

  const characterCount = message.length;
  const isOverSoftLimit = characterCount > 600;

  const riskTone = useMemo(() => {
    if (!result) return null;

    const label = String(result.label || "").toLowerCase();
    const prediction = String(result.prediction || "").toLowerCase();

    const isHighRisk =
      label.includes("phishing") ||
      label.includes("account scam") ||
      label.includes("account takeover");

    const isMediumRisk =
      label.includes("medium risk") ||
      label.includes("suspicious spam");

    const isSpamLike = prediction === "spam";

    if (isHighRisk) {
      return {
        card: darkMode
          ? "border-red-900 bg-red-950"
          : "border-red-200 bg-red-50",
        text: darkMode ? "text-red-300" : "text-red-700",
        badge: darkMode
          ? "bg-red-900 text-red-200 border-red-800"
          : "bg-red-100 text-red-700 border-red-200",
      };
    }

    if (isMediumRisk || isSpamLike) {
      return {
        card: darkMode
          ? "border-amber-900 bg-amber-950"
          : "border-amber-200 bg-amber-50",
        text: darkMode ? "text-amber-300" : "text-amber-700",
        badge: darkMode
          ? "bg-amber-900 text-amber-200 border-amber-800"
          : "bg-amber-100 text-amber-700 border-amber-200",
      };
    }

    return {
      card: darkMode
        ? "border-emerald-900 bg-emerald-950"
        : "border-emerald-200 bg-emerald-50",
      text: darkMode ? "text-emerald-300" : "text-emerald-700",
      badge: darkMode
        ? "bg-emerald-900 text-emerald-200 border-emerald-800"
        : "bg-emerald-100 text-emerald-700 border-emerald-200",
    };
  }, [result, darkMode]);

  const normalizeConfidence = (value) => {
    const numeric = Number(value);
    if (Number.isNaN(numeric)) return 0;
    return Number(numeric.toFixed(2));
  };

  const parseApiResponse = async (response) => {
    const rawText = await response.text();
    const contentType = response.headers.get("content-type") || "";

    if (!rawText) {
      if (!response.ok) {
        throw new Error("The backend returned an empty error response.");
      }
      return {};
    }

    if (contentType.includes("application/json")) {
      try {
        return JSON.parse(rawText);
      } catch {
        throw new Error("The backend returned invalid JSON.");
      }
    }

    if (!response.ok) {
      throw new Error(rawText);
    }

    try {
      return JSON.parse(rawText);
    } catch {
      throw new Error("The backend returned a non-JSON success response.");
    }
  };

  const handleAnalyze = async () => {
    setError("");
    setResult(null);

    const trimmedMessage = message.trim();

    if (!trimmedMessage) {
      setError("Please enter a suspicious email, SMS, or message first.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ message: trimmedMessage }),
      });

      const data = await parseApiResponse(response);

      if (!response.ok) {
        throw new Error(data.detail || "Failed to analyze the message.");
      }

      const confidenceValue = normalizeConfidence(data.confidence);

      const spamScore =
        (data.prediction || "safe").toLowerCase() === "spam"
          ? confidenceValue
          : Number((100 - confidenceValue).toFixed(2));

      const safeScore =
        (data.prediction || "safe").toLowerCase() === "safe"
          ? confidenceValue
          : Number((100 - confidenceValue).toFixed(2));

      const normalizedResult = {
        prediction: data.prediction || "safe",
        label: data.label || "Normal / Low Risk",
        confidence: confidenceValue,
        spamScore,
        safeScore,
        reasons: Array.isArray(data.reasons) ? data.reasons : [],
        dataset_stats: data.dataset_stats ?? null,
      };

      setResult(normalizedResult);

      setHistory((prev) =>
        [
          {
            id: Date.now() + Math.random(),
            preview:
              trimmedMessage.slice(0, 70) +
              (trimmedMessage.length > 70 ? "..." : ""),
            prediction: normalizedResult.prediction,
            label: normalizedResult.label,
            confidence: normalizedResult.confidence,
          },
          ...prev,
        ].slice(0, 5)
      );
    } catch (err) {
      setError(err.message || "Could not connect to the backend API.");
    } finally {
      setLoading(false);
    }
  };

  const fillExample = async (type) => {
    setError("");
    setResult(null);

    try {
      const response = await fetch(`/api/example/${type}`);
      const data = await parseApiResponse(response);

      if (!response.ok) {
        throw new Error(data.detail || "Failed to load a random example.");
      }

      setMessage(data.message || "");
    } catch (err) {
      setError(err.message || "Could not load a random example from the dataset.");
    }
  };

  const clearAll = () => {
    setMessage("");
    setResult(null);
    setError("");
  };

  return (
    <div
      className={`min-h-screen transition-colors ${
        darkMode ? "bg-slate-950 text-slate-100" : "bg-slate-100 text-slate-900"
      }`}
    >
      <Navbar darkMode={darkMode} setDarkMode={setDarkMode} />

      <main className="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:px-8 lg:py-10 xl:grid-cols-[minmax(0,2fr)_minmax(320px,1fr)]">
        <section className="min-w-0 space-y-6">
          <HeroSection darkMode={darkMode} />

          <MessageForm
            darkMode={darkMode}
            message={message}
            setMessage={setMessage}
            error={error}
            loading={loading}
            characterCount={characterCount}
            isOverSoftLimit={isOverSoftLimit}
            onAnalyze={handleAnalyze}
            onFillExample={fillExample}
            onClear={clearAll}
          />

          <VisualizationSection darkMode={darkMode} result={result} />
        </section>

        <aside className="min-w-0 space-y-6">
          <ResultCard
            darkMode={darkMode}
            result={result}
            loading={loading}
            error={error}
            riskTone={riskTone}
          />

          <SafetyTips darkMode={darkMode} />

          <RecentChecks darkMode={darkMode} history={history} />
        </aside>
      </main>
    </div>
  );
}

export default App;
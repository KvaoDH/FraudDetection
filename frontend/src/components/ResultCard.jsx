import {
  ShieldCheck,
  TriangleAlert,
  Loader2,
  CheckCircle2,
  XCircle,
} from "lucide-react";

function ResultCard({ darkMode, result, loading, error, riskTone }) {
  const badgeText = result
    ? String(result.label || "").toLowerCase().includes("phishing") ||
      String(result.label || "").toLowerCase().includes("account scam") ||
      String(result.label || "").toLowerCase().includes("account takeover")
      ? "phishing"
      : result.prediction === "spam"
      ? "spam"
      : "safe"
    : "";

  return (
    <div
      className={`rounded-3xl border p-5 shadow-sm sm:p-6 ${
        darkMode
          ? "border-slate-800 bg-slate-900"
          : "border-slate-200 bg-white"
      }`}
    >
      <div className="flex items-center justify-between gap-4">
        <h3 className="text-lg font-bold">Analysis result</h3>

        {result && riskTone && (
          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold ${riskTone.badge}`}
          >
            {result.prediction === "spam" ? (
              <TriangleAlert className="h-5 w-5" />
            ) : (
              <ShieldCheck className="h-5 w-5" />
            )}
            {badgeText}
          </span>
        )}
      </div>

      {!result && !loading && !error && (
        <div
          className={`mt-4 rounded-2xl border border-dashed p-5 text-sm leading-6 ${
            darkMode
              ? "border-slate-700 bg-slate-800 text-slate-400"
              : "border-slate-300 bg-slate-50 text-slate-500"
          }`}
        >
          Your prediction card will appear here after analysis.
        </div>
      )}

      {loading && (
        <div
          className={`mt-4 rounded-2xl border p-5 text-sm ${
            darkMode
              ? "border-slate-700 bg-slate-800 text-slate-300"
              : "border-slate-200 bg-slate-50 text-slate-600"
          }`}
        >
          <div className="mb-3 flex items-center gap-2 font-medium">
            <Loader2 className="h-4 w-4 animate-spin" />
            Processing input
          </div>
          <div
            className={`h-2 overflow-hidden rounded-full ${
              darkMode ? "bg-slate-700" : "bg-slate-200"
            }`}
          >
            <div
              className={`h-full w-2/3 animate-pulse rounded-full ${
                darkMode ? "bg-slate-500" : "bg-slate-400"
              }`}
            />
          </div>
        </div>
      )}

      {result && riskTone && (
        <div className={`mt-4 rounded-2xl border p-5 ${riskTone.card}`}>
          <div className={`flex items-start gap-3 ${riskTone.text}`}>
            <div className="mt-0.5">
              {result.prediction === "spam" ? (
                <TriangleAlert className="h-5 w-5" />
              ) : (
                <ShieldCheck className="h-5 w-5" />
              )}
            </div>

            <div>
              <h4 className="text-lg font-bold">{result.label}</h4>

              <div className="mt-2 space-y-1 text-sm">
                <p>
                  Suspicious score:{" "}
                  <span className="font-semibold">
                    {Number(result.spamScore ?? 0).toFixed(2)}%
                  </span>
                </p>
                <p>
                  Safe score:{" "}
                  <span className="font-semibold">
                    {Number(result.safeScore ?? 0).toFixed(2)}%
                  </span>
                </p>
              </div>
            </div>
          </div>

          <div
            className={`mt-4 rounded-2xl p-4 ${
              darkMode ? "bg-slate-900/40" : "bg-white/70"
            }`}
          >
            <p
              className={`mb-2 text-sm font-semibold ${
                darkMode ? "text-slate-200" : "text-slate-700"
              }`}
            >
              Why this result?
            </p>

            <ul
              className={`space-y-2 text-sm ${
                darkMode ? "text-slate-300" : "text-slate-700"
              }`}
            >
              {result.reasons.map((reason, index) => (
                <li key={index} className="flex items-start gap-2">
                  {result.prediction === "spam" ? (
                    <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-500" />
                  ) : (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  )}
                  <span>{reason}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}

export default ResultCard;
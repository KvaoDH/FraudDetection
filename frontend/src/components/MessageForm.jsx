import { Sparkles, Loader2, Info } from "lucide-react";

function MessageForm({
  darkMode,
  message,
  setMessage,
  error,
  loading,
  characterCount,
  isOverSoftLimit,
  onAnalyze,
  onFillExample,
  onClear,
}) {
  return (
    <div
      className={`overflow-hidden rounded-3xl border shadow-sm ${
        darkMode
          ? "border-slate-800 bg-slate-900"
          : "border-slate-200 bg-white"
      }`}
    >
      <div className="px-5 py-5 sm:px-6">
        <label
          htmlFor="message"
          className={`mb-2 block text-sm font-semibold ${
            darkMode ? "text-slate-200" : "text-slate-700"
          }`}
        >
          Suspicious content
        </label>

        <div className="relative">
          <textarea
            id="message"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Example: Your account has been suspended. Click the link below to verify immediately..."
            className={`min-h-[220px] w-full rounded-2xl border px-4 py-4 text-sm leading-6 outline-none transition sm:min-h-[260px] sm:text-base ${
              darkMode
                ? "border-slate-700 bg-slate-950 text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:ring-4 focus:ring-blue-950"
                : "border-slate-300 bg-white text-slate-800 placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
            }`}
          />

          {!message.trim() && (
            <div
              className={`pointer-events-none absolute right-3 top-3 hidden rounded-full px-2.5 py-1 text-xs sm:block ${
                darkMode
                  ? "bg-slate-800 text-slate-400"
                  : "bg-slate-100 text-slate-500"
              }`}
            >
              Paste text here
            </div>
          )}
        </div>

        <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => onFillExample("spam")}
              className={`rounded-xl border px-3 py-2 text-sm font-medium transition ${
                darkMode
                  ? "border-slate-700 bg-slate-800 text-slate-200 hover:bg-slate-700"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              Load spam example
            </button>

            <button
              type="button"
              onClick={() => onFillExample("safe")}
              className={`rounded-xl border px-3 py-2 text-sm font-medium transition ${
                darkMode
                  ? "border-slate-700 bg-slate-800 text-slate-200 hover:bg-slate-700"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              Load safe example
            </button>

            <button
              type="button"
              onClick={onClear}
              className={`rounded-xl border px-3 py-2 text-sm font-medium transition ${
                darkMode
                  ? "border-slate-700 bg-slate-900 text-slate-300 hover:bg-slate-800"
                  : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
              }`}
            >
              Clear
            </button>
          </div>

          <div
            className={`text-sm ${
              isOverSoftLimit
                ? "text-amber-600"
                : darkMode
                ? "text-slate-400"
                : "text-slate-500"
            }`}
          >
            {characterCount} characters
          </div>
        </div>

        {error && (
          <div className="mt-4 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-700">
            {error}
          </div>
        )}

        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <button
            onClick={onAnalyze}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-2xl bg-slate-900 px-4 py-3.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            {loading ? "Analyzing message..." : "Analyze message"}
          </button>

          <div
            className={`flex items-center gap-3 rounded-2xl border px-4 py-3 text-sm ${
              darkMode
                ? "border-slate-700 bg-slate-800 text-slate-300"
                : "border-slate-200 bg-slate-50 text-slate-600"
            }`}
          >
            <Info className="h-4 w-4 shrink-0" />
            Designed for strong readability and mobile-friendly use.
          </div>
        </div>
      </div>
    </div>
  );
}

export default MessageForm;
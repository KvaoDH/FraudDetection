function RecentChecks({ darkMode, history }) {
  return (
    <div
      className={`rounded-3xl border p-5 shadow-sm sm:p-6 ${
        darkMode
          ? "border-slate-800 bg-slate-900"
          : "border-slate-200 bg-white"
      }`}
    >
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-bold">Recent checks</h3>
        <span className={darkMode ? "text-xs text-slate-400" : "text-xs text-slate-500"}>
          Recent history
        </span>
      </div>

      {history.length === 0 ? (
        <p className={`mt-4 text-sm ${darkMode ? "text-slate-400" : "text-slate-500"}`}>
          No recent analysis yet.
        </p>
      ) : (
        <div className="mt-4 space-y-3">
          {history.map((item) => (
            <div
              key={item.id}
              className={`rounded-2xl border p-3 ${
                darkMode ? "border-slate-700" : "border-slate-200"
              }`}
            >
              <div className="flex items-center justify-between gap-3">
                <span
                  className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                    item.prediction === "spam"
                      ? "bg-red-100 text-red-700"
                      : "bg-emerald-100 text-emerald-700"
                  }`}
                >
                  {item.prediction}
                </span>

                <span className={darkMode ? "text-xs text-slate-400" : "text-xs text-slate-500"}>
                  {item.confidence}
                </span>
              </div>

              <p className={`mt-2 text-sm ${darkMode ? "text-slate-300" : "text-slate-600"}`}>
                {item.preview}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default RecentChecks;
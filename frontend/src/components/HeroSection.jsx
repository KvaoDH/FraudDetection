import { ShieldCheck } from "lucide-react";

function HeroSection({ darkMode }) {
  return (
    <div
      className={`mb-6 overflow-hidden rounded-3xl border shadow-sm ${
        darkMode
          ? "border-slate-800 bg-slate-900"
          : "border-slate-200 bg-white"
      }`}
    >
      <div className="px-5 py-5 sm:px-6">
        <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-blue-700">
          <ShieldCheck className="h-4 w-4" />
          Suspicious message checker
        </div>

        <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
          Check risky text before acting on it
        </h2>

        <p
          className={`mt-2 max-w-2xl text-sm leading-6 sm:text-base ${
            darkMode ? "text-slate-300" : "text-slate-600"
          }`}
        >
          Paste an email, SMS, or direct message below. This frontend is built
          to be clear, responsive, and easy to use.
        </p>
      </div>
    </div>
  );
}

export default HeroSection;
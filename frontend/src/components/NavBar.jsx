import { ShieldCheck, Sparkles, Moon, Sun } from "lucide-react";

function Navbar({ darkMode, setDarkMode }) {
  return (
    <header
      className={`border-b backdrop-blur ${
        darkMode
          ? "border-slate-800 bg-slate-900/90"
          : "border-slate-200 bg-white/90"
      }`}
    >
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <div className="rounded-2xl bg-slate-900 p-2 text-white shadow-sm">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <p
              className={`text-sm font-medium ${
                darkMode ? "text-slate-400" : "text-slate-500"
              }`}
            >
              SPAM SCANNER
            </p>
            <h1 className="text-lg font-bold sm:text-xl">
              Phishing & Spam Detection
            </h1>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div
            className={`hidden items-center gap-2 rounded-full border px-3 py-1.5 text-sm md:flex ${
              darkMode
                ? "border-slate-700 bg-slate-800 text-slate-300"
                : "border-slate-200 bg-slate-50 text-slate-600"
            }`}
          >
            <Sparkles className="h-4 w-4" />
            GroupHN2_4
          </div>

          <button
            type="button"
            onClick={() => setDarkMode(!darkMode)}
            className={`rounded-xl border px-3 py-2 transition ${
              darkMode
                ? "border-slate-700 bg-slate-800 text-slate-200 hover:bg-slate-700"
                : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {darkMode ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
          </button>
        </div>
      </div>
    </header>
  );
}

export default Navbar;
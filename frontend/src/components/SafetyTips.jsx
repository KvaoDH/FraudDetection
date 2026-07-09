import { Mail, MessageSquareText, ShieldCheck } from "lucide-react";

function SafetyTips({ darkMode }) {
  return (
    <div
      className={`rounded-3xl border p-5 shadow-sm sm:p-6 ${
        darkMode
          ? "border-slate-800 bg-slate-900"
          : "border-slate-200 bg-white"
      }`}
    >
      <h3 className="text-lg font-bold">Safety tips</h3>

      <ul
        className={`mt-4 space-y-3 text-sm leading-6 ${
          darkMode ? "text-slate-300" : "text-slate-600"
        }`}
      >
        <li className="flex gap-3">
          <Mail className="mt-1 h-4 w-4 shrink-0 text-slate-400" />
          <span>Check the sender and do not trust display names alone.</span>
        </li>

        <li className="flex gap-3">
          <MessageSquareText className="mt-1 h-4 w-4 shrink-0 text-slate-400" />
          <span>
            Avoid clicking urgent links asking for passwords, OTPs, or account
            verification.
          </span>
        </li>

        <li className="flex gap-3">
          <ShieldCheck className="mt-1 h-4 w-4 shrink-0 text-slate-400" />
          <span>
            When unsure, verify through an official channel instead of replying
            directly.
          </span>
        </li>
      </ul>
    </div>
  );
}

export default SafetyTips;
import Link from "next/link";
import { Match } from "@/lib/api";

function formatDate(dateStr?: string | null): string {
  if (!dateStr) return "غير محدد";
  const date = new Date(dateStr);
  return date.toLocaleString("ar-EG", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function MatchCard({ match }: { match: Match }) {
  const home = match.home_team?.name || "فريق";
  const away = match.away_team?.name || "فريق";

  return (
    <Link
      href={`/match/?id=${match.id}`}
      className="block bg-gray-900 rounded-xl p-4 shadow hover:shadow-lg hover:bg-gray-800 transition"
    >
      <div className="flex justify-between items-center text-xs text-gray-400 mb-3">
        <span className="bg-primary-600/20 text-primary-100 px-2 py-1 rounded-full">
          {match.competition || "بطولة"}
        </span>
        <span>{formatDate(match.utc_date)}</span>
      </div>

      <div className="flex items-center justify-between gap-2">
        <div className="flex-1 text-left">
          <p className="font-semibold text-sm">{home}</p>
        </div>
        <div className="text-center text-2xl font-bold text-gray-400">
          {match.score?.full_time?.home != null &&
          match.score?.full_time?.away != null
            ? `${match.score.full_time.home} : ${match.score.full_time.away}`
            : "VS"}
        </div>
        <div className="flex-1 text-right">
          <p className="font-semibold text-sm">{away}</p>
        </div>
      </div>

      <div className="mt-3 text-xs text-center">
        {match.status === "SCHEDULED" || match.status === "TIMED" ? (
          <span className="text-emerald-400">قادمة — اضغط للتحليل</span>
        ) : (
          <span className="text-gray-500">{match.status}</span>
        )}
      </div>
    </Link>
  );
}


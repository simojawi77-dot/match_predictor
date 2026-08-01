import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface StandingRow {
  position: number;
  team: { id: number; name: string; crest?: string };
  playedGames: number;
  points: number;
  goalsFor: number;
  goalsAgainst: number;
  goalDifference: number;
  form?: string;
}

const COMPETITIONS = [
  { code: "PL", name: "الدوري الإنجليزي الممتاز" },
  { code: "PD", name: "الدوري الإسباني" },
  { code: "SA", name: "الدوري الإيطالي" },
  { code: "BL1", name: "الدوري الألماني" },
  { code: "FL1", name: "الدوري الفرنسي" },
];

export default function StatsPage() {
  const [league, setLeague] = useState("PL");
  const [table, setTable] = useState<StandingRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    api
      .getStandings(league)
      .then((rows) => {
        setTable(rows);
        setError("");
      })
      .catch((err) => setError(err.message || "فشل تحميل الترتيب"))
      .finally(() => setLoading(false));
  }, [league]);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">لوحة الإحصائيات</h1>
        <select
          value={league}
          onChange={(e) => setLeague(e.target.value)}
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm"
        >
          {COMPETITIONS.map((c) => (
            <option key={c.code} value={c.code}>
              {c.name}
            </option>
          ))}
        </select>
      </div>

      {loading && <div className="text-center py-16 text-gray-400">جاري التحميل...</div>}

      {error && (
        <div className="bg-red-900/30 border border-red-700 text-red-200 rounded-lg p-4">
          {error}
        </div>
      )}

      {!loading && !error && (
        <div className="bg-gray-900 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-800 text-gray-400">
                <th className="px-3 py-3 text-right">#</th>
                <th className="px-3 py-3 text-right">الفريق</th>
                <th className="px-3 py-3">لعب</th>
                <th className="px-3 py-3">أهداف له</th>
                <th className="px-3 py-3">أهداف عليه</th>
                <th className="px-3 py-3">فارق</th>
                <th className="px-3 py-3">نقاط</th>
              </tr>
            </thead>
            <tbody>
              {table.map((row, idx) => (
                <tr
                  key={row.team.id}
                  className={`border-t border-gray-800 ${idx < 4 ? "text-emerald-300" : ""}`}
                >
                  <td className="px-3 py-3">{row.position}</td>
                  <td className="px-3 py-3 font-medium">{row.team.name}</td>
                  <td className="px-3 py-3 text-center">{row.playedGames}</td>
                  <td className="px-3 py-3 text-center">{row.goalsFor}</td>
                  <td className="px-3 py-3 text-center">{row.goalsAgainst}</td>
                  <td className="px-3 py-3 text-center">{row.goalDifference}</td>
                  <td className="px-3 py-3 text-center font-bold">{row.points}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}


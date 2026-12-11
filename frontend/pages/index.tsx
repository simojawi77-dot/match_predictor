import { useEffect, useState } from "react";
import { api, Match, MatchListResponse } from "@/lib/api";
import MatchCard from "@/components/MatchCard";

export default function MatchesPage() {
  const [data, setData] = useState<MatchListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("SCHEDULED");

  useEffect(() => {
    setLoading(true);
    api
      .getMatches({ status: filter })
      .then((res) => {
        setData(res);
        setError("");
      })
      .catch((err) => setError(err.message || "فشل تحميل المباريات"))
      .finally(() => setLoading(false));
  }, [filter]);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">المباريات</h1>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm"
        >
          <option value="SCHEDULED">القادمة</option>
          <option value="FINISHED">المنتهية</option>
          <option value="">الكل</option>
        </select>
      </div>

      {loading && (
        <div className="text-center py-16 text-gray-400">جاري التحميل...</div>
      )}

      {error && (
        <div className="bg-red-900/30 border border-red-700 text-red-200 rounded-lg p-4">
          <p>{error}</p>
          <a
            className="underline mt-2 inline-block text-sm"
            href="/api/matches/data-status"
            target="_blank"
            rel="noreferrer"
          >
            فحص إعدادات جلب البيانات (بلا استهلاك API)
          </a>
        </div>
      )}

      {!loading && !error && data && (
        <>
          <p className="text-sm text-gray-400 mb-4">
            {data.count} مباراة — اضغط على أي مباراة لتحليلها والتنبؤ بنتيجتها
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {data.matches.map((match: Match) => (
              <MatchCard key={match.id} match={match} />
            ))}
          </div>
          {data.matches.length === 0 && (
            <div className="text-center py-16 text-gray-500">
              لا توجد مباريات بهذه الحالة.
            </div>
          )}
        </>
      )}
    </div>
  );
}


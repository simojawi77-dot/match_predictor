import { useRouter } from "next/router";
import { useEffect, useState } from "react";
import { api, AnalysisResult } from "@/lib/api";
import PredictionResult from "@/components/PredictionResult";
import NewsList from "@/components/NewsList";
import FactorsList from "@/components/FactorsList";

export default function MatchAnalysisPage() {
  const router = useRouter();
  const { id } = router.query;
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!router.isReady) return;
    const candidate = Array.isArray(id) ? id[0] : id;
    const matchId = Number(candidate);
    if (!candidate || !Number.isSafeInteger(matchId) || matchId <= 0) {
      setLoading(false);
      setError("معرّف المباراة غير صالح.");
      return;
    }
    let active = true;
    setLoading(true);
    api
      .getAnalysis(matchId)
      .then((res) => {
        if (!active) return;
        setResult(res);
        setError("");
      })
      .catch((err) => {
        if (active) setError(err.message || "فشل تحليل المباراة");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [router.isReady, id]);

  if (loading) {
    return (
      <div className="text-center py-24 text-gray-400">
        جاري التحليل الشامل للمباراة... قد يستغرق هذا بعض الوقت
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/30 border border-red-700 text-red-200 rounded-lg p-4">
        {error}
      </div>
    );
  }

  if (!result) return null;

  return (
    <div className="space-y-6">
      <div className="bg-gray-900 rounded-xl p-6 text-center">
        <h1 className="text-2xl font-bold mb-1">
          {result.home_team} ضد {result.away_team}
        </h1>
        <p className="text-gray-400">{result.competition}</p>
      </div>

      <PredictionResult result={result} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-gray-900 rounded-xl p-5">
          <h2 className="text-lg font-bold mb-3 text-primary-200">
            العوامل المؤثرة
          </h2>
          <FactorsList factors={result.factors} />
        </section>

        <section className="bg-gray-900 rounded-xl p-5">
          <h2 className="text-lg font-bold mb-3 text-primary-200">
            تحليل الأخبار
          </h2>
          <NewsList news={result.news} />
        </section>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-gray-900 rounded-xl p-5">
          <h2 className="text-lg font-bold mb-3 text-primary-200">
            الغيابات والإصابات
          </h2>
          {result.injuries.length === 0 ? (
            <p className="text-gray-400 text-sm">لم تتوفر غيابات موثقة في البيانات الحالية، وهذا لا يثبت غياب الإصابات.</p>
          ) : (
            <ul className="space-y-2">
              {result.injuries.map((injury, idx) => (
                <li key={idx} className="bg-gray-800 rounded-lg p-3 text-sm">
                  <div className="flex justify-between">
                    <span className="font-semibold">{injury.player}</span>
                    <span className="text-red-400">
                      تأثير: {injury.impact_score}
                    </span>
                  </div>
                  <div className="text-xs text-gray-400">
                    النوع: {injury.type} — الحالة: {injury.severity}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="bg-gray-900 rounded-xl p-5">
          <h2 className="text-lg font-bold mb-3 text-primary-200">
            أهمية المباراة
          </h2>
          <ul className="space-y-2">
            {result.importance.map((imp, idx) => (
              <li key={idx} className="bg-gray-800 rounded-lg p-3 text-sm">
                <div className="flex justify-between">
                  <span className="font-semibold">{imp.name}</span>
                  <span className="text-gray-400">وزن: {imp.weight}</span>
                </div>
                <p className="text-xs text-gray-400">{imp.description}</p>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-gray-900 rounded-xl p-5">
          <h2 className="text-lg font-bold mb-3 text-primary-200">
            المدربون
          </h2>
          {result.coaches.map((coach, idx) => (
            <div key={idx} className="bg-gray-800 rounded-lg p-3 mb-2 text-sm">
              <p className="font-semibold">{coach.name}</p>
              <p className="text-xs text-gray-400">
                الأسلوب: {coach.style} — مرونة تكتيكية: {coach.tactical_flexibility}
              </p>
              <p className="text-xs text-gray-400">
                الأداء أمام الكبار: {coach.big_match_rating} — خارج الأرض: {coach.away_rating}
              </p>
            </div>
          ))}
        </section>

        <section className="bg-gray-900 rounded-xl p-5">
          <h2 className="text-lg font-bold mb-3 text-primary-200">
            الظروف الخارجية
          </h2>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between bg-gray-800 rounded-lg p-3">
              <span className="text-gray-400">الحكم</span>
              <span>{result.conditions?.referee || "غير محدد"}</span>
            </div>
            <div className="flex justify-between bg-gray-800 rounded-lg p-3">
              <span className="text-gray-400">الجمهور المتوقع</span>
              <span>
                {result.conditions?.attendance
                  ? result.conditions.attendance.toLocaleString("ar-EG")
                  : "غير محدد"}
              </span>
            </div>
            <div className="flex justify-between bg-gray-800 rounded-lg p-3">
              <span className="text-gray-400">السفر</span>
              <span>
                {result.conditions?.travel_distance
                  ? `~${result.conditions.travel_distance} كم`
                  : "غير محدد"}
              </span>
            </div>
            {result.conditions?.notes.map((note, idx) => (
              <p key={idx} className="text-xs text-gray-400 bg-gray-800/60 rounded-lg p-2">
                • {note}
              </p>
            ))}
          </div>
        </section>
      </div>

      <section className="bg-gray-900 rounded-xl p-5">
        <h2 className="text-lg font-bold mb-3 text-primary-200">
          ملخص التحليل
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div>
            <p className="font-semibold text-emerald-400 mb-2">
              عوامل إيجابية
            </p>
            <ul className="space-y-1 text-gray-300">
              {result.positive_factors.map((f, idx) => (
                <li key={idx}>✓ {f}</li>
              ))}
            </ul>
          </div>
          <div>
            <p className="font-semibold text-red-400 mb-2">عوامل سلبية</p>
            <ul className="space-y-1 text-gray-300">
              {result.negative_factors.map((f, idx) => (
                <li key={idx}>✗ {f}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}


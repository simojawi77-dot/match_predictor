import { AnalysisResult } from "@/lib/api";

export default function PredictionResult({ result }: { result: AnalysisResult }) {
  const levels: Record<string, string> = {
    high: "مرتفع",
    medium: "متوسط",
    low: "منخفض",
  };

  return (
    <div className="bg-gray-900 rounded-xl p-6">
      <h2 className="text-xl font-bold mb-4 text-primary-200">
        توقع نتيجة المباراة
      </h2>

      <div className="grid grid-cols-3 gap-4 text-center mb-6">
        <div className="bg-emerald-900/40 rounded-lg p-4">
          <p className="text-sm text-gray-300 mb-1">فوز {result.home_team}</p>
          <p className="text-3xl font-bold text-emerald-400">
            {result.home_win_probability}%
          </p>
        </div>
        <div className="bg-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-300 mb-1">التعادل</p>
          <p className="text-3xl font-bold text-gray-200">
            {result.draw_probability}%
          </p>
        </div>
        <div className="bg-blue-900/40 rounded-lg p-4">
          <p className="text-sm text-gray-300 mb-1">فوز {result.away_team}</p>
          <p className="text-3xl font-bold text-blue-400">
            {result.away_win_probability}%
          </p>
        </div>
      </div>

      <div className="flex items-center justify-between bg-gray-800 rounded-lg px-4 py-3 mb-4">
        <div>
          <p className="text-sm text-gray-400">النتيجة المتوقعة</p>
          <p className="text-2xl font-bold">{result.predicted_score}</p>
        </div>
        <div className="text-left">
          <p className="text-sm text-gray-400">مستوى الثقة</p>
          <p className="text-lg font-bold">
            {Math.round(result.confidence * 100)}% — {levels[result.level]}
          </p>
        </div>
      </div>

      <div className="text-sm text-gray-300 leading-relaxed bg-gray-800/60 rounded-lg p-4">
        <span className="font-bold text-primary-300">سبب التوقع: </span>
        {result.reason}
      </div>
    </div>
  );
}


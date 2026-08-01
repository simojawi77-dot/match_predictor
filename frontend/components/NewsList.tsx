import { NewsItem } from "@/lib/api";

const categoryColors: Record<string, string> = {
  confirmed: "bg-emerald-500/20 text-emerald-300",
  doubtful: "bg-yellow-500/20 text-yellow-300",
  fake: "bg-red-500/20 text-red-300",
};

export default function NewsList({ news }: { news: NewsItem[] }) {
  if (news.length === 0) {
    return (
      <div className="text-gray-400 text-sm">لا توجد أخبار متاحة حالياً.</div>
    );
  }

  return (
    <div className="space-y-3">
      {news.slice(0, 8).map((item, idx) => (
        <div key={idx} className="bg-gray-800 rounded-lg p-3">
          <div className="flex items-center justify-between gap-2 mb-1">
            <span
              className={`text-xs px-2 py-0.5 rounded-full ${categoryColors[item.category] || "bg-gray-500/20 text-gray-300"}`}
            >
              {item.category_label} ({Math.round(item.confidence * 100)}%)
            </span>
            <span className="text-xs text-gray-500">{item.source}</span>
          </div>
          <p className="text-sm">{item.title}</p>
          {item.reason && (
            <p className="text-xs text-gray-400 mt-1">{item.reason}</p>
          )}
        </div>
      ))}
    </div>
  );
}


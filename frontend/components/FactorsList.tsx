import { Factor } from "@/lib/api";

export default function FactorsList({ factors }: { factors: Factor[] }) {
  if (factors.length === 0) {
    return <div className="text-gray-400 text-sm">لا توجد عوامل متاحة.</div>;
  }

  return (
    <div className="space-y-2">
      {factors.map((f, idx) => {
        const color =
          f.impact === "positive"
            ? "text-emerald-400"
            : f.impact === "negative"
              ? "text-red-400"
              : "text-gray-300";
        return (
          <div
            key={idx}
            className="flex items-start justify-between gap-3 bg-gray-800 rounded-lg p-3"
          >
            <div>
              <p className="font-semibold text-sm">{f.name}</p>
              <p className="text-xs text-gray-400">{f.description}</p>
            </div>
            <span className={`font-bold text-sm ${color}`}>
              {f.value > 0 ? "+" : ""}
              {f.value}
            </span>
          </div>
        );
      })}
    </div>
  );
}


import { useState, FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { reportsApi } from "../api/reports";
import { Zap } from "lucide-react";

export function NewReportPage() {
  const [ticker, setTicker] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const report = await reportsApi.create(ticker.toUpperCase().trim(), companyName.trim());
      await reportsApi.run(report.id);
      navigate(`/reports/${report.id}`);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      setError(message || "Failed to start pipeline");
      setLoading(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">New Research Report</h1>
        <p className="text-sm text-gray-500 mt-0.5">
          EquiBot will run the full 6-agent pipeline and generate a 30-50 page institutional research report.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-gray-200 p-6">
        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1.5">Ticker Symbol</label>
            <input
              type="text"
              value={ticker}
              onChange={(e) => setTicker(e.target.value.toUpperCase())}
              required
              maxLength={10}
              placeholder="e.g. AAPL"
              className="w-full px-3 py-2.5 border border-gray-300 rounded-lg text-sm font-mono uppercase focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1.5">Company Name</label>
            <input
              type="text"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              required
              placeholder="e.g. Apple Inc."
              className="w-full px-3 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
            />
          </div>

          {error && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
              {error}
            </div>
          )}

          {/* Pipeline preview */}
          <div className="bg-gray-50 rounded-xl p-4 border border-gray-100">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Pipeline</p>
            <div className="grid grid-cols-3 gap-2">
              {["Market Data", "Valuation", "Regulatory", "Sentiment", "Writer", "Editor"].map((step) => (
                <div key={step} className="text-center bg-white rounded-lg p-2 border border-gray-100">
                  <p className="text-xs font-medium text-gray-700">{step}</p>
                </div>
              ))}
            </div>
          </div>

          <button
            type="submit"
            disabled={loading || !ticker || !companyName}
            className="w-full flex items-center justify-center gap-2 bg-blue-600 text-white py-3 rounded-xl font-medium text-sm hover:bg-blue-700 disabled:opacity-40 transition-colors"
          >
            <Zap size={16} />
            {loading ? "Starting pipeline..." : "Generate Research Report"}
          </button>
        </form>
      </div>
    </div>
  );
}

import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Filter, Search, X } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { PaperCard } from "../components/PaperCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { ClusterList, Overview, PaperFilters } from "../types/api";

const PAGE_SIZE = 10;
const PRIMARY_BLUE = "#2563eb";

export default function ExplorerPage() {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [year, setYear] = useState("");
  const [category, setCategory] = useState("");
  const [cluster, setCluster] = useState("");
  const [page, setPage] = useState(1);
  const options = useResource(async (signal) => Promise.all([api.overview(signal), api.clusters(signal)]));

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(query.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [query]);

  useEffect(() => setPage(1), [year, category, cluster]);

  const filters = useMemo<PaperFilters>(
    () => ({
      page,
      page_size: PAGE_SIZE,
      ...(search ? { search } : {}),
      ...(year ? { year: Number(year) } : {}),
      ...(category ? { category } : {}),
      ...(cluster ? { cluster_id: Number(cluster) } : {}),
    }),
    [page, search, year, category, cluster]
  );

  const results = useResource((signal) => api.papers(filters, signal), [page, search, year, category, cluster]);

  const overview = options.data?.[0] as Overview | undefined;
  const clusterData = options.data?.[1] as ClusterList | undefined;

  const clearFilters = () => {
    setQuery("");
    setSearch("");
    setYear("");
    setCategory("");
    setCluster("");
    setPage(1);
  };

  const hasFilters = Boolean(search || year || category || cluster);

  const yearChartData = useMemo(() => {
    if (!overview?.yearly_sample_counts) return [];
    return Object.entries(overview.yearly_sample_counts)
      .sort(([a], [b]) => Number(a) - Number(b))
      .map(([yr, count]) => ({
        year: yr,
        count,
        selected: year === yr,
        isPartial: Number(yr) === 2026,
      }));
  }, [overview, year]);

  return (
    <div className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">RESEARCH CORPUS EXPLORATION</p>
        <h1>Research Literature Explorer</h1>
        <p className="page-subtitle">
          Search paper titles and abstracts across all 5,000 arXiv preprints, with filters for publication year, arXiv category, or discovered cluster.
        </p>
      </section>

      {/* Corpus Year Distribution Chart */}
      {yearChartData.length > 0 && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Preprint Volume by Publication Year (Click Bar to Filter)</h2>
              <p>5,000 total preprints sampled from 2022 to 2026 (partial)</p>
            </div>
            <span className="subtle-badge">Temporal Overview</span>
          </div>
          <div className="chart-wrap" style={{ height: "180px" }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={yearChartData} margin={{ left: -15, right: 15, top: 8, bottom: 4 }}>
                <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                <XAxis dataKey="year" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip
                  formatter={(val: any) => [`${Number(val).toLocaleString()} papers`, "Sample Volume"]}
                  labelFormatter={(lbl) => `${lbl}${Number(lbl) === 2026 ? " (partial through Nov)" : ""}`}
                />
                <Bar
                  dataKey="count"
                  radius={[4, 4, 0, 0]}
                  barSize={32}
                  cursor="pointer"
                  onClick={(entry: any) => {
                    setYear(year === entry.year ? "" : entry.year);
                  }}
                >
                  {yearChartData.map((entry) => (
                    <Cell
                      key={entry.year}
                      fill={entry.year === year ? PRIMARY_BLUE : "rgba(59, 130, 246, 0.35)"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="chart-footnote">
            {year ? `Filtered by ${year}. Click again to view all years.` : "Click any year bar to filter papers. 2026 preprints are partial through November."}
          </p>
        </section>
      )}

      <section className="panel explorer-controls">
        <label className="search-field">
          <Search size={18} />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search papers by keyword, concept, or author (e.g. transformer, reinforcement learning)..."
            maxLength={200}
            aria-label="Search papers by title or abstract"
          />
          {query && (
            <button className="clear-search" onClick={() => setQuery("")} aria-label="Clear search">
              <X size={16} />
            </button>
          )}
        </label>

        <div className="filter-row">
          <span className="filter-label">
            <Filter size={15} /> Filters:
          </span>
          <select
            className="select"
            style={{ width: "auto" }}
            value={year}
            onChange={(event) => setYear(event.target.value)}
            aria-label="Filter by publication year"
          >
            <option value="">All Publication Years</option>
            {Object.keys(overview?.yearly_sample_counts ?? {})
              .sort()
              .map((item) => (
                <option key={item} value={item}>
                  {item}
                  {Number(item) ===
                  Math.max(
                    ...Object.keys(overview?.yearly_sample_counts ?? { "0": 0 }).map(Number)
                  )
                    ? " · partial"
                    : ""}
                </option>
              ))}
          </select>

          <select
            className="select"
            style={{ width: "auto" }}
            value={category}
            onChange={(event) => setCategory(event.target.value)}
            aria-label="Filter by category"
          >
            <option value="">All arXiv Categories</option>
            {overview?.top_categories.map((item) => (
              <option key={item.category} value={item.category}>
                {item.category}
              </option>
            ))}
          </select>

          <select
            className="select"
            style={{ width: "auto" }}
            value={cluster}
            onChange={(event) => setCluster(event.target.value)}
            aria-label="Filter by cluster"
          >
            <option value="">All Discovered Clusters</option>
            {clusterData?.clusters.map((item) => (
              <option key={item.cluster_id} value={item.cluster_id}>
                Cluster {item.cluster_id.toString().padStart(2, "0")} · {item.cluster_name}
              </option>
            ))}
          </select>

          {hasFilters && (
            <button className="button button-quiet" onClick={clearFilters}>
              Clear Filters
            </button>
          )}
        </div>
      </section>

      <div className="results-heading">
        <div>
          <strong style={{ color: "var(--text-title)", fontSize: "15px" }}>
            {results.data?.total.toLocaleString() ?? "—"}
          </strong>{" "}
          <span style={{ color: "var(--text-body)" }}>matching papers</span>{" "}
          {hasFilters && <span style={{ color: "var(--text-muted)", fontSize: "12px" }}>for current filters</span>}
        </div>
        <span style={{ color: "var(--text-muted)", fontFamily: "monospace", fontSize: "12px" }}>
          Page {results.data?.page ?? page} of {results.data?.pages ?? "—"}
        </span>
      </div>

      {results.loading ? (
        <LoadingState label="Searching research literature corpus..." />
      ) : results.error ? (
        <ErrorState message={results.error} retry={results.retry} />
      ) : results.data?.papers.length ? (
        <>
          <div className="paper-list">
            {results.data.papers.map((paper) => (
              <PaperCard key={paper.paper_id} paper={paper} />
            ))}
          </div>
          <div className="pagination">
            <span>
              Showing {((results.data.page - 1) * results.data.page_size + 1).toLocaleString()}–
              {Math.min(
                results.data.page * results.data.page_size,
                results.data.total
              ).toLocaleString()}{" "}
              of {results.data.total.toLocaleString()}
            </span>
            <div>
              <button
                className="button button-quiet"
                onClick={() => setPage((value) => Math.max(1, value - 1))}
                disabled={results.data.page <= 1}
              >
                <ChevronLeft size={16} />
                Previous
              </button>
              <button
                className="button button-quiet"
                onClick={() => setPage((value) => value + 1)}
                disabled={results.data.page >= results.data.pages}
              >
                Next
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        </>
      ) : (
        <EmptyState
          title="No papers match those filters"
          message="Try broadening your search query or clearing one or more category/year filters."
        />
      )}
    </div>
  );
}

import { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Filter, Search, X } from "lucide-react";
import { PaperCard } from "../components/PaperCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { ClusterList, Overview, PaperFilters } from "../types/api";

const PAGE_SIZE = 10;

export default function ExplorerPage() {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [year, setYear] = useState("");
  const [category, setCategory] = useState("");
  const [cluster, setCluster] = useState("");
  const [page, setPage] = useState(1);
  const options = useResource(async (signal) => Promise.all([api.overview(signal), api.clusters(signal)]));

  useEffect(() => {
    const timer = window.setTimeout(() => { setSearch(query.trim()); setPage(1); }, 300);
    return () => window.clearTimeout(timer);
  }, [query]);

  useEffect(() => setPage(1), [year, category, cluster]);
  const filters = useMemo<PaperFilters>(() => ({
    page, page_size: PAGE_SIZE,
    ...(search ? { search } : {}),
    ...(year ? { year: Number(year) } : {}),
    ...(category ? { category } : {}),
    ...(cluster ? { cluster_id: Number(cluster) } : {}),
  }), [page, search, year, category, cluster]);
  const results = useResource((signal) => api.papers(filters, signal), [page, search, year, category, cluster]);

  const overview = options.data?.[0] as Overview | undefined;
  const clusterData = options.data?.[1] as ClusterList | undefined;
  const clearFilters = () => { setQuery(""); setSearch(""); setYear(""); setCategory(""); setCluster(""); setPage(1); };
  const hasFilters = Boolean(search || year || category || cluster);

  return <div className="page-stack">
    <section className="page-heading"><p className="eyebrow">DISCOVER THE CORPUS</p><h1>Research explorer</h1><p className="page-subtitle">Search paper titles and abstracts, then refine by publication year, category, or saved cluster.</p></section>
    <section className="panel explorer-controls">
      <label className="search-field"><Search size={18} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search papers by title or abstract…" maxLength={200} aria-label="Search papers by title or abstract" />{query && <button className="clear-search" onClick={() => setQuery("")} aria-label="Clear search"><X size={15} /></button>}</label>
      <div className="filter-row"><span className="filter-label"><Filter size={15} />Filters</span>
        <select value={year} onChange={(event) => setYear(event.target.value)} aria-label="Filter by publication year"><option value="">All years</option>{Object.keys(overview?.yearly_sample_counts ?? {}).sort().map((item) => <option key={item} value={item}>{item}{Number(item) === Math.max(...Object.keys(overview?.yearly_sample_counts ?? {"0": 0}).map(Number)) ? " · incomplete" : ""}</option>)}</select>
        <select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter by category"><option value="">All categories</option>{overview?.top_categories.map((item) => <option key={item.category} value={item.category}>{item.category}</option>)}</select>
        <select value={cluster} onChange={(event) => setCluster(event.target.value)} aria-label="Filter by cluster"><option value="">All clusters</option>{clusterData?.clusters.map((item) => <option key={item.cluster_id} value={item.cluster_id}>Cluster {item.cluster_id} · {item.cluster_name}</option>)}</select>
        {hasFilters && <button className="button button-quiet" onClick={clearFilters}>Clear filters</button>}
      </div>
      {options.error && <p className="inline-warning">Filter options could not be loaded: {options.error}. Search and pagination remain available.</p>}
    </section>
    <div className="results-heading"><div><strong>{results.data?.total.toLocaleString() ?? "—"}</strong> matching papers {hasFilters && <span>for the selected filters</span>}</div><span>Page {results.data?.page ?? page} of {results.data?.pages ?? "—"}</span></div>
    {results.loading ? <LoadingState label="Searching the research corpus" /> : results.error ? <ErrorState message={results.error} retry={results.retry} /> : results.data?.papers.length ? <>
      <div className="paper-list">{results.data.papers.map((paper) => <PaperCard key={paper.paper_id} paper={paper} />)}</div>
      <div className="pagination"><span>Showing {((results.data.page - 1) * results.data.page_size + 1).toLocaleString()}–{Math.min(results.data.page * results.data.page_size, results.data.total).toLocaleString()} of {results.data.total.toLocaleString()}</span><div><button className="button button-quiet" onClick={() => setPage((value) => Math.max(1, value - 1))} disabled={results.data.page <= 1}><ChevronLeft size={16} />Previous</button><button className="button button-quiet" onClick={() => setPage((value) => value + 1)} disabled={results.data.page >= results.data.pages}>Next<ChevronRight size={16} /></button></div></div>
    </> : <EmptyState title="No papers match those filters" message="Try a broader search or clear one or more filters." />}
  </div>;
}

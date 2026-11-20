import { AlertCircle, LoaderCircle, RefreshCw, SearchX } from "lucide-react";

export function LoadingState({ label = "Loading research data" }: { label?: string }) {
  return <div className="loading-state" role="status" aria-label={label}>
    <div className="loading-label"><LoaderCircle className="spin" size={17} /><span>{label}</span></div>
    <div className="loading-skeleton-grid"><i /><i /><i /></div>
    <div className="loading-skeleton"><i /><i /><i /><i /></div>
  </div>;
}

export function ErrorState({ message, retry }: { message: string; retry: () => void }) {
  return <div className="state-card state-error" role="alert"><AlertCircle size={20} /><div><strong>We couldn’t load this view</strong><p>{message}</p><button className="button button-quiet" onClick={retry}><RefreshCw size={15} /> Try again</button></div></div>;
}

export function EmptyState({ title, message }: { title: string; message: string }) {
  return <div className="state-card state-empty"><SearchX size={20} /><div><strong>{title}</strong><p>{message}</p></div></div>;
}

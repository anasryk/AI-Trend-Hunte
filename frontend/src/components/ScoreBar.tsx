export function ScoreBar({ label, score, tone = "blue" }: { label: string; score: number; tone?: "blue" | "green" }) {
  return <div className="score-row"><div className="score-heading"><span>{label}</span><strong>{score.toFixed(1)}</strong></div><div className="score-track" title={`${label}: ${score.toFixed(1)} out of 100`}><span className={tone} style={{ width: `${Math.min(100, Math.max(0, score))}%` }} /></div></div>;
}

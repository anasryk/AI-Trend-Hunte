"""Collect a balanced, deduplicated arXiv research-paper sample."""

from __future__ import annotations

import csv
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from pathlib import Path
import requests


API_URL = "https://export.arxiv.org/api/query"
CATEGORIES = ("cs.AI", "cs.LG", "cs.CV", "cs.RO", "cs.CL", "cs.IR")
TARGET_PAPERS = 5_000
PAGE_SIZE = 500
REQUEST_INTERVAL_SECONDS = 3.0
MAX_RETRIES = 5
ATOM_NS = "{http://www.w3.org/2005/Atom}"
OPENSEARCH_NS = "{http://a9.com/-/spec/opensearch/1.1/}"
FIELDS = (
    "paper_id",
    "title",
    "abstract",
    "published",
    "updated",
    "authors",
    "categories",
    "paper_url",
)


class ArxivClient:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "AI-Trend-Hunter/1.0 (arXiv API research dataset)",
                "Accept": "application/atom+xml",
            }
        )
        self.last_request_started = 0.0

    def get_feed(self, params: dict[str, str | int]) -> ET.Element:
        retry_delay = 0.0
        for attempt in range(1, MAX_RETRIES + 1):
            elapsed = time.monotonic() - self.last_request_started
            wait = max(REQUEST_INTERVAL_SECONDS - elapsed, retry_delay)
            if wait > 0:
                time.sleep(wait)

            self.last_request_started = time.monotonic()
            try:
                response = self.session.get(API_URL, params=params, timeout=(15, 90))
            except requests.RequestException as error:
                if attempt == MAX_RETRIES:
                    raise RuntimeError(
                        f"arXiv request failed after {MAX_RETRIES} attempts: {error}"
                    ) from error
                retry_delay = min(REQUEST_INTERVAL_SECONDS * (2 ** (attempt - 1)), 60)
                print(
                    f"Network error on attempt {attempt}/{MAX_RETRIES}: {error}. "
                    f"Retrying after {retry_delay:.0f}s.",
                    file=sys.stderr,
                    flush=True,
                )
                continue

            if response.status_code == 429 or response.status_code >= 500:
                if attempt == MAX_RETRIES:
                    response.raise_for_status()
                retry_after = response.headers.get("Retry-After")
                try:
                    retry_delay = max(
                        REQUEST_INTERVAL_SECONDS,
                        float(retry_after) if retry_after else 0.0,
                    )
                except ValueError:
                    retry_delay = REQUEST_INTERVAL_SECONDS * (2 ** (attempt - 1))
                retry_delay = min(retry_delay, 60)
                print(
                    f"arXiv returned HTTP {response.status_code} on attempt "
                    f"{attempt}/{MAX_RETRIES}; retrying after {retry_delay:.0f}s.",
                    file=sys.stderr,
                    flush=True,
                )
                continue

            response.raise_for_status()
            try:
                root = ET.fromstring(response.content)
            except ET.ParseError as error:
                raise RuntimeError(f"Could not parse arXiv Atom response: {error}") from error

            if root.tag != f"{ATOM_NS}feed":
                message = " ".join("".join(root.itertext()).split())
                raise RuntimeError(f"Unexpected arXiv API response: {message or root.tag}")
            return root

        raise RuntimeError("arXiv request failed without a response")


def _parse_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _format_datetime(value: datetime) -> str:
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def _read_entry(entry: ET.Element) -> tuple[dict[str, str] | None, str | None]:
    entry_id = entry.findtext(f"{ATOM_NS}id", default="").strip()
    paper_url = entry_id
    paper_id = entry_id.rstrip("/").rsplit("/", 1)[-1]
    paper_id = re.sub(r"v\d+$", "", paper_id)

    title_node = entry.find(f"{ATOM_NS}title")
    abstract_node = entry.find(f"{ATOM_NS}summary")
    title = "".join(title_node.itertext()) if title_node is not None else ""
    abstract = "".join(abstract_node.itertext()) if abstract_node is not None else ""

    if not paper_id:
        return None, "paper_id"
    if not title.strip():
        return None, "title"
    if not abstract.strip():
        return None, "abstract"

    published_value = entry.findtext(f"{ATOM_NS}published", default="")
    updated_value = entry.findtext(f"{ATOM_NS}updated", default="")
    try:
        published = _format_datetime(_parse_datetime(published_value))
        updated = _format_datetime(_parse_datetime(updated_value))
    except ValueError:
        return None, "date"

    authors = [
        "".join(node.itertext())
        for node in entry.findall(f"{ATOM_NS}author/{ATOM_NS}name")
    ]
    categories = [
        category.attrib["term"]
        for category in entry.findall(f"{ATOM_NS}category")
        if category.attrib.get("term")
    ]

    return (
        {
            "paper_id": paper_id,
            "title": title,
            "abstract": abstract,
            "published": published,
            "updated": updated,
            "authors": "; ".join(authors),
            "categories": "; ".join(categories),
            "paper_url": paper_url or f"https://arxiv.org/abs/{paper_id}",
        },
        None,
    )


def _query_for_year(year: int, today: date) -> tuple[str, str]:
    start = f"{year}01010000"
    end_date = min(date(year, 12, 31), today)
    end = f"{end_date:%Y%m%d}2359"
    category_query = " OR ".join(f"cat:{category}" for category in CATEGORIES)
    return f"({category_query}) AND submittedDate:[{start} TO {end}]", start


def _fetch_sort_quota(
    client: ArxivClient,
    year: int,
    query: str,
    sort_order: str,
    quota: int,
    seen_ids: set[str],
    missing: dict[str, int],
    today: date,
) -> list[dict[str, str]]:
    collected: list[dict[str, str]] = []
    start = 0
    while len(collected) < quota:
        page_size = min(PAGE_SIZE, quota - len(collected))
        feed = client.get_feed(
            {
                "search_query": query,
                "start": start,
                "max_results": page_size,
                "sortBy": "submittedDate",
                "sortOrder": sort_order,
            }
        )
        entries = feed.findall(f"{ATOM_NS}entry")
        total_node = feed.find(f"{OPENSEARCH_NS}totalResults")
        total = int(total_node.text) if total_node is not None and total_node.text else 0
        print(
            f"{year} {sort_order}: page start={start}, received={len(entries)}, "
            f"API matches={total}, accepted this sort={len(collected)}/{quota}",
            flush=True,
        )

        for entry in entries:
            row, invalid_field = _read_entry(entry)
            if row is None:
                missing[invalid_field or "unknown"] = (
                    missing.get(invalid_field or "unknown", 0) + 1
                )
                continue

            paper_id = row["paper_id"]
            if paper_id in seen_ids:
                missing["duplicate"] = missing.get("duplicate", 0) + 1
                continue
            seen_ids.add(paper_id)

            published_date = _parse_datetime(row["published"]).date()
            if published_date < date(2022, 1, 1) or published_date > today:
                missing["out_of_range"] = missing.get("out_of_range", 0) + 1
                continue
            if published_date.year != year:
                missing["query_year_mismatch"] = missing.get("query_year_mismatch", 0) + 1
                continue
            collected.append(row)
            if len(collected) == quota:
                break

        if not entries or start + len(entries) >= total:
            break
        start += len(entries)

    return collected


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def collect_papers(
    target: int = TARGET_PAPERS,
    output_path: Path | None = None,
) -> tuple[list[dict[str, str]], dict[str, int], list[str]]:
    if target <= 0:
        raise ValueError("target must be greater than zero")

    project_root = Path(__file__).resolve().parents[1]
    output = output_path or project_root / "data" / "raw" / "arxiv_papers.csv"
    today = datetime.now(timezone.utc).date()
    years = list(range(2022, today.year + 1))
    base_quota, remainder = divmod(target, len(years))
    client = ArxivClient()
    seen_ids: set[str] = set()
    missing: dict[str, int] = {}
    rows: list[dict[str, str]] = []
    errors: list[str] = []

    print(
        f"Collecting up to {target:,} unique arXiv papers for {years[0]}-{today}; "
        f"categories: {', '.join(CATEGORIES)}",
        flush=True,
    )
    try:
        for year_index, year in enumerate(years):
            year_quota = base_quota + (1 if year_index < remainder else 0)
            query, _ = _query_for_year(year, today)
            early_quota = year_quota // 2
            late_quota = year_quota - early_quota
            print(f"\nYear {year}: target {year_quota:,}", flush=True)

            for sort_order, quota in (
                ("ascending", early_quota),
                ("descending", late_quota),
            ):
                if quota == 0:
                    continue
                try:
                    rows.extend(
                        _fetch_sort_quota(
                            client,
                            year,
                            query,
                            sort_order,
                            quota,
                            seen_ids,
                            missing,
                            today,
                        )
                    )
                except (requests.RequestException, RuntimeError, ValueError) as error:
                    message = f"{year} {sort_order} collection failed: {error}"
                    errors.append(message)
                    print(message, file=sys.stderr, flush=True)

                print(
                    f"Overall progress: {len(rows):,}/{target:,} unique papers",
                    flush=True,
                )
    finally:
        client.session.close()

    rows.sort(key=lambda row: (row["published"], row["paper_id"]))
    _write_csv(output, rows)

    print(f"\nSaved {len(rows):,} unique papers to {output}", flush=True)
    print(f"Duplicate records skipped: {missing.get('duplicate', 0):,}", flush=True)
    print("Rejected source records:", flush=True)
    for key in ("title", "abstract", "paper_id", "date", "out_of_range", "query_year_mismatch"):
        print(f"  {key}: {missing.get(key, 0):,}", flush=True)
    print("Missing values in saved CSV:", flush=True)
    for field in FIELDS:
        missing_values = sum(not row[field].strip() for row in rows)
        print(f"  {field}: {missing_values:,}", flush=True)
    if rows:
        dates = [datetime.fromisoformat(row["published"].replace("Z", "+00:00")).date() for row in rows]
        print(f"Published date range: {min(dates)} to {max(dates)}", flush=True)
    if errors:
        print(f"Collection errors: {len(errors)}", file=sys.stderr, flush=True)
    if len(rows) < target:
        print(
            f"Target not reached: collected {len(rows):,} of {target:,} requested papers.",
            file=sys.stderr,
            flush=True,
        )
    return rows, missing, errors


def main() -> int:
    rows, _missing, errors = collect_papers()
    return 0 if len(rows) == TARGET_PAPERS and not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())

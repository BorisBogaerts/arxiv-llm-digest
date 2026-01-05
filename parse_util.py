import re

import arxiv

from domain import arxiv_paper


def extract_arxiv_papers(text_body: str) -> list[arxiv_paper]:
    """Extract arXiv paper IDs from text and fetch their details."""
    ids = re.findall(r'arXiv:(\d{4}\.\d{5})', text_body)
    papers = []

    for i in range(0, len(ids), 50):
        chunk = ids[i:i+50]
        results = arxiv.Search(
            id_list=chunk,
            max_results=len(chunk)
        ).results()
        for r in results:
            papers.append(arxiv_paper(
                id=r.entry_id,
                title=r.title,
                authors=[a.name for a in r.authors],
                abstract=r.summary,
                categories=r.categories,
                pdf_url=r.pdf_url, # ty: ignore
                arxiv_url=r.entry_id,
            ))
    return papers

def topic_filter(papers: list[arxiv_paper], keywords: list[str]) -> list[arxiv_paper]:
    """Filter papers based on keywords of interest."""
    filtered_papers = []
    for paper in papers:
        if any(keyword.lower() in paper.abstract.lower() for keyword in keywords):
            filtered_papers.append(paper)
    return filtered_papers
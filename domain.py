from dataclasses import dataclass

# Data structures used across the application

@dataclass
class arxiv_paper:
    """Data structure to hold arXiv paper information."""
    id: str
    title: str
    authors: list[str]
    abstract: str
    categories: list[str]
    pdf_url: str
    arxiv_url: str

@dataclass
class paper_evaluation:
    keep: bool
    category: str
    reason: str

@dataclass
class judged_paper:
    paper: arxiv_paper
    course_keep: paper_evaluation | None
    final_keep: paper_evaluation | None

@dataclass
class paper_summary:
    bullet_points: list[str]
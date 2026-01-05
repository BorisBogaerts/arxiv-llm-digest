
import logging
from datetime import datetime

from tqdm import tqdm

from domain import judged_paper
from email_interface import email_interface
from environment_vars import (
    INTEREST_TOPICS,
    OUTPUT_DIR,
    QUERY_LAST_N_HOURS,
)
from model_interface import (
    paper_filter_agent,
    paper_summary,
    paper_summary_agent,
)
from output_renderer import render_html_output
from parse_util import arxiv_paper, extract_arxiv_papers, topic_filter


# General overview of the paper processing pipeline
# 1. Extract arXiv papers from the email bodies
# 2. Filter papers based on topics of interest
# 3. Use LLM to evaluate abstracts in two stages: course filtering and final filtering
# 4. Per paper extract bullet points of contributions
# 5. Compile and send summary email
def process_email(proc_id: int, email_date: str, email_body: str):
    filter_agent = paper_filter_agent()
    logging.info(f"Processing email {proc_id+1}")
    papers: list[arxiv_paper] = extract_arxiv_papers(email_body)
    logging.info(f"Extracted {len(papers)} arXiv papers from email {proc_id+1}")
    filtered_papers: list[arxiv_paper] = topic_filter(papers, INTEREST_TOPICS)
    logging.info(f"Filtered down to {len(filtered_papers)} papers based on topics of interest")

    course_filtered_papers: list[judged_paper] = []
    for paper in tqdm(filtered_papers, desc=f"Course processing papers from email {proc_id+1}"):
        evaluation = filter_agent(paper.abstract, thinking=False)
        course_filtered_papers.append(judged_paper(
            paper=paper,
            course_keep=evaluation,
            final_keep=None
        ))
    course_filtered_papers: list[judged_paper] = [
        paper for paper in course_filtered_papers 
        if paper.course_keep is not None and paper.course_keep.keep
    ]
    logging.info(f"After course filtering, {len(course_filtered_papers)} papers remain from email {proc_id+1}")

    final_selected_papers: list[judged_paper] = []
    for paper in tqdm(course_filtered_papers, desc=f"Final processing papers from email {proc_id+1}"):
        evaluation = filter_agent(paper.paper.abstract, thinking=True)
        final_selected_papers.append(judged_paper(
                paper=paper.paper,
                course_keep=paper.course_keep,
                final_keep=evaluation
            ))
    final_selected_papers: list[judged_paper]  = [
        paper for paper in final_selected_papers 
        if paper.final_keep is not None and paper.final_keep.keep
    ]
    logging.info(f"After final filtering, {len(final_selected_papers)} papers remain from email {proc_id+1}")
    summary_agent = paper_summary_agent()
    for judged in tqdm(final_selected_papers, desc=f"Summarizing papers from email {proc_id+1}"):
        summary: paper_summary | None = summary_agent(judged.paper.abstract)
        if summary is None:
            logging.warning(f"Failed to summarize paper {judged.paper.id}")
            continue
        judged.paper.summary = summary.bullet_points
    logging.info(f"Completed summarization for papers from email {proc_id+1}")
    html_summary: str = render_html_output(final_selected_papers)
    gmail = email_interface()
    gmail.send_email(
        subject=f"Paper Summary {email_date}",
        markdown_body=html_summary
    )

    final_report_path = OUTPUT_DIR / f"email_{email_date}_paper_summary.txt"
    with open(final_report_path, "w") as f:
        f.write(html_summary)
    logging.info(f"Final report for email {email_date} written to {final_report_path}")

def main():
    gmail = email_interface()    
    emails: dict[str, str] | None = gmail.fetch_emails(
        n_hours_since_now=QUERY_LAST_N_HOURS)
    if emails is None:
        logging.error("Failed to fetch emails/no emails found.")
        return
    gmail.logout()
    logging.info(f"Fetched {len(emails)} emails.")
    for i, (email_date, email_body) in enumerate(emails.items()):
        process_email(i, email_date, email_body)

if __name__ == "__main__":
    LOG_DIR = OUTPUT_DIR / "logs" / datetime.now().strftime("%Y%m%d")
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
            handlers=[
                logging.FileHandler(LOG_DIR / "paper_processing.log"),
                logging.StreamHandler()
            ],
            force=True
        )
    main()
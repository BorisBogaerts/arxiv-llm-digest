
import jinja2

from domain import judged_paper


def render_html_output(papers: list[judged_paper]) -> str:
    """Renders the final HTML output summarizing selected papers."""
    template_loader = jinja2.FileSystemLoader(searchpath="./templates")
    template_env = jinja2.Environment(loader=template_loader)
    template = template_env.get_template("mail_template.html")

    rendered_html = template.render(papers=papers)
    return rendered_html

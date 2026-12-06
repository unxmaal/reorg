from importlib import resources
from string import Template


def render(name: str, **vars: object) -> str:
    """Render the packaged prompt `<name>.md` with `$var` substitution."""
    text = resources.files(__package__).joinpath(f"{name}.md").read_text(encoding="utf-8")
    return Template(text).substitute(**vars)

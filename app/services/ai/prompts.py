"""Registry for AI prompts."""

import os

from jinja2 import Environment, FileSystemLoader

PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "prompts")
_env = Environment(loader=FileSystemLoader(PROMPTS_DIR))


def get_master_prompt_template():
    return _env.get_template("master_prompt.jinja")

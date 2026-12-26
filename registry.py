"""Template registry with per-client template sets and variable validation.

Loads templates from JSON files in the templates/ directory. Each client can
override default templates. Rendering rejects unresolved {{variables}}.
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from pilot import ROOT, fingerprint

TEMPLATES_DIR = ROOT / 'templates'
_VAR_PATTERN = re.compile(r'\{\{(\w+)\}\}')


@dataclass(frozen=True)
class Template:
    id: str
    name: str
    kind: str
    subject: str
    body: str
    required: list
    optional: list
    client: str
    fingerprint: str


class TemplateRegistry:
    """Load and render email templates with variable validation."""

    def __init__(self, directory: Optional[Path] = None):
        self.directory = directory or TEMPLATES_DIR
        self._clients: dict[str, dict[str, Template]] = {}
        self._load()

    def _load(self):
        """Load all template JSON files from directory."""
        if not self.directory.exists():
            return
        for path in sorted(self.directory.glob('*.json')):
            data = json.loads(path.read_text(encoding='utf-8'))
            client = data.get('client', 'default')
            templates = {}
            for kind, t in data.get('templates', {}).items():
                fp = fingerprint({'subject': t['subject'], 'body': t['body']})
                templates[kind] = Template(
                    id=f'{client}/{kind}',
                    name=t.get('name', kind),
                    kind=kind,
                    subject=t['subject'],
                    body=t['body'],
                    required=t.get('required', []),
                    optional=t.get('optional', []),
                    client=client,
                    fingerprint=fp,
                )
            self._clients[client] = templates

    def get(self, client: str, kind: str) -> Template:
        """Get template for client+kind, falling back to default."""
        templates = self._clients.get(client, {})
        if kind in templates:
            return templates[kind]
        defaults = self._clients.get('default', {})
        if kind in defaults:
            return defaults[kind]
        raise ValueError(f'No template found for {client}/{kind}')

    def validate_variables(self, client: str, kind: str,
                           variables: dict) -> list[str]:
        """Return list of missing required variables."""
        template = self.get(client, kind)
        return [v for v in template.required if v not in variables
                or variables[v] is None or str(variables[v]).strip() == '']

    def render(self, client: str, kind: str, variables: dict) -> dict:
        """Render template with variables. Returns {subject, body}.

        Raises ValueError if required variables are missing or if any
        unresolved {{variables}} remain after substitution.
        """
        template = self.get(client, kind)
        missing = self.validate_variables(client, kind, variables)
        if missing:
            raise ValueError(f'Missing required variables: {missing}')

        subject = template.subject
        body = template.body
        for key, value in variables.items():
            token = '{{' + key + '}}'
            subject = subject.replace(token, str(value))
            body = body.replace(token, str(value))

        # Strip optional variable tokens that weren't provided
        for opt in template.optional:
            token = '{{' + opt + '}}'
            subject = subject.replace(token, '')
            body = body.replace(token, '')

        # Check for any remaining unresolved variables
        remaining = _VAR_PATTERN.findall(subject + body)
        if remaining:
            raise ValueError(f'Unresolved variables: {remaining}')

        return {
            'subject': subject.strip(),
            'body': body.strip(),
            'template_id': template.id,
            'template_fingerprint': template.fingerprint,
        }

    def list_clients(self) -> list[str]:
        """Return all loaded client slugs."""
        return sorted(self._clients.keys())

    def list_templates(self, client: str) -> list[Template]:
        """Return all templates for a client (including default fallbacks)."""
        result = dict(self._clients.get('default', {}))
        result.update(self._clients.get(client, {}))
        return sorted(result.values(), key=lambda t: t.kind)

    def all_kinds(self) -> list[str]:
        """Return all known template kinds across all clients."""
        kinds = set()
        for templates in self._clients.values():
            kinds.update(templates.keys())
        return sorted(kinds)

# Security Policy

## Supported Versions

MAGMA is currently an early MVP. Security fixes target the latest version on the main branch.

## Reporting a Vulnerability

Please do not publish secrets, exploit details, private prompts, or private model outputs in a public issue.

If you find a vulnerability:

1. Create a private security advisory if the repository host supports it.
2. Otherwise, open a minimal public issue that says a security report is available, without including sensitive details.
3. Include reproduction steps, affected files, and impact when communicating privately.

## Secret Handling

MAGMA expects API keys to be provided through environment variables. Do not commit:

- `.env`
- raw API keys
- private run logs
- private prompts or datasets
- generated `results/` files from real user tasks

The default `.gitignore` excludes `.env*` except `.env.example`, and excludes `results/`.

## CLI Safety

CLI-backed agents run local commands such as `claude` or `codex`. Before enabling a CLI agent on shared or production machines:

- Review the configured command and arguments in `config/agents.yaml`.
- Prefer read-only or sandboxed CLI modes when available.
- Avoid giving untrusted prompts access to sensitive repositories.
- Treat model outputs as untrusted until reviewed.

## High-Stakes Use

MAGMA does not guarantee factual correctness or safety. For legal, medical, financial, security, academic, or other high-stakes decisions, use external evidence retrieval and human review.

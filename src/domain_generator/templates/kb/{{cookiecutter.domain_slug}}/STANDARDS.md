# Standards - {{ cookiecutter.domain_name }}

Vault-level standards that cascade to all projects unless explicitly overridden.

See `standards/global/` for detailed standards documents.
See `standards/overrides/` for area-specific overrides.

## Overview

| Area | Document | Description |
|------|----------|-------------|
| CI/CD | `standards/global/cicd.md` | Pipeline patterns and deployment standards |
| Testing | `standards/global/testing.md` | Testing requirements and coverage targets |
| Linting | `standards/global/linting.md` | Code style, formatters, and linters |
| Platforms | `standards/global/platforms.md` | Approved platforms, services, and infrastructure |
| Security | `standards/global/security.md` | Security baselines and practices |
| Documentation | `standards/global/documentation.md` | How projects must document themselves |

## How Standards Cascade

```
STANDARDS.md (this file)
  └── standards/global/*.md           <- Detailed standards
       └── standards/overrides/       <- Area-specific overrides
            └── projects/CLAUDE.md    <- Projects-level conventions
                 └── projects/group/CLAUDE.md  <- Group conventions
                      └── projects/group/project/CLAUDE.md  <- Project overrides
```

Projects inherit everything above them. Overrides must include justification.

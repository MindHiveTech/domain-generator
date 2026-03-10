# Configuration

Domain Generator uses a `domain.yaml` file at the root of each domain to store
metadata and settings. This file is created automatically by `domain init` and
`domain convert`, and can be edited manually.

## Schema

| Field          | Type   | Required | Description                        |
|----------------|--------|----------|------------------------------------|
| `name`         | string | Yes      | Name of the domain                 |
| `description`  | string | No       | Brief description of the domain    |
| `author`       | string | No       | Author or maintainer name          |
| `organization` | string | No       | Organization or team name          |
| `created`      | string | No       | Creation date (YYYY-MM-DD format)  |
| `last_updated` | string | No       | Last update date (YYYY-MM-DD)      |

Additional fields are preserved as extra metadata and will not cause validation
errors.

## Validation Rules

- `name` is required and must be a non-empty string.
- `description` must be a string if provided.
- `author` must be a string if provided.
- The file must be valid YAML.
- An empty file or a file that does not parse to a dictionary is treated as
  invalid.

## Example Configurations

### Minimal

```yaml
name: "my-domain"
```

### Full

```yaml
name: "research-domain"
description: "Research projects and documentation"
author: "Jane Smith"
organization: "Research Lab"
created: "2024-01-15"
last_updated: "2024-03-01"
```

### With Extra Fields

Extra fields are allowed and preserved when the configuration is loaded and
saved:

```yaml
name: "team-domain"
description: "Team workspace"
author: "Dev Team"
organization: "Engineering"
created: "2024-02-01"
last_updated: "2024-02-01"
tags:
  - backend
  - infrastructure
priority: high
```

## Loading Configuration

Use `load_config()` from the core config module:

```python
from domain_generator.core.config import load_config

config = load_config("domain.yaml")
if config is None:
    print("Configuration is missing or invalid")
else:
    print(config.name)
```

## Validating Configuration

Use `validate_config()` to check for errors:

```python
from domain_generator.core.config import load_config, validate_config

config = load_config("domain.yaml")
is_valid, errors = validate_config(config)
if not is_valid:
    for err in errors:
        print(f"Error: {err}")
```

## Creating Default Configuration

Use `create_default_config()` to generate a configuration with sensible
defaults:

```python
from domain_generator.core.config import create_default_config

config = create_default_config(
    "my-domain",
    description="My project workspace",
    author="Your Name",
)
```

The `created` and `last_updated` fields are automatically set to the current
date if not provided.

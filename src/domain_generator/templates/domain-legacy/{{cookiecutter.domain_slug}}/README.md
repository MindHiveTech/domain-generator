# {{ cookiecutter.domain_name }}

{{ cookiecutter.description }}

**Author:** {{ cookiecutter.author_name }} <{{ cookiecutter.author_email }}>
**Repository:** [{{ cookiecutter.github_org }}/{{ cookiecutter.github_repo }}](https://github.com/{{ cookiecutter.github_org }}/{{ cookiecutter.github_repo }})

## Project Overview

This domain provides a structured workspace for managing projects, documentation, and collaborative efforts. It combines specification writing, planning, requirements gathering, and note-taking in a single organized space.

## Directory Structure

```
{{ cookiecutter.domain_slug }}/
├── docs/                    # Formal documentation and templates
│   ├── process/             # Process documentation
│   ├── specs/               # Technical and design specifications
│   ├── plans/               # Implementation and project plans
│   ├── requirements/        # Requirements documents
│   └── templates/           # Reusable document templates
├── content/                 # Content assets and materials
│   ├── research/            # Research and reference materials
│   ├── gtm/                 # Go-to-market strategy content
│   ├── assets/              # Images, diagrams, and media
│   └── drafts/              # Work-in-progress content
├── notes/                   # Personal and collaborative notes
│   ├── ideas/               # Brainstorming and ideas
│   ├── references/          # Bibliographic references and links
│   └── journal/             # Progress journal and logs
├── projects/                # Subproject repositories
├── .domain/                 # Internal scripts and configuration
│   ├── hooks/               # Custom hooks and automation
│   └── scripts/             # Utility scripts for project management
├── .github/                 # GitHub configuration
│   └── workflows/           # CI/CD and automation workflows
└── domain.yaml              # Domain configuration and metadata
```

## Quick Start

### 1. Set Up Your Environment

Before you begin, ensure you have the necessary tools:

- A text editor or IDE (VS Code, Sublime, etc.)
- Git for version control
- (Optional) Obsidian for enhanced note-taking
- (Optional) GitHub CLI (`gh`) for repository management

### 2. Explore the Documentation Templates

Start by reviewing the templates in `docs/templates/`:

- `SPEC_TEMPLATE.md` - Use for technical specifications and design documents
- `PLAN_TEMPLATE.md` - Use for implementation plans and project planning
- `REQUIREMENTS_TEMPLATE.md` - Use for gathering and documenting requirements
- `CHECKLIST_TEMPLATE.md` - Use for tracking implementation progress

### 3. Configure the Domain

Edit `domain.yaml` to customize your domain:

```yaml
name: "{{ cookiecutter.domain_name }}"
slug: "{{ cookiecutter.domain_slug }}"
description: "{{ cookiecutter.description }}"
author:
  name: "{{ cookiecutter.author_name }}"
  email: "{{ cookiecutter.author_email }}"
github:
  org: "{{ cookiecutter.github_org }}"
  repo: "{{ cookiecutter.github_repo }}"
tags: []  # Add relevant tags for this domain
```

### 4. Start Creating Documentation

Use the templates to create your first specification, plan, or requirements document:

```bash
# Create a new specification
cp docs/templates/SPEC_TEMPLATE.md docs/specs/my-feature-spec.md

# Edit and fill in the details
# Commit when ready
git add docs/specs/my-feature-spec.md
git commit -m "Add specification for my feature"
```

### 5. Manage Projects

Add subprojects to the `projects/` directory:

```bash
# Initialize a project with its own git repository
cd projects/
git clone https://github.com/your-org/project-name.git
cd ..

# Use the project discovery script to see all projects
.domain/scripts/discover-projects.sh

# Sync all projects
.domain/scripts/sync-projects.sh
```

### 6. Set Up Obsidian (Optional)

For enhanced note-taking with Obsidian:

1. Install Obsidian: https://obsidian.md
2. Open Folder as Vault: Select this domain directory
3. Obsidian will use the configuration in `.obsidian/app.json`
4. Start creating notes in the `notes/` directory

## Useful Commands

### Document Management

```bash
# List all specifications
find docs/specs -name "*.md" | sort

# List all plans
find docs/plans -name "*.md" | sort

# List all requirements
find docs/requirements -name "*.md" | sort
```

### Project Discovery

```bash
# Show all subprojects with their status
.domain/scripts/discover-projects.sh

# Fetch updates from all projects
.domain/scripts/sync-projects.sh

# Fetch and pull all projects
.domain/scripts/sync-projects.sh --pull
```

### Git Operations

```bash
# View domain history
git log --oneline

# Create a branch for new work
git checkout -b feature/my-feature

# Commit your changes
git add .
git commit -m "Add new specifications and plans"

# Push to remote
git push origin main
```

## GitHub Actions

This domain includes automated workflows:

- **docs-lint.yml** - Lints markdown files in docs/ and content/ on every push and pull request
- **link-check.yml** - Checks for broken links in markdown files (runs on push, PR, and weekly schedule)

These workflows help maintain documentation quality and catch broken references.

## Customization

### Adding New Document Types

1. Create a new template in `docs/templates/`
2. Add a directory under `docs/` for that document type
3. Create new documents by copying the template

### Extending Scripts

The scripts in `.domain/scripts/` can be extended for your specific workflow:

- `discover-projects.sh` - Modify to add additional project metadata
- `sync-projects.sh` - Extend to include additional sync operations

### Modifying Workflows

Edit `.github/workflows/` files to customize CI/CD behavior:

- Add different lint rules
- Change link checking frequency
- Add additional validation steps

## Best Practices

1. **Use Meaningful Commit Messages** - Write clear, descriptive commit messages for all changes
2. **Keep Templates Updated** - Regularly review and update document templates
3. **Organize by Type** - Place documents in appropriate subdirectories
4. **Cross-Reference** - Link related documents using markdown links
5. **Version Your Plans** - Include versioning in significant planning documents
6. **Regular Syncs** - Use sync-projects.sh regularly to keep subprojects current

## Support and Contribution

For issues or improvements related to the domain structure, please:

1. Open an issue in the GitHub repository
2. Create a pull request with proposed changes
3. Document any new conventions or practices

## License

This domain is provided as-is for collaborative use.

---

Generated by Domain Generator Cookiecutter
Last Updated: {{ cookiecutter._now[:10] if cookiecutter._now is defined else 'See git history' }}

#!/bin/bash
# Run this script from ~/src/mindhive on your Mac to initialize git repos
# and create GitHub remotes.
#
# Usage: bash domain-generator/setup-repos.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$SCRIPT_DIR")"

echo "=== Setting up Domain Generator repositories ==="
echo "Base directory: $BASE_DIR"
echo ""

# --- domain-generator ---
echo "--- Initializing domain-generator ---"
cd "$BASE_DIR/domain-generator"

if [ ! -d ".git" ]; then
    git init -b main
    git add -A
    git commit -m "Initial commit: domain-generator CLI with full documentation

- Python CLI (Click-based) with 7 commands: init, convert, add-project,
  discover, sync, status, validate
- Comprehensive docs: process overview, design spec, implementation plan,
  checklist
- CLAUDE.md template for domain workspaces
- 40 passing tests
- GitHub Actions CI workflow"
    echo "[+] Git repo initialized with initial commit"
else
    echo "[i] Git repo already exists, skipping init"
fi

echo ""
echo "Creating GitHub remote (private)..."
if gh repo view MindHiveTech/domain-generator >/dev/null 2>&1; then
    echo "[i] Remote repo already exists"
    git remote add origin git@github.com:MindHiveTech/domain-generator.git 2>/dev/null || true
else
    gh repo create MindHiveTech/domain-generator --private --source=. --push \
        --description "CLI tool for managing domain workspaces (Obsidian vaults + projects)"
    echo "[+] GitHub remote created and pushed"
fi

echo ""

# --- domain-generator-cookiecutter ---
echo "--- Initializing domain-generator-cookiecutter ---"
cd "$BASE_DIR/domain-generator-cookiecutter"

if [ ! -d ".git" ]; then
    git init -b main
    git add -A
    git commit -m "Initial commit: cookiecutter template for domain workspaces

- Complete domain directory structure template
- Obsidian vault configuration
- Document templates (spec, plan, requirements, checklist)
- GitHub Actions workflows (docs lint, link check)
- Helper scripts (discover-projects, sync-projects)
- Pre/post generation hooks"
    echo "[+] Git repo initialized with initial commit"
else
    echo "[i] Git repo already exists, skipping init"
fi

echo ""
echo "Creating GitHub remote (private)..."
if gh repo view MindHiveTech/domain-generator-cookiecutter >/dev/null 2>&1; then
    echo "[i] Remote repo already exists"
    git remote add origin git@github.com:MindHiveTech/domain-generator-cookiecutter.git 2>/dev/null || true
else
    gh repo create MindHiveTech/domain-generator-cookiecutter --private --source=. --push \
        --description "Cookiecutter template for generating domain workspaces"
    echo "[+] GitHub remote created and pushed"
fi

echo ""
echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "  cd $BASE_DIR/domain-generator"
echo "  pip install -e '.[dev]'"
echo "  domain --help"
echo ""
echo "To create your first domain:"
echo "  domain init my-domain --description 'My first domain'"
echo ""
echo "To convert an existing vault:"
echo "  cd /path/to/vault && domain convert ."

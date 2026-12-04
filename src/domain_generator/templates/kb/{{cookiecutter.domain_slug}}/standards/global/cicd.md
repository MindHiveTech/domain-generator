# CI/CD Standards

Default CI/CD pipeline patterns for all projects.

## Pipeline Pattern

_Define your CI/CD platform (e.g., GitHub Actions, GitLab CI)._

## Required Stages

- Lint
- Test (unit + integration)
- Build
- Deploy (staging) -- automatic on merge to main
- Deploy (production) -- manual approval gate

## Branch Strategy

_Define branching strategy (e.g., trunk-based, GitHub Flow)._

## Deployment Targets

_List default deployment environments._

#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
gh auth status || gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git
if [ ! -d .git ]; then
  git init -b main
  git add draft.py bot.py test_bot.py history.json README.md setup.sh .github/workflows/daily.yml .gitignore
  git -c user.name="Cyber Daily" -c user.email="bot@example.invalid" commit -m "Set up daily LinkedIn workflow"
fi
gh repo create cyber-daily --private --source=. --remote=origin --push
gh repo view --json url --jq .url

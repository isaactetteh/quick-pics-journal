#!/bin/bash
set -e

PROJECT="quick-pic-journal"

echo "Creating project structure for: $PROJECT"

# Root folders
mkdir -p "$PROJECT/apps/web"
mkdir -p "$PROJECT/apps/api"
mkdir -p "$PROJECT/packages/shared"

# Web app structure
mkdir -p "$PROJECT/apps/web/src/components"
mkdir -p "$PROJECT/apps/web/src/pages"
mkdir -p "$PROJECT/apps/web/src/hooks"
mkdir -p "$PROJECT/apps/web/src/lib"
mkdir -p "$PROJECT/apps/web/src/styles"
mkdir -p "$PROJECT/apps/web/public"

# API structure
mkdir -p "$PROJECT/apps/api/app/routes"
mkdir -p "$PROJECT/apps/api/app/services"
mkdir -p "$PROJECT/apps/api/app/models"
mkdir -p "$PROJECT/apps/api/app/core"

# Shared package
mkdir -p "$PROJECT/packages/shared/types"

# Placeholder files
touch "$PROJECT/README.md"

touch "$PROJECT/apps/web/src/main.tsx"
touch "$PROJECT/apps/web/src/App.tsx"

touch "$PROJECT/apps/api/app/main.py"
touch "$PROJECT/apps/api/app/__init__.py"

echo "✅ Done. Created: $PROJECT/"
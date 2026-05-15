#!/bin/bash
# Backup the old Manim pipeline into manim_pipeline/
# Run this from the project root: bash backup_manim_pipeline.sh

set -e

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="$PROJECT_ROOT/manim_pipeline"

echo "🗂️  Backing up old Manim pipeline to $DEST ..."

mkdir -p "$DEST"

# Copy backend (excluding __pycache__)
rsync -av --exclude='__pycache__' --exclude='*.pyc' "$PROJECT_ROOT/backend/" "$DEST/backend/"

# Copy tests
rsync -av --exclude='__pycache__' --exclude='*.pyc' "$PROJECT_ROOT/tests/" "$DEST/tests/"

# Copy root-level files
for f in requirements.txt .env.example pyproject.toml \
         test_sync_v2.py test_solution1.py test_solution2.py test_quality_multimodel.py \
         PERFORMANCE.md PERFORMANCE_ANALYSIS.md IMPROVEMENTS_SUMMARY.md \
         README_PHASE5.md TESTING_GUIDE.md; do
    [ -f "$PROJECT_ROOT/$f" ] && cp "$PROJECT_ROOT/$f" "$DEST/"
done

echo "✅ Backup complete! Old pipeline is in $DEST/"
echo "   Run 'cd manim_pipeline && pip install -r requirements.txt' to use it."

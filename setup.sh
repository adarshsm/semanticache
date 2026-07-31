#!/bin/bash
# Quick setup script for semanticache development

set -e

echo "🚀 Setting up semanticache development environment..."

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv .venv

# Activate (platform-specific message)
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    echo "✅ Run: .venv\\Scripts\\activate"
else
    echo "✅ Activating virtual environment..."
    source .venv/bin/activate
fi

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip setuptools wheel --quiet
pip install -e ".[dev]" --quiet

# Run tests
echo "🧪 Running tests..."
pytest tests/ -v

# Done
echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. source .venv/bin/activate  (or .venv\\Scripts\\activate on Windows)"
echo "  2. python examples/lightweight_demo.py"
echo "  3. Edit code and run: pytest tests/ -v"
echo ""
echo "See GETTING_STARTED.md for usage examples."

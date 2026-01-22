#!/bin/bash

# Quick Start Script for API Documentation Guard

echo "🚀 Starting API Documentation Guard Setup..."
echo ""

# Check Python version
echo "📋 Checking Python version..."
python --version

# Create virtual environment
echo ""
echo "📦 Creating virtual environment..."
python -m venv venv

# Activate virtual environment
echo ""
echo "🔧 Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# Install dependencies
echo ""
echo "📥 Installing Python dependencies..."
pip install -r requirements.txt

# Install Node dependencies
echo ""
echo "📥 Installing Node.js dependencies..."
npm install

# Create .env file
echo ""
echo "⚙️ Setting up environment..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env file - please configure your webhooks"
else
    echo "⚠️ .env file already exists, skipping..."
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📝 Next steps:"
echo "1. Edit .env file with your webhook URLs (optional)"
echo "2. Run the API: python -m api.index"
echo "3. Test endpoints:"
echo "   - http://localhost:8000/"
echo "   - http://localhost:8000/api/users/broken (test drift detection)"
echo ""
echo "Happy coding! 🎉"

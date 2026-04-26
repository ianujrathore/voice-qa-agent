#!/bin/bash

# ===========================================
# Voice Q&A Agent - Run Script
# ===========================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Functions
print_header() {
    echo -e "${BLUE}"
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║              Voice Q&A Agent                             ║"
    echo "║        Production-Grade Voice-Powered Document Q&A       ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

print_step() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

check_env() {
    if [ ! -f ".env" ]; then
        print_error ".env file not found!"
        echo ""
        echo "Please create a .env file from the template:"
        echo "  cp .env.example .env"
        echo ""
        echo "Then fill in your API keys:"
        echo "  - GEMINI_API_KEY"
        echo "  - QDRANT_URL and QDRANT_API_KEY"
        echo "  - SUPABASE_URL and SUPABASE_KEY"
        exit 1
    fi
    print_step "Environment file found"
}

check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is required but not installed"
        exit 1
    fi
    PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    print_step "Python $PYTHON_VERSION detected"
}

check_ffmpeg() {
    if ! command -v ffmpeg &> /dev/null; then
        print_warning "FFmpeg not found. Installing..."
        if [[ "$OSTYPE" == "darwin"* ]]; then
            brew install ffmpeg
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            sudo apt-get update && sudo apt-get install -y ffmpeg
        else
            print_error "Please install FFmpeg manually"
            exit 1
        fi
    fi
    print_step "FFmpeg available"
}

setup_venv() {
    if [ ! -d "venv" ]; then
        print_step "Creating virtual environment..."
        python3 -m venv venv
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    print_step "Virtual environment activated"
}

install_deps() {
    print_step "Installing dependencies..."
    pip install --upgrade pip -q
    pip install -r requirements.txt -q
    print_step "Dependencies installed"
}

download_whisper_model() {
    print_step "Downloading Whisper model (this may take a moment)..."
    python3 -c "import whisper; whisper.load_model('base')" 2>/dev/null
    print_step "Whisper model ready"
}

run_app() {
    echo ""
    echo -e "${GREEN}Starting Voice Q&A Agent...${NC}"
    echo ""
    echo "  Local:   http://localhost:8000"
    echo "  API:     http://localhost:8000/api"
    echo "  Docs:    http://localhost:8000/docs"
    echo ""
    echo "Press Ctrl+C to stop"
    echo ""
    
    # Load environment variables (handles values with spaces)
    set -a
    source .env
    set +a
    
    # Run on 127.0.0.1 (localhost) — required for microphone access in browsers
    # Browsers block getUserMedia on non-HTTPS unless the host is localhost/127.0.0.1
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
}

run_docker() {
    print_step "Building Docker image..."
    docker-compose build
    
    print_step "Starting containers..."
    docker-compose up -d
    
    echo ""
    echo -e "${GREEN}Voice Q&A Agent is running in Docker!${NC}"
    echo ""
    echo "  Local:   http://localhost:8000"
    echo "  API:     http://localhost:8000/api"
    echo ""
    echo "View logs: docker-compose logs -f"
    echo "Stop:      docker-compose down"
}

# Main
print_header

case "${1:-}" in
    "docker")
        check_env
        run_docker
        ;;
    "install")
        check_python
        check_ffmpeg
        setup_venv
        install_deps
        download_whisper_model
        print_step "Installation complete!"
        echo ""
        echo "Next steps:"
        echo "  1. Copy .env.example to .env and add your API keys"
        echo "  2. Run: ./run.sh"
        ;;
    "help"|"--help"|"-h")
        echo "Usage: ./run.sh [command]"
        echo ""
        echo "Commands:"
        echo "  (none)    Start the application locally"
        echo "  docker    Start with Docker Compose"
        echo "  install   Install dependencies only"
        echo "  help      Show this help message"
        ;;
    *)
        check_env
        check_python
        check_ffmpeg
        setup_venv
        install_deps
        download_whisper_model
        run_app
        ;;
esac

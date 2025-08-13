#!/bin/bash

# One-click demo script for macOS/Linux
# Runs the complete pipeline: Prompt -> JSON -> UE5 Scene

set -e  # Exit on any error

echo "🚀 Starting UE Agent 2 Demo Pipeline..."

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Please copy .env.template to .env and configure your settings."
    exit 1
fi

# Load environment variables from .env file
echo "🔧 Loading environment variables..."
set -a  # automatically export all variables
source .env
set +a  # turn off automatic export

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

# Set demo prompt
DEMO_PROMPT="Give me a cosy loft with a skylight and put a rocket-shaped lamp on the bedside table."
SCENE_JSON="scene.json"
UE_SCRIPT="src/ue5_scene_builder.py"

echo "🧠 Parsing prompt with LLM..."
echo "Prompt: $DEMO_PROMPT"

# Run prompt parser
python3 -c "
from src.prompt_parser import PromptParser
parser = PromptParser()
scene_data = parser.parse_prompt('$DEMO_PROMPT')
parser.save_scene_json(scene_data, '$SCENE_JSON')
print('✅ Scene JSON generated successfully!')
"

# Check if scene JSON was created
if [ ! -f "$SCENE_JSON" ]; then
    echo "❌ Failed to generate scene JSON"
    exit 1
fi

echo "📋 Generated scene.json:"
cat $SCENE_JSON

# Check if Unreal Engine path is set
if [ -z "$UNREAL_ENGINE_PATH" ]; then
    echo "⚠️  UNREAL_ENGINE_PATH not set in .env file"
    echo "📝 To run UE5 headless build, please set the path to your Unreal Engine installation"
    echo "🎯 Demo completed! Scene JSON generated at: $SCENE_JSON"
    echo "📖 To build in UE5 manually, run:"
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
    FULL_SCRIPT_PATH="$PROJECT_ROOT/$UE_SCRIPT"
    echo "   macOS: \"/path/to/UnrealEngine/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor\" -run=pythonscript -script=\"$FULL_SCRIPT_PATH\" \"$SCENE_JSON\" -nullrhi"
    echo "   Windows: \"C:\\UnrealEngine\\Engine\\Binaries\\Win64\\UnrealEditor.exe\" -run=pythonscript -script=\"$FULL_SCRIPT_PATH\" \"$SCENE_JSON\" -nullrhi"
    exit 0
fi

# Run headless UE5 build
echo "🏗️  Building scene in Unreal Engine 5 (headless)..."
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
FULL_SCRIPT_PATH="$PROJECT_ROOT/$UE_SCRIPT"

# Check if UE_PROJECT_PATH is set
if [ -n "$UE_PROJECT_PATH" ]; then
    echo "🎯 Using project: $UE_PROJECT_PATH"
    "$UNREAL_ENGINE_PATH/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
        "$UE_PROJECT_PATH" \
        -run=pythonscript \
        -script="$FULL_SCRIPT_PATH" \
        "$SCENE_JSON" \
        -nullrhi \
        -unattended
    
    # Extract project name and show where the file was saved
    PROJECT_NAME=$(basename "$UE_PROJECT_PATH" .uproject)
    PROJECT_DIR=$(dirname "$UE_PROJECT_PATH")
    echo "🎉 Demo completed successfully!"
    echo "📁 Check $PROJECT_DIR/Content/Maps/BlockOut.umap in your project"
else
    echo "ℹ️  No UE_PROJECT_PATH specified, using default engine project"
    "$UNREAL_ENGINE_PATH/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
        -run=pythonscript \
        -script="$FULL_SCRIPT_PATH" \
        "$SCENE_JSON" \
        -nullrhi \
        -unattended
    
    echo "🎉 Demo completed successfully!"
    echo "📁 Check /Game/Maps/BlockOut.umap in your UE5 project"
fi

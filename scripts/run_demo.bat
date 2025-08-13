@echo off
REM One-click demo script for Windows
REM Runs the complete pipeline: Prompt -> JSON -> UE5 Scene

echo 🚀 Starting UE Agent 2 Demo Pipeline...

REM Check if .env file exists
if not exist ".env" (
    echo ⚠️  No .env file found. Please copy .env.template to .env and configure your settings.
    exit /b 1
)

REM Load environment variables from .env file
echo 🔧 Loading environment variables...
for /f "usebackq delims=" %%a in (".env") do (
    if not "%%a"=="" if not "%%a:~0,1%%"=="#" set %%a
)

REM Install Python dependencies
echo 📦 Installing Python dependencies...
pip install -r requirements.txt

REM Set demo prompt
set "DEMO_PROMPT=Give me a cosy loft with a skylight and put a rocket-shaped lamp on the bedside table."
set "SCENE_JSON=scene.json"
set "UE_SCRIPT=src/ue5_scene_builder.py"

echo 🧠 Parsing prompt with LLM...
echo Prompt: %DEMO_PROMPT%

REM Run prompt parser
python -c "from src.prompt_parser import PromptParser; parser = PromptParser(); scene_data = parser.parse_prompt('%DEMO_PROMPT%'); parser.save_scene_json(scene_data, '%SCENE_JSON%'); print('✅ Scene JSON generated successfully!')"

REM Check if scene JSON was created
if not exist "%SCENE_JSON%" (
    echo ❌ Failed to generate scene JSON
    exit /b 1
)

echo 📋 Generated scene.json:
type %SCENE_JSON%

REM Check if Unreal Engine path is set
if "%UNREAL_ENGINE_PATH%"=="" (
    echo ⚠️  UNREAL_ENGINE_PATH not set in .env file
    echo 📝 To run UE5 headless build, please set the path to your Unreal Engine installation
    echo 🎯 Demo completed! Scene JSON generated at: %SCENE_JSON%
    echo 📖 To build in UE5 manually, run:
    echo    Windows: "C:\UnrealEngine\Engine\Binaries\Win64\UnrealEditor.exe" -run=pythonscript -script="%UE_SCRIPT%" "%SCENE_JSON%" -nullrhi
    echo    macOS: "/path/to/UnrealEngine/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" -run=pythonscript -script="%UE_SCRIPT%" "%SCENE_JSON%" -nullrhi
    exit /b 0
)

REM Run headless UE5 build
echo 🏗️  Building scene in Unreal Engine 5 (headless)...
"%UNREAL_ENGINE_PATH%\Engine\Binaries\Win64\UnrealEditor.exe" ^
    -run=pythonscript ^
    -script="%UE_SCRIPT%" ^
    "%SCENE_JSON%" ^
    -nullrhi ^
    -unattended

echo 🎉 Demo completed successfully!
echo 📁 Check /Game/Maps/BlockOut.umap in your UE5 project

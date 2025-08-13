<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

# Project: Prompt-to-Block-Out Builder for Unreal Engine 5

## Project Overview
- **Language**: Python
- **Framework**: Unreal Engine 5 Python API, OpenAI GPT-4
- **Purpose**: Convert text prompts into playable grey-box UE5 scenes headlessly
- **Dependencies**: dotenv, openai, unreal engine python bindings

## Development Guidelines
- Use headless Unreal Engine 5 for scene generation
- Implement LLM function calling for prompt parsing
- Create modular pipeline: Prompt → JSON → UE5 Scene
- Include base scene with floor and lighting setup
- Ensure cross-platform compatibility (Windows/macOS)

## Project Structure
- `/src/` - Main source code
- `/scripts/` - Build and demo scripts  
- `/scenes/` - Base UE5 scenes and templates
- `/config/` - Configuration and schema files
- `/tests/` - Unit tests and validation

## Key Components
1. Prompt Parser (LLM-powered)
2. Scene Graph JSON Schema
3. Headless UE5 Build Script
4. One-click Demo Pipeline

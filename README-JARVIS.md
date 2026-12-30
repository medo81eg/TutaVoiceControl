# Jarvis AI Desktop — WinUI 3 foundation

This is the first native Windows application foundation for Jarvis, implemented in C# and WinUI 3.

## Current foundation
- Native WinUI 3 desktop shell with Arabic-first chat UI.
- Hybrid assistant service: local Windows commands first, optional OpenAI-compatible cloud endpoint second.
- No API key is stored in source control.
- Supported local commands: open Notepad, Calculator, Paint, and File Explorer (Arabic and English variants).

## Requirements
- Windows 10 version 2004 (build 19041) or later; Windows 11 recommended.
- Visual Studio 2022 with the .NET desktop development workload and Windows App SDK / WinUI tooling.
- .NET 8 SDK.
- x64 or ARM64 Windows.

## Configure cloud AI
Set these Windows environment variables before launching:
- JARVIS_API_KEY — secret API key.
- JARVIS_API_BASE_URL — optional OpenAI-compatible chat completions URL.
- JARVIS_MODEL — optional model name. Defaults to gpt-4o-mini.

Do not commit API keys to GitHub.

## Build
Open JarvisAI/JarvisAI.csproj in Visual Studio 2022, restore NuGet packages, select x64 and build.
A Windows machine is required to build and run the WinUI 3 desktop application.

## Next milestones
1. Real Arabic speech-to-text and text-to-speech with device-aware engine selection.
2. SQLite conversation memory with user controls.
3. Permissioned tool execution and confirmation for sensitive actions.
4. NVIDIA-aware optional local model runtime, selected only after detecting GPU model and VRAM.
5. Installer and signed release pipeline.

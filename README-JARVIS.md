# OMAR (عمر) — Native Windows AI Assistant

A lightweight C# / WinUI 3 desktop foundation for OMAR (عمر), designed around a hybrid local + cloud architecture.

## Target device profile
- RAM: 6 GB.
- GPU: NVIDIA GeForce 820M (legacy, limited GPU compute and VRAM; exact VRAM depends on the laptop configuration).
- Recommended mode: cloud-first hybrid. Do not run a large local language model by default.
- Local Windows actions remain lightweight and do not require a GPU model runtime.

## Current foundation
- Native WinUI 3 desktop shell with Arabic-first interface and OMAR identity.
- Local Windows commands first, then optional OpenAI-compatible cloud chat endpoint.
- Cloud requests use a 45-second timeout and validate the expected chat-completions response shape.
- No API key is stored in source control.
- Local commands: open Notepad, Calculator, Paint, and File Explorer (basic Arabic and English phrases).

## Requirements
- Windows 10 version 2004 (build 19041) or later; Windows 11 recommended.
- Visual Studio 2022 with .NET desktop development and WinUI tooling.
- .NET 8 SDK.
- x64 Windows recommended for the target laptop.

## Configure cloud AI
Set these Windows environment variables before launching:
- OMAR_API_KEY — secret API key.
- OMAR_API_BASE_URL — optional OpenAI-compatible chat completions URL.
- OMAR_MODEL — optional model name; defaults to gpt-4o-mini.

Example PowerShell commands for the current terminal session:
    $env:OMAR_API_KEY = "YOUR_API_KEY"
    $env:OMAR_API_BASE_URL = "https://api.openai.com/v1/chat/completions"
    $env:OMAR_MODEL = "gpt-4o-mini"

Never commit API keys to GitHub.

## Build
Open JarvisAI.sln in Visual Studio 2022, restore NuGet packages, select x64, then build.
A Windows machine is required to build and run this WinUI 3 desktop application.

## Device-aware roadmap
1. Add Arabic speech-to-text and text-to-speech after selecting an engine that performs well on this CPU/RAM budget.
2. Add opt-in SQLite conversation memory with clear controls.
3. Add permissioned Windows automation; require confirmation for destructive or externally visible actions.
4. Detect actual GPU and VRAM before offering optional local inference. NVIDIA GeForce 820M is not a suitable default target for a large local LLM.
5. Add installer and signed release pipeline.

## Current limitations
- Voice button is an explanatory placeholder; speech recognition and speech synthesis are not implemented yet.
- SQLite persistence is not implemented yet.
- Cloud AI requires the user to configure a compatible endpoint and API key.
- This foundation has not yet been verified by a successful Windows build. Do not treat it as a ready-to-install executable.

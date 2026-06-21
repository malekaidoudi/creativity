# Chess3D Modern

A cross-platform mobile chess game built with Unity 2022 LTS and the Universal Render Pipeline (URP).

## Overview

Chess3D Modern is a visually immersive 3D chess experience for iOS and Android, featuring:
- Real-time 3D board with free-orbit camera and 2D overhead view
- Three visual themes: Classic Premium, Cyber/Neon, Minimalist
- 10 AI difficulty levels powered by Stockfish
- Full FIDE rule compliance with auto-save and resume

## Project Structure

```
Assets/
├── Scripts/       # C# source code organized by architectural layer
│   ├── Game/      # Core chess rules engine
│   ├── AI/        # AI orchestration and difficulty profiles
│   ├── Engine/    # Native Stockfish wrapper
│   ├── UI/        # Screens and HUD controllers
│   ├── Visuals/   # 3D rendering and theming
│   ├── Camera/    # Camera controllers
│   ├── Input/     # Touch input abstraction
│   ├── Feedback/  # Haptics and audio
│   ├── Persistence/ # SQLite data layer
│   └── Utils/     # Shared utilities
├── Plugins/       # Native platform plugins
│   ├── Android/
│   └── iOS/
├── Resources/     # Runtime-loadable assets
│   ├── Themes/
│   └── DifficultyProfiles/
├── Scenes/        # Unity scenes
├── Prefabs/       # Reusable GameObject prefabs
└── Shaders/       # Custom URP shaders

Tests/             # Unity Test Framework tests
CI/                # CI/CD workflow definitions
Docs/              # Project documentation
```

## Tech Stack

- **Engine:** Unity 2022.3 LTS
- **Render Pipeline:** Universal Render Pipeline (URP)
- **Scripting Backend:** IL2CPP
- **Target Platforms:** iOS 14+, Android API 24+ (ARM64)
- **AI Engine:** Stockfish (native C++ via UCI)
- **Persistence:** SQLite (`sqlite-net`)

## Getting Started

1. Install Unity 2022.3 LTS via Unity Hub
2. Open the project folder in Unity Hub
3. Let Unity import and generate `Library/` and other auto-generated files
4. Open `Assets/Scenes/MainMenu.unity` to begin

## Development Rules

All contributors must follow the development rules defined in `.ai-governance/rules/rules.md`.

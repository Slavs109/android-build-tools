# Studio runtime v1
Requires Python 3.10+. No third-party packages.
From the shared repository:
```sh
python studio-runtime/sync.py plan --target /path/to/game
python studio-runtime/sync.py apply --target /path/to/game
python studio-runtime/sync.py check --target /path/to/game
python -m unittest discover -s studio-runtime -p 'test_*.py'
```
Copy or link the current AGENTS.md and CLAUDE.md into caller projects without overwriting project-specific instructions. Generated skills are portable; agent adapters are baseline definitions, not proof of provider runtime compatibility. Review generated files and test provider discovery before use. No automatic external downloads, model calls, background execution or release publication. Task state uses the shared PROJECT_STATE.md until a task runner is implemented. CI validates generation, parity and unmanaged-file protection, not gameplay or actual provider execution.

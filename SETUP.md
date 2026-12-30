# Setup on Windows

About 20 minutes, once. You need a paid Claude plan for Claude Code.

## 1. Install the tools
Press the Windows key, type `PowerShell`, and press Enter. Paste these one at a time:
```
irm https://astral.sh/uv/install.ps1 | iex
irm https://claude.ai/install.ps1 | iex
```
**Close PowerShell and open it again.** Then check both:
```
uv --version
claude --version
```
Each should print a version number. `uv` installs the right Python for you.

## 2. Unzip and open the folder
Unzip `signal-over-box.zip` into Documents. In File Explorer, open the `signal-over-box` folder (the one containing `CLAUDE.md`), click the address bar, type `powershell`, and press Enter.

If Documents syncs to OneDrive, use a folder that does not, such as `C:\Projects`. Sync can lock files while they are being written.

## 3. Install the project and test it
```
uv sync
uv run pytest
uv run sob verify
```
Every test should pass, and `sob verify` should say PASS on final scores.

## 4. Start Claude Code
```
claude
```
- Sign in when the browser opens.
- Say yes to trusting the folder, and approve the `coaching-tree` server.
- Type `/mcp` to see that `coaching-tree` is connected, `/agents` to see both agents, and `/hooks` to see the guard.

## 5. Prove the guardrails work
Ask Claude: "Fetch https://www.pro-football-reference.com". It should be **blocked**. If the page loads, stop and tell Claude the guard hook is not running.

## Every week
Open the folder, type `powershell` in the address bar, then `claude`. Ask for what you need:
- "Run Chart Day"
- "Deep Dive on Ravens at Bengals"
- "Verify posts/my-draft.md"

Use `claude --permission-mode plan` when you want to change the system itself.

## If something breaks
- **`uv` is not recognized:** close PowerShell and open it again.
- **Claude says the guard hook failed:** run `uv --version`. The guard needs `uv`, and it blocks everything when it cannot run.
- **A chart is refused:** the message says what is missing. Fix that instead of saving the image another way.

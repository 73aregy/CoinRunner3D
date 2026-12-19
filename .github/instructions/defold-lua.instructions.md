---
applyTo: "main/**/*.lua,main/**/*.script,gui/**/*.gui_script,tests/**/*.lua"
---

Follow the root `AGENTS.md` and keep gameplay logic testable outside Defold APIs where practical.

- Keep functions short and state transitions explicit.
- Avoid hot-path allocations and unbounded loops.
- Preserve fixed pool limits and save compatibility.
- Keep single-touch and multi-touch actions separate; use `main/touch_guard.lua` for cancellation/re-arm behavior.
- Add Lua regression tests for pure logic changes and run all syntax checks.
- Verify Defold API signatures against the current official API/manual before relying on uncertain behavior.

-- Auto-resume Antigravity CLI (agy) panes with exact per-pane conversation UUID.
-- Pair with ~/.gemini/config/agy-osc7577-hook.py registered in ~/.gemini/config/hooks.json.
rex.set("resume.trust.agy", {
  command = { "agy", "--conversation", rex.match.uuid() },
  flags = {
    ["--dangerously-skip-permissions"] = "keep",
    ["--remote-control"] = "keep",
    ["--remote-agent"] = "keep",
    ["--agent"] = { action = "keep", values = 1 },
    ["--model"] = { action = "keep", values = 1 },
    ["--effort"] = { action = "keep", values = 1 },
    ["--mode"] = { action = "keep", values = 1 },
    ["--project"] = { action = "keep", values = 1 },
    ["--add-dir"] = { action = "keep", values = 1 },
    ["--continue"] = "drop",
    ["-c"] = "drop",
    ["--conversation"] = { action = "drop", values = 1 },
    ["--resume"] = { action = "drop", values = 1 },
    ["-r"] = { action = "drop", values = 1 },
    ["-i"] = { action = "drop", values = 1 },
    ["--prompt-interactive"] = { action = "drop", values = 1 },
  },
})

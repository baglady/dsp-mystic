---
name: lua-syntax-validation
description: Use this skill whenever editing, patching, or reconstructing a .lua file (especially norns scripts) before handing it back to the user. Triggers include adding code blocks to existing Lua files, fixing reported bugs in Lua scripts, merging snippets into a larger file, or any time the user pastes back a Lua file asking "is this right" / "check this" / "make this work". Validates syntax (balanced end/function/if, parseable) without needing norns-specific globals (params, softcut, screen, etc.) by using luac's parse-only mode, and checks structural placement of inserted blocks (e.g. confirming a snippet landed inside the intended function).
---

# Lua Syntax Validation

## Why this matters

norns scripts are plain Lua executed by matron. A single unbalanced `end`
(very easy to introduce when manually editing/pasting code blocks into an
existing file) doesn't always throw an obvious error -- depending on where
the imbalance falls, it can silently close the wrong function early,
leaving later code as orphaned top-level statements that may or may not
still execute, producing confusing "some things work, some don't" symptoms
rather than a clean crash.

## The validation method

norns-specific globals (`params`, `softcut`, `screen`, `engine`, `_path`,
`util`, `metro`, `clock`, etc.) don't exist outside norns, so the script
can't be *executed* in a sandbox. But it CAN be **parsed** -- syntax
validity (balanced blocks, valid expressions) is independent of whether
those globals exist at runtime.

```bash
# Install once per environment:
apt-get install -y lua5.4

# Parse-only check (compiles to bytecode in memory, doesn't run it):
luac5.4 -p path/to/script.lua && echo "SYNTAX OK"
```

If this fails, `luac` reports the exact line number of the syntax error
(often an `end` mismatch reported several lines after the actual problem,
since Lua only notices the imbalance once it hits EOF or an unexpected
token).

## Structural checks beyond syntax

A file can be syntactically valid Lua while still being *structurally*
wrong for the intended edit -- e.g. an extra `end` that closes `init()`
one statement early. The remaining code becomes top-level statements,
which is still valid Lua syntax (and on norns, top-level statements DO run
once at load time) but breaks the intended scoping/order.

After syntax passes, check placement of any inserted block:

```bash
python3 -c "
import re
data = open('script.lua').read()
m = re.search(r'function init\(\)(.*?)\nfunction next_function_name', data, re.S)
init_body = m.group(1)
print('my_inserted_marker in init():', 'my_inserted_marker' in init_body)
print('expected_last_call in init():', 'expected_last_call()' in init_body)
"
```

Confirm the inserted code AND the function's original tail-end statements
are both still inside the same body.

## Workflow when fixing a pasted-back file

1. Save the user's pasted content to a file.
2. Run `luac5.4 -p` -- if it fails, locate and fix the reported line.
3. Run the structural placement check for the specific edit that was made.
4. Run `luac5.4 -p` again on the fixed version to confirm.
5. Hand back the corrected file -- prefer a downloadable file over asking
   the user to paste large blocks into nano/SSH again (paste-based editing
   on embedded devices is unreliable; see norns-web-control skill's notes
   on file transfer methods).

## Common sources of imbalance when patching norns scripts

- Pasting a new function definition (e.g. `osc.event = function() ... end`)
  near the end of `init()` -- easy to either forget the `end` for the new
  function, or leave an extra `end` from the original code structure now
  duplicated.
- Duplicated comment blocks from copy-paste don't affect syntax (`--` lines
  are ignored) but are worth cleaning up for readability.
- `params:add{...}` and `params:add{type=..., action=function(v) ... end}`
  patterns nest an anonymous function inside a table constructor `{}` --
  both the function's `end` AND the table's `}` are needed; miscounting
  either breaks things differently (function `end` missing -> syntax
  error; `}` missing -> the next `params:add` call gets swallowed as an
  argument).

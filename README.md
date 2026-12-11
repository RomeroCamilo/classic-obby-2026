# Classic Obby

A 2007-style Roblox obby in the sky: 14 stages, a checkpoint on every stage, and a winners area. Synced with [Rojo](https://github.com/rojo-rbx/rojo) 7.7.0.

## Working on the game

1. Run `rojo serve` in this folder.
2. Open the game in Roblox Studio and click **Connect** in the Rojo plugin.
3. Edit files here. Saved changes sync to Studio.

**Rojo owns the whole game.** When you connect, it deletes anything in Workspace, Lighting, StarterGui and most other services that isn't in this project (see `$ignoreUnknownInstances` in `default.project.json`). ServerStorage is left alone.

## Where things are

| Path | What it does |
|---|---|
| `tools/build_map.py` | Defines every stage. Run `python3 tools/build_map.py` after editing it. It stops if a jump is impossible. |
| `src/workspace/Obby.model.json` | The generated map. Don't edit it by hand. |
| `src/server/Progress.luau` | Spawning, checkpoints, falling, leaderboard, saving |
| `src/server/Hazards.luau` | Lava, conveyors, disappearing bricks, moving platforms, spinners |
| `src/client/init.client.luau` | Studs and the hint bar |

Checkpoints only last while you're in the game; everyone starts at stage 1. Wins are saved, which only works in a published game. To test it in Studio, turn on **Studio Access to API Services** in the game's security settings.

## Publishing to Roblox

Publish only captures whatever is currently synced into Studio's Explorer at that moment — it does not re-read the `src/` files fresh. If `rojo serve` isn't running or Studio isn't connected when you publish, Studio still has the old version in its Explorer, and Publish would ship stale code.

Safe sequence, every time:

1. `rojo serve` running
2. Studio connected (Rojo plugin → Connect)
3. Confirm your latest edits show up in the Explorer
4. Then Publish (File → Publish to Roblox)

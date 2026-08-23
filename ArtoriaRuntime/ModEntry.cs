using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.Xna.Framework;
using StardewModdingAPI;
using StardewModdingAPI.Events;
using StardewValley;
using StardewValley.Pathfinding;

namespace Codex.ArtoriaRuntime;

/// <summary>
/// Runtime companion and schedule engine for Artoria Pendragon.
/// Manages schedule initializations, dynamic stride gait synchronization,
/// and obstacle-aware companion tethering with fail-safe warping.
/// </summary>
public sealed class ModEntry : Mod
{
    private const string NpcName = "Codex.ArtoriaSourceTest_Artoria";
    private const int RetryLimit = 120;
    private const float NativeStrideDistance = 4.0f; // Pixels per walk frame in vanilla Stardew
    private const float BaseAnimationInterval = 175.0f; // Default Stardew walk frame duration (ms)

    private bool pendingLoadRepair;
    private int repairAttempts;

    // Follower / Companion state
    private bool isCompanionMode;
    private Vector2 lastRecordedPosition = Vector2.Zero;
    private int lastPathRecalculationTick;

    public override void Entry(IModHelper helper)
    {
        helper.Events.GameLoop.SaveLoaded += this.OnSaveLoaded;
        helper.Events.GameLoop.DayStarted += this.OnDayStarted;
        helper.Events.GameLoop.TimeChanged += this.OnTimeChanged;
        helper.Events.GameLoop.UpdateTicked += this.OnUpdateTicked;

        helper.ConsoleCommands.Add(
            "artoria_status",
            "Show Artoria's current location, appearance, loaded schedule, and companion state.",
            this.OnStatusCommand
        );
        helper.ConsoleCommands.Add(
            "artoria_repair",
            "Reload Artoria's schedule, reset pathfinding controllers, and move her to the current checkpoint.",
            this.OnRepairCommand
        );
        helper.ConsoleCommands.Add(
            "artoria_follow",
            "Toggle or set Artoria's companion following mode ('artoria_follow' or 'artoria_follow on|off').",
            this.OnFollowCommand
        );
    }

    private void OnSaveLoaded(object? sender, SaveLoadedEventArgs e)
    {
        this.pendingLoadRepair = true;
        this.repairAttempts = 0;
        this.isCompanionMode = false;
    }

    private void OnDayStarted(object? sender, DayStartedEventArgs e)
    {
        this.pendingLoadRepair = false;
        this.isCompanionMode = false;
        this.TryInitializeSchedule(catchUp: false, reason: "day start");
    }

    private void OnUpdateTicked(object? sender, UpdateTickedEventArgs e)
    {
        if (!Context.IsWorldReady)
            return;

        // 1. Existing-save schedule initialization retry loop
        if (this.pendingLoadRepair && e.IsMultipleOf(15))
        {
            this.repairAttempts += 15;
            if (this.TryInitializeSchedule(catchUp: Game1.timeOfDay > 600, reason: "existing-save load"))
            {
                this.pendingLoadRepair = false;
            }
            else if (this.repairAttempts >= RetryLimit)
            {
                this.pendingLoadRepair = false;
                this.Monitor.Log(
                    $"Artoria wasn't available after {RetryLimit} update ticks. Run 'artoria_status' after the save finishes loading.",
                    LogLevel.Warn
                );
            }
        }

        // 2. Real-time Gait & Companion Update
        NPC? npc = FindArtoria();
        if (npc is null)
            return;

        this.SynchronizeGaitAnimation(npc);

        if (this.isCompanionMode)
        {
            this.UpdateCompanionTether(npc, Game1.player, (int)e.Ticks);
        }
    }

    /// <summary>
    /// Synchronizes sprite frame intervals to actual pixel displacement per tick,
    /// eliminating foot slippage ("moonwalking") across all movement speeds.
    /// </summary>
    private void SynchronizeGaitAnimation(NPC npc)
    {
        Vector2 currentPos = npc.Position;
        if (this.lastRecordedPosition == Vector2.Zero)
        {
            this.lastRecordedPosition = currentPos;
            return;
        }

        float displacement = Vector2.Distance(currentPos, this.lastRecordedPosition);
        this.lastRecordedPosition = currentPos;

        if (npc.isMoving() && displacement > 0.05f)
        {
            // Calculate proportional interval: higher displacement -> shorter frame duration
            float dynamicInterval = (NativeStrideDistance / displacement) * (BaseAnimationInterval / 4f);
            npc.Sprite.interval = Math.Clamp(dynamicInterval, 35.0f, 250.0f);
        }
        else if (!npc.isMoving())
        {
            npc.Sprite.interval = BaseAnimationInterval;
        }
    }

    /// <summary>
    /// Multi-tier obstacle-aware companion tethering.
    /// Uses discrete A* navigation for normal ranges and verified safe-tile warps
    /// for extreme distances/noclip desynchronizations to prevent clipping through solid geometry.
    /// </summary>
    private void UpdateCompanionTether(NPC follower, Farmer leader, int currentTick)
    {
        if (leader.currentLocation is null || follower.currentLocation is null)
            return;

        // If across different maps: safely warp follower to leader's location
        if (follower.currentLocation != leader.currentLocation)
        {
            Vector2 safeTile = Utility.recursiveFindOpenTileForCharacter(follower, leader.currentLocation, leader.Tile, 5);
            Game1.warpCharacter(follower, leader.currentLocation.NameOrUniqueName, safeTile);
            follower.controller = null;
            return;
        }

        float tileDistance = Vector2.Distance(follower.Tile, leader.Tile);

        // Tier 1: Comfort Zone (<= 2.5 tiles) -> Idle / Face Leader
        if (tileDistance <= 2.5f)
        {
            if (follower.controller is not null)
            {
                follower.controller = null;
                follower.Halt();
                follower.faceGeneralDirection(leader.getStandingPosition(), 0, false, true);
            }
            return;
        }

        // Tier 2: Normal Navigation Range (2.5 to 10 tiles) -> Obstacle-Aware A* Pathfinding
        if (tileDistance > 2.5f && tileDistance <= 10.0f)
        {
            // Recalculate A* route periodically (every 30 ticks = 0.5s) to avoid node staleness
            if (follower.controller is null || (currentTick - this.lastPathRecalculationTick > 30))
            {
                this.lastPathRecalculationTick = currentTick;

                // Adjust sprint speed based on distance to catch up naturally
                follower.speed = (byte)(tileDistance > 5f ? Math.Min(6, leader.speed + 2) : leader.speed);

                Point targetPoint = new Point((int)leader.Tile.X, (int)leader.Tile.Y);
                PathFindController pathController = new PathFindController(
                    follower,
                    follower.currentLocation,
                    targetPoint,
                    -1,
                    (c, loc) => c.faceGeneralDirection(leader.getStandingPosition(), 0, false, true)
                );

                if (pathController.pathToEndPoint is not null && pathController.pathToEndPoint.Count > 0)
                {
                    follower.controller = pathController;
                }
            }
            return;
        }

        // Tier 3: Extreme Distance (> 10 tiles) or Leader on Unwalkable Tile (e.g. Noclip/Roof)
        // -> Never Lerp through walls; find verified open ground tile and teleport cleanly
        if (tileDistance > 10.0f)
        {
            Vector2 safeTile = Utility.recursiveFindOpenTileForCharacter(follower, leader.currentLocation, leader.Tile, 6);
            if (safeTile != Vector2.Zero && !safeTile.Equals(follower.Tile))
            {
                follower.setTilePosition((int)safeTile.X, (int)safeTile.Y);
                follower.controller = null;
                follower.Halt();
                follower.faceGeneralDirection(leader.getStandingPosition(), 0, false, true);
                this.Monitor.Log($"Artoria safely warped to companion checkpoint {safeTile} (prevented obstacle clip).", LogLevel.Trace);
            }
        }
    }

    private void OnTimeChanged(object? sender, TimeChangedEventArgs e)
    {
        if (!Context.IsWorldReady || this.isCompanionMode)
            return;

        NPC? npc = FindArtoria();
        if (npc is null)
            return;

        bool loadedNow = false;
        if (npc.Schedule is null || npc.Schedule.Count == 0)
        {
            npc.reloadData();
            loadedNow = npc.TryLoadSchedule();
        }

        int elapsedMinutes = ToMinutes(e.NewTime) - ToMinutes(e.OldTime);
        bool largeTimeJump = elapsedMinutes > 10;
        if ((loadedNow || largeTimeJump) && e.NewTime > 600)
        {
            if (this.WarpToCurrentCheckpoint(npc, e.NewTime))
            {
                string reason = loadedNow ? "a missing schedule was loaded" : $"time jumped by {elapsedMinutes} minutes";
                this.Monitor.Log($"Caught Artoria up to {e.NewTime} because {reason}.", LogLevel.Info);
            }
        }
    }

    private bool TryInitializeSchedule(bool catchUp, string reason)
    {
        NPC? npc = FindArtoria();
        if (npc is null)
            return false;

        npc.reloadData();
        bool loaded = npc.TryLoadSchedule();
        if (!loaded || npc.Schedule is null || npc.Schedule.Count == 0)
        {
            this.Monitor.Log(
                $"Artoria exists at {DescribePosition(npc)}, but no schedule could be loaded for {Game1.currentSeason} {Game1.dayOfMonth}.",
                LogLevel.Error
            );
            return false;
        }

        bool caughtUp = catchUp && this.WarpToCurrentCheckpoint(npc, Game1.timeOfDay);
        this.Monitor.Log(
            $"Initialized Artoria's '{npc.ScheduleKey}' schedule ({npc.Schedule.Count} checkpoints) for {reason}"
            + (caughtUp ? $" and caught her up to {Game1.timeOfDay}." : "."),
            LogLevel.Info
        );
        return true;
    }

    private bool WarpToCurrentCheckpoint(NPC npc, int currentTime)
    {
        if (npc.Schedule is null || npc.Schedule.Count == 0)
            return false;

        KeyValuePair<int, SchedulePathDescription>? selected = npc.Schedule
            .Where(entry => entry.Key <= currentTime)
            .OrderBy(entry => entry.Key)
            .Cast<KeyValuePair<int, SchedulePathDescription>?>()
            .LastOrDefault();

        if (selected is null)
            return false;

        SchedulePathDescription checkpoint = selected.Value.Value;
        if (string.IsNullOrWhiteSpace(checkpoint.targetLocationName))
            return false;

        Game1.warpCharacter(npc, checkpoint.targetLocationName, checkpoint.targetTile);
        npc.faceDirection(checkpoint.facingDirection);
        npc.endOfRouteMessage.Value = checkpoint.endOfRouteMessage;
        npc.nextEndOfRouteMessage = checkpoint.endOfRouteMessage;
        return true;
    }

    private void OnFollowCommand(string command, string[] args)
    {
        if (!Context.IsWorldReady)
        {
            this.Monitor.Log("Load a save before using artoria_follow.", LogLevel.Warn);
            return;
        }

        NPC? npc = FindArtoria();
        if (npc is null)
        {
            this.Monitor.Log($"Artoria was not found. Expected internal ID: {NpcName}", LogLevel.Error);
            return;
        }

        if (args.Length > 0)
        {
            this.isCompanionMode = args[0].Equals("on", StringComparison.OrdinalIgnoreCase) ||
                                  args[0].Equals("true", StringComparison.OrdinalIgnoreCase) ||
                                  args[0].Equals("1", StringComparison.OrdinalIgnoreCase);
        }
        else
        {
            this.isCompanionMode = !this.isCompanionMode;
        }

        if (!this.isCompanionMode)
        {
            npc.controller = null;
            npc.Halt();
            this.TryInitializeSchedule(catchUp: true, reason: "companion mode deactivated");
            this.Monitor.Log("Artoria follower mode: OFF (resumed daily schedule).", LogLevel.Info);
        }
        else
        {
            npc.controller = null;
            this.Monitor.Log("Artoria follower mode: ON (accompanying player with obstacle-aware pathing & dynamic stride sync).", LogLevel.Info);
        }
    }

    private void OnStatusCommand(string command, string[] args)
    {
        if (!Context.IsWorldReady)
        {
            this.Monitor.Log("Load a save before using artoria_status.", LogLevel.Warn);
            return;
        }

        NPC? npc = FindArtoria();
        if (npc is null)
        {
            this.Monitor.Log($"Artoria was not found. Expected internal ID: {NpcName}", LogLevel.Error);
            return;
        }

        string schedule = npc.Schedule is null || npc.Schedule.Count == 0
            ? "NONE"
            : string.Join(
                ", ",
                npc.Schedule.OrderBy(entry => entry.Key).Select(entry =>
                    $"{entry.Key}->{entry.Value.targetLocationName}({entry.Value.targetTile.X},{entry.Value.targetTile.Y})"
                )
            );

        this.Monitor.Log(
            $"Artoria status | date={Game1.currentSeason} {Game1.dayOfMonth}, {Game1.year}"
            + $" | time={Game1.timeOfDay} | position={DescribePosition(npc)}"
            + $" | companionMode={this.isCompanionMode}"
            + $" | scheduleKey={npc.ScheduleKey ?? "NONE"} | checkpoints={schedule}",
            LogLevel.Info
        );
    }

    private void OnRepairCommand(string command, string[] args)
    {
        if (!Context.IsWorldReady)
        {
            this.Monitor.Log("Load a save before using artoria_repair.", LogLevel.Warn);
            return;
        }

        this.isCompanionMode = false;
        NPC? npc = FindArtoria();
        if (npc is not null)
        {
            npc.controller = null;
            npc.Halt();
        }

        this.TryInitializeSchedule(catchUp: true, reason: "manual repair command");
        this.OnStatusCommand("artoria_status", Array.Empty<string>());
    }

    private static NPC? FindArtoria()
    {
        return Game1.getCharacterFromName(NpcName, mustBeVillager: false, includeEventActors: false);
    }

    private static string DescribePosition(NPC npc)
    {
        string location = npc.currentLocation?.NameOrUniqueName ?? "no location";
        return $"{location} ({npc.TilePoint.X},{npc.TilePoint.Y})";
    }

    private static int ToMinutes(int time)
    {
        return (time / 100 * 60) + (time % 100);
    }
}

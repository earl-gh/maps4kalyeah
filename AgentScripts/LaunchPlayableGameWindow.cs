// Configures a live, focused Play Mode Game Window for immediate WASD + Mouse Look walking around Map #1: BRANCH.
// Run AFTER entering Play Mode:
//   unity command script run --file AgentScripts/LaunchPlayableGameWindow.cs --entry BranchPlayableLauncher.ConfigureLiveFreeRoam --project-path "C:\Users\Jnorlynne\My project (2)" --timeout 60

using System;
using System.Text;
using Branch.Gameplay;
using Unity.Cinemachine;
using UnityEditor;
using UnityEngine;

public static class BranchPlayableLauncher
{
    public static string ConfigureLiveFreeRoam()
    {
        if (!Application.isPlaying)
            throw new InvalidOperationException("Not in Play Mode yet!");

        var sb = new StringBuilder();

        // 1. Focus and maximize the Game window so it fills the Unity viewport cleanly
        Type gvType = typeof(EditorWindow).Assembly.GetType("UnityEditor.GameView");
        EditorWindow gv = gvType != null ? EditorWindow.GetWindow(gvType, false, "Game", true) : null;
        if (gv != null)
        {
            gv.maximized = true;
            gv.Focus();
            gv.Repaint();
            sb.AppendLine("Game window focused & maximized.");
        }

        // 2. Enable full mouse-look & responsive PC controls (runtime only, zero scene edits!)
        var hero = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
        var camRig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
        var roundMgr = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
        var brain = UnityEngine.Object.FindAnyObjectByType<CinemachineBrain>();
        var boot = UnityEngine.Object.FindAnyObjectByType<BranchSceneBootstrap>();

        if (boot != null)
        {
            BranchSceneBootstrap.RestoreBakedCellBatchLightmaps();
            boot.PushHeightFogGlobals();
        }

        if (brain != null) brain.enabled = true;
        if (camRig != null)
        {
            camRig.enabled = true;
            camRig.lockCursorOnPlay = true; // Click inside Game window -> Mouse Look; press Esc -> unlock cursor!
        }

        if (hero != null)
        {
            hero.enabled = true;
            hero.ClearSyntheticInput();
            hero.SetMovementLocked(false, false);
            hero.SetMeleeEquipped(false);
            hero.signatureAbilityEnabled = true; // Enables 'E' tactical dash
            hero.TeleportTo(new Vector3(-2.0f, 0.02f, -24.0f), Quaternion.Euler(0f, 0f, 0f));
            if (camRig != null)
                camRig.SetYawPitch(0f, 5f);
            sb.AppendLine($"Hero ready at Sangang-Daan {hero.transform.position} (grounded={hero.IsGrounded}, rifle=ON, E-Dash=ON).");
        }

        // 3. Drop Buy Barriers & extend runtime free-roam timer (1 hour) so the player can walk the entire map without round reset!
        if (roundMgr != null)
        {
            roundMgr.liveRoundDuration = 3600f;
            roundMgr.SkipBuyPhaseNow();
            sb.AppendLine($"Buy Barriers dropped (phase={roundMgr.CurrentPhase}, free-roam timer={roundMgr.PhaseTimeRemaining:F0}s) -> full map open.");
        }

        return sb.ToString();
    }
}

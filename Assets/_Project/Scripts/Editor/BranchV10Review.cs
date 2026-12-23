using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Branch.Gameplay;
using Branch.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Branch.Editor
{
    /// <summary>
    /// Plays the corner by itself: measures every camera, then photographs the key views through the phone shader.
    /// Command line: -executeMethod Branch.Editor.BranchV10Review.Run (without -quit). Pictures land in Builds/Review.
    /// </summary>
    public static class BranchV10Review
    {
        private const string Running = "BranchV10Review.Running";
        private const string Out = "Builds/Review";

        private static readonly (string id, Vector3 at, Vector3 look)[] Views =
        {
            ("02_a_long", new Vector3(-28.9f, 0f, -14.2f), new Vector3(-29.2f, 1.8f, -2.6f)),
            ("03_a_site", new Vector3(-29.8f, 0f, 6.4f), new Vector3(-26.0f, 2.9f, 18.0f)),
            ("04_imprenta", new Vector3(-14.1f, 0f, -6.8f), new Vector3(-14.3f, 2.3f, 2.0f)),
            ("06_azotea", new Vector3(-15.75f, 3.8f, 15.4f), new Vector3(-26.3f, 0.9f, 15.4f))
        };

        private static readonly (string id, Vector3 eye, Vector3 look, float fov)[] Closeups =
        {
            ("21_fountain", new Vector3(-23.6f, 1.5f, 11.6f), new Vector3(-26.2f, 1.75f, 16.6f), 44f),
            ("31_tranvia", new Vector3(-32.4f, 1.6f, -9.2f), new Vector3(-28.9f, 1.9f, -2.6f), 56f),
            ("32_bridge_a", new Vector3(-19.0f, 3.4f, 9.6f), new Vector3(-26.5f, 0.6f, 17.6f), 56f),
            ("33_bridge_b", new Vector3(21.4f, 2.6f, 10.0f), new Vector3(27.0f, 1.2f, 17.4f), 56f),
            ("34_street_b", new Vector3(21.6f, 1.6f, -16.0f), new Vector3(20.6f, 2.8f, -4.0f), 56f),
            ("35_arcade", new Vector3(-26.0f, 1.6f, 20.6f), new Vector3(-22.6f, 3.2f, 27.0f), 60f),
            ("36_vista_west", new Vector3(-15.4f, 5.6f, 16.0f), new Vector3(-60f, 9.0f, 24f), 60f),
            ("37_vista_east", new Vector3(9.0f, 5.6f, 16.0f), new Vector3(60f, 12.0f, 24f), 60f),
            ("38_mid", new Vector3(-1.0f, 1.6f, 22.6f), new Vector3(0.6f, 3.2f, 0.0f), 60f),
            ("43_past_from_now", new Vector3(7f, 1.6f, 2f), new Vector3(-9f, 2.0f, -3.8f), 60f),
            ("44_now_from_past", new Vector3(-5f, 1.6f, 5f), new Vector3(9f, 2.2f, -0.1f), 60f),
            ("45_tram_end", new Vector3(-31.6f, 1.6f, 4.6f), new Vector3(-28.7f, 1.3f, 0.2f), 52f),
            ("46_flower_stall", new Vector3(-18.6f, 1.6f, 10.6f), new Vector3(-21.6f, 1.6f, 14.4f), 50f),
            ("47_tree_b", new Vector3(30.2f, 1.6f, 17.6f), new Vector3(33.4f, 3.0f, 22.6f), 64f),
            ("48_tiket", new Vector3(21.6f, 1.6f, 11.6f), new Vector3(26.0f, 2.2f, 16.6f), 60f),
            ("41_sanglaan", new Vector3(23.2f, 2.2f, -9.2f), new Vector3(19.3f, 2.7f, -9.0f), 60f),
            ("42_relojero", new Vector3(-27.4f, 1.7f, -13.5f), new Vector3(-34.5f, 2.6f, -3.5f), 50f),
            ("22_sign", new Vector3(-13.6f, 1.5f, -4.6f), new Vector3(-13.6f, 3.2f, 0.6f), 56f),
            ("23_street", new Vector3(-14.6f, 1.6f, -14.5f), new Vector3(-14.4f, 2.6f, 0f), 56f),
            ("24_hell", new Vector3(-23.4f, 1.5f, 17.4f), new Vector3(-16.5f, 2.4f, 17.6f), 62f)
        };

        private static IEnumerator<float> s_Script;
        private static double s_WakeAt;
        private static int s_Bad;
        private static (string id, long count) s_Heaviest;

        public static void Run()
        {
            EditorSceneManager.OpenScene(BranchV10Corner.ScenePath);
            SessionState.SetBool(Running, true);
            EditorApplication.EnterPlaymode();
        }

        [InitializeOnLoadMethod]
        private static void Resume()
        {
            if (!SessionState.GetBool(Running, false))
                return;
            EditorApplication.playModeStateChanged += change =>
            {
                if (change != PlayModeStateChange.EnteredPlayMode)
                    return;
                Directory.CreateDirectory(Out);
                s_Script = Steps();
                EditorApplication.update += Tick;
            };
        }

        private static void Tick()
        {
            if (Time.timeAsDouble < s_WakeAt)
                return;
            try
            {
                if (s_Script.MoveNext())
                {
                    s_WakeAt = Time.timeAsDouble + s_Script.Current;
                    return;
                }
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                s_Bad++;
            }
            EditorApplication.update -= Tick;
            SessionState.SetBool(Running, false);
            Debug.Log($"[V10 CHECK] finished, {s_Bad} failed; heaviest view {s_Heaviest.id} with {s_Heaviest.count} triangles");
            EditorApplication.Exit(s_Bad == 0 ? 0 : 1);
        }

        private static void Check(string what, float got, float want, float slack)
        {
            bool ok = Mathf.Abs(got - want) <= slack;
            if (!ok)
                s_Bad++;
            Debug.Log($"[V10 CHECK] {(ok ? "ok  " : "FAIL")} {what}: {got:F3}, wanted {want:F3} within {slack:F3}");
        }

        private static void CheckTrue(string what, bool ok) => Check(what, ok ? 1f : 0f, 1f, 0f);

        private static IEnumerator<float> Steps()
        {
            Time.captureFramerate = 60; // game time steps like a 60 FPS phone, however slow this machine is
            QualitySettings.SetQualityLevel(1, true); // Android_Med, the phone tier the plan is judged on
            var hero = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
            var rig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
            var rounds = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
            BranchPlayerSettings.RightShoulder = true;
            BranchPlayerSettings.ReducedCameraMotion = false;
            yield return 0.6f;
            Camera cam = Camera.main;
            BranchWebPhone.WarmUp(); // the web page does this at its start, so an error in it must show here
            yield return 0.2f;

            // Cameras, standing in the open plaza.
            var open = new Vector3(-29.6f, 0.05f, 12.6f);
            hero.TeleportTo(open, Quaternion.Euler(0f, 180f, 0f));
            yield return 0.8f;
            CheckTrue("hero stands on the ground", hero.IsGrounded);
            Check("hip boom", rig.thirdPersonFollow.CameraDistance, 2.40f, 0.02f);
            Check("hip view angle", cam.fieldOfView, 56f, 0.2f);
            rig.SetShoulderAim(true);
            yield return 0.5f;
            Check("shoulder aim boom", rig.thirdPersonFollow.CameraDistance, 1.90f, 0.02f);
            Check("shoulder aim view angle", cam.fieldOfView, 48f, 0.2f);
            CheckTrue("shoulder aim is not ADS", rig.IsShoulderAim && !rig.IsAds);
            rig.SetAds(true);
            yield return 0.5f;
            Check("ADS boom", rig.thirdPersonFollow.CameraDistance, 1.50f, 0.02f);
            Check("ADS view angle", cam.fieldOfView, 40f, 0.2f);
            rig.SetAds(false);
            rig.SetShoulderAim(false);
            yield return 0.5f;

            // Shoulder side is saved at once but waits for the next round.
            rounds.SkipBuyPhaseNow();
            BranchPlayerSettings.RightShoulder = false;
            yield return 0.4f;
            CheckTrue("shoulder waits during a live round", rig.IsRightShoulder);
            rounds.StartRound(2, false);
            yield return 0.5f;
            CheckTrue("shoulder changes next round", !rig.IsRightShoulder);
            Check("camera is on the left", rig.CameraSide, 0f, 0.01f);
            BranchPlayerSettings.RightShoulder = true;
            yield return 0.5f;
            Check("buy phase change is immediate", rig.CameraSide, 1f, 0.01f);
            rounds.SkipBuyPhaseNow();

            foreach (int fps in new[] { 60, 30 })
            {
                Time.captureFramerate = fps;
                foreach (float step in Speed(hero, rig, cam, open, true, fps)) yield return step;
                foreach (float step in Speed(hero, rig, cam, open, false, fps)) yield return step;
            }
            Time.captureFramerate = 60;
            foreach (float step in Moves(hero, rig)) yield return step;
            foreach (float step in Dashes(hero, rig, cam, open)) yield return step;
            foreach (float step in SkillViews(hero, rig, cam, open)) yield return step;
            foreach (float step in Minimap(hero, rig, cam, open)) yield return step;
            foreach (float step in Walls(hero, rig, cam)) yield return step;
            foreach (float step in Crossing(hero)) yield return step;

            // Stills jump across the seam, which no player can do, so the crossing effect rests while they are taken.
            UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>().shiver.weight = 0f;
            UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>().shiver.enabled = false;
            // The slight vignette belongs to 1896 only.
            {
                var seam = UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>();
                CheckTrue("the 1896 vignette is in the scene", seam.past != null);
                hero.TeleportTo(new Vector3(-14f, 0.05f, -4f), Quaternion.identity);
                yield return 1f;
                Check("the vignette is on in 1896", seam.past.weight, 1f, 0.02f);
                hero.TeleportTo(new Vector3(16f, 0.05f, -24f), Quaternion.identity);
                yield return 1f;
                Check("the vignette is off in 2026", seam.past.weight, 0f, 0.02f);
            }
            // Key views through the real rig, in each aiming state.
            foreach (var v in Views)
            {
                hero.TeleportTo(v.at + Vector3.up * 0.05f, Quaternion.identity);
                Vector3 to = v.look - (v.at + Vector3.up * 1.18f);
                rig.SetYawPitch(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -Mathf.Atan2(to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg);
                yield return 1.2f;
                HeroIsLit(hero, v.id);
                Shoot(cam, v.id);
                if (v.id != "04_imprenta" && v.id != "03_a_site")
                    continue;
                rig.SetShoulderAim(true);
                yield return 0.5f;
                Shoot(cam, v.id + "_shoulder");
                rig.SetAds(true);
                yield return 0.5f;
                Shoot(cam, v.id + "_ads");
                ShootWithHud(cam, v.id + "_ads_hud");
                rig.SetAds(false);
                rig.SetShoulderAim(false);
                yield return 0.5f;
                ShootWithHud(cam, v.id + "_hud");
            }

            var panel = UnityEngine.Object.FindAnyObjectByType<BranchSettingsPanel>();
            panel.Show(true);
            yield return 0.2f;
            ShootWithHud(cam, "30_settings");
            panel.Show(false);

            var brain = cam.GetComponent<Unity.Cinemachine.CinemachineBrain>();
            brain.enabled = false;
            hero.visualRoot.gameObject.SetActive(false);
            foreach (var c in Closeups)
            {
                cam.transform.position = c.eye;
                cam.transform.LookAt(c.look);
                cam.fieldOfView = c.fov;
                yield return 0.1f;
                Shoot(cam, c.id);
            }
            foreach (float step in Sweep(hero, cam)) yield return step;
        }

        private static IEnumerable<float> Speed(DeadlockHeroController hero, DeadlockCameraRig rig, Camera cam, Vector3 from, bool dash, int fps)
        {
            string name = (dash ? "dash" : "slide") + " at " + fps + " FPS";
            hero.TeleportTo(from, Quaternion.Euler(0f, 180f, 0f));
            yield return 0.8f;
            float yaw = rig.Yaw, lag = 0f, wide = 0f;
            hero.NotifyEliminationForSignatureReset(); // refills the dash
            Vector3 start = hero.transform.position;
            CheckTrue(name + " starts", dash ? hero.TryUseSignatureAbility() : hero.TryStartSlide(Vector3.back));
            float end = Time.time + 0.5f;
            while (Time.time < end)
            {
                yield return 0f;
                Vector3 pivot = rig.cameraPivot.position - hero.transform.position;
                pivot.y = 0f;
                lag = Mathf.Max(lag, pivot.magnitude);
                wide = Mathf.Max(wide, cam.fieldOfView);
            }
            Debug.Log($"[V10 CHECK] {name} moved {Vector3.Distance(start, hero.transform.position):F2} m from {start}");
            Check(name + " lets the hero pull ahead", lag, dash ? rig.dashLagMetres : rig.slideLagMetres, 0.05f);
            Check(name + " widens the view", wide, 56f + (dash ? rig.dashFovKick : rig.slideFovKick), 0.4f);
            Check(name + " never turns the aim", rig.Yaw, yaw, 0.001f);
            yield return 1.2f;
            Check(name + " camera catches up", rig.SpeedKick, 0f, 0.001f);
        }

        /// <summary>The stick is a slider, the start and stop have a rise, and a slow phone does not walk in slow motion.</summary>
        private static IEnumerable<float> Moves(DeadlockHeroController hero, DeadlockCameraRig rig)
        {
            var from = new Vector3(-29.6f, 0.05f, 12.6f);
            foreach (var (push, speed) in new[] { (0.3f, 2.0f), (0.6f, 3.0f), (0.76f, 4.1f), (1f, 5.2f) })
            {
                hero.TeleportTo(from, Quaternion.Euler(0f, 180f, 0f));
                yield return 0.2f;
                hero.SetMobileMoveInput(new Vector2(0f, push));
                yield return 0.6f;
                Check($"speed with the stick at {push * 100f:F0}%", hero.HorizontalSpeed, speed, 0.2f);
                hero.ClearSyntheticInput();
                yield return 0.6f;
                Check($"standing after {push * 100f:F0}%", hero.HorizontalSpeed, 0f, 0.05f);
            }
            foreach (int fps in new[] { 60, 20 })
            {
                Time.captureFramerate = fps;
                hero.TeleportTo(from, Quaternion.Euler(0f, 180f, 0f));
                yield return 0.3f;
                hero.SetMobileMoveInput(Vector2.up);
                yield return 0.5f;
                Vector3 a = hero.transform.position;
                float t = Time.time;
                yield return 0.5f;
                Check($"metres a second on the ground at {fps} FPS", Vector3.Distance(a, hero.transform.position) / (Time.time - t), 5.2f, 0.25f);
                hero.ClearSyntheticInput();
            }
            Time.captureFramerate = 60;
            yield return 0.4f;
        }

        /// <summary>The dash goes where the stick points, never turns the aim, and the leading foot reaches that way.</summary>
        private static IEnumerable<float> Dashes(DeadlockHeroController hero, DeadlockCameraRig rig, Camera cam, Vector3 from)
        {
            var body = hero.GetComponent<BranchHeroBody>();
            CheckTrue("the body script reaches the hero's bones", body != null && body.isActiveAndEnabled);
            foreach (var (name, stick) in new[] { ("forward", Vector2.up), ("right", Vector2.right), ("left", Vector2.left), ("back", Vector2.down), ("back right", new Vector2(0.71f, -0.71f)) })
            {
                hero.TeleportTo(from, Quaternion.Euler(0f, 180f, 0f));
                yield return 0.5f;
                hero.NotifyEliminationForSignatureReset();
                if (name == "right")
                {
                    hero.TeleportTo(from + Vector3.right * 2f, Quaternion.Euler(0f, 180f, 0f)); // room for six metres before the wall
                    yield return 0.3f;
                }
                Vector3 a = hero.transform.position, want = rig.PlanarRight * stick.x + rig.PlanarForward * stick.y;
                hero.SetMobileMoveInput(stick);
                CheckTrue($"dash {name} starts", hero.TryUseSignatureAbility());
                yield return 0.2f;
                Vector3 foot = hero.transform.TransformDirection(body.LeadFoot);
                Check($"dash {name}: the leading foot is a step away", new Vector2(foot.x, foot.z).magnitude, 0.38f, 0.12f);
                foot.y = 0f;
                Check($"dash {name}: the leading foot reaches that way", Vector3.Dot(foot.normalized, want.normalized), 1f, 0.15f);
                CheckTrue($"dash {name} keeps the slingshot up", !hero.IsWeaponLowered);
                Shoot(cam, "40_dash_" + name.Replace(' ', '_'));
                while (hero.IsSignatureDashing)
                    yield return 0f;
                Vector3 went = hero.transform.position - a;
                went.y = 0f;
                Check($"dash {name}, metres", went.magnitude, hero.signatureDashDistance, 0.5f);
                Check($"dash {name}, degrees off the stick", Vector3.Angle(went, want), 0f, 4f);
                hero.ClearSyntheticInput();
                yield return 0.5f;
            }
            foreach (var (name, stick) in new[] { ("run_forward", Vector2.up), ("run_right", Vector2.right), ("run_back_left", new Vector2(-0.71f, -0.71f)) })
            {
                hero.TeleportTo(from, Quaternion.Euler(0f, 180f, 0f));
                hero.SetMobileMoveInput(stick);
                yield return 0.55f;
                Shoot(cam, "41_" + name);
                hero.ClearSyntheticInput();
                yield return 0.4f;
            }
        }

        /// <summary>Skill 1 on the map and the ultimate from the far view, through the same calls as the buttons.</summary>
        private static IEnumerable<float> SkillViews(DeadlockHeroController hero, DeadlockCameraRig rig, Camera cam, Vector3 from)
        {
            var cast = UnityEngine.Object.FindAnyObjectByType<BranchSkillCast>();
            var touch = UnityEngine.Object.FindAnyObjectByType<BranchTouchInputRouter>();
            hero.TeleportTo(from, Quaternion.Euler(0f, 180f, 0f));
            yield return 0.6f;
            touch.OnAbilityPressed(0);
            CheckTrue("skill 1 opens the map view", cast.Now == BranchSkillCast.View.Map);
            Vector3 one = from + new Vector3(8f, 0f, -14f), two = from + new Vector3(18f, 0f, -20f);
            cast.Mark(one);
            cast.Mark(two);
            cast.Mark(from + new Vector3(60f, 0f, 0f));
            Check("marks on the map", cast.MarkCount, 3f, 0f);
            cast.Mark(one);
            Check("a tap on a mark takes it away", cast.MarkCount, 2f, 0f);
            yield return 0.1f;
            ShootWithHud(cam, "42_map_view");
            CheckTrue("the smokes are cast", cast.Confirm() && cast.Now == BranchSkillCast.View.None);
            yield return 0.8f;
            Check("smokes before they land", BranchTacticalSmoke.ActiveSmokes.Count, 0f, 0f);
            yield return 0.6f;
            Check("smokes after they land", BranchTacticalSmoke.ActiveSmokes.Count, 2f, 0f);
            BranchTacticalSmoke.ClearAllSmokes();

            touch.OnAbilityPressed(2);
            yield return 0.6f;
            CheckTrue("the ultimate opens the far view", cast.Now == BranchSkillCast.View.Far);
            Check("the camera is out", rig.FarBlend, 1f, 0f);
            CheckTrue("the camera is far behind the hero", rig.ActualCameraDistance > 3.5f);
            Check("camera height over the feet in the far view", cam.transform.position.y - hero.transform.position.y, 2.6f, 1.4f);
            CheckTrue("the circle can be cast in the open", cast.CanCastHere);
            Shoot(cam, "43_far_view");
            ShootWithHud(cam, "43_far_view_hud");
            touch.OnFireButtonDown();
            touch.OnFireButtonUp();
            yield return 0.5f;
            Check("the camera stays out while it lands", rig.FarBlend, 1f, 0f);
            Check("the area skill landed", BranchTacticalSmoke.ActiveSmokes.Count, 1f, 0f);
            yield return 1f;
            Check("the camera is back", rig.FarBlend, 0f, 0f);
            BranchTacticalSmoke.ClearAllSmokes();
            yield return 0.3f;
        }

        /// <summary>What lies ahead of the player is up on the minimap, whichever way they look.</summary>
        private static IEnumerable<float> Minimap(DeadlockHeroController hero, DeadlockCameraRig rig, Camera cam, Vector3 from)
        {
            var hud = UnityEngine.Object.FindAnyObjectByType<BranchMobileHudOverlay>();
            hero.TeleportTo(from, Quaternion.identity);
            foreach (float yaw in new[] { 0f, 90f, 225f })
            {
                rig.SetYawPitch(yaw, 0f);
                yield return 0.2f;
                Quaternion look = Quaternion.Euler(0f, yaw, 0f);
                Vector2 ahead = hud.WorldToMinimapLocalPos(hero.transform.position + look * Vector3.forward * 12f);
                Vector2 right = hud.WorldToMinimapLocalPos(hero.transform.position + look * Vector3.right * 12f);
                CheckTrue($"minimap turned to {yaw:F0}: ahead is up", ahead.y > 20f && Mathf.Abs(ahead.x) < 0.5f);
                CheckTrue($"minimap turned to {yaw:F0}: right is right", right.x > 20f && Mathf.Abs(right.y) < 0.5f);
                ShootWithHud(cam, $"44_minimap_{yaw:F0}_hud");
            }
        }

        /// <summary>Walking into the other year starts the edge shiver once, and it ends by itself. Reduced motion keeps it off.</summary>
        private static IEnumerable<float> Crossing(DeadlockHeroController hero)
        {
            var seam = UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>();
            CheckTrue("the seam between the years is in the scene", seam != null && seam.shiver != null);
            var past = new Vector3(-5f, 0.05f, 0f);
            var now = new Vector3(2f, 0.05f, 0f);
            foreach (bool reduced in new[] { false, true })
            {
                BranchPlayerSettings.ReducedCameraMotion = reduced;
                hero.TeleportTo(past, Quaternion.identity);
                yield return 1.2f;
                Check("no shiver while standing in 1896", seam.shiver.weight, 0f, 0f);
                hero.TeleportTo(now, Quaternion.identity);
                float peak = 0f, end = Time.time + 1.2f;
                while (Time.time < end)
                {
                    yield return 0f;
                    peak = Mathf.Max(peak, seam.shiver.weight);
                }
                Check(reduced ? "reduced motion keeps the shiver off" : "crossing starts the shiver", peak, reduced ? 0f : 1f, reduced ? 0f : 0.1f);
                Check("the shiver ends by itself", seam.shiver.weight, 0f, 0.001f);
            }
            BranchPlayerSettings.ReducedCameraMotion = false;
        }

        /// <summary>Turns the hero in tight places, from both shoulders: the camera must never sit in or behind a wall.</summary>
        private static IEnumerable<float> Walls(DeadlockHeroController hero, DeadlockCameraRig rig, Camera cam)
        {
            int mask = DeadlockCameraRig.BuildCameraCollisionMask();
            foreach (bool right in new[] { true, false })
            {
                rig.SetShoulder(right, bypassCooldown: true);
                int bad = 0, seen = 0;
                foreach (var v in Views)
                {
                    hero.TeleportTo(v.at + Vector3.up * 0.05f, Quaternion.identity);
                    for (int yaw = 0; yaw < 360; yaw += 45)
                    {
                        rig.SetYawPitch(yaw, 4f);
                        yield return 0.5f;
                        seen++;
                        Vector3 eye = cam.transform.position;
                        if (Physics.CheckSphere(eye, 0.06f, mask, QueryTriggerInteraction.Ignore) ||
                            Physics.Linecast(hero.transform.position + Vector3.up * 1.0f, eye, mask, QueryTriggerInteraction.Ignore))
                        {
                            bad++;
                            Debug.Log($"[V10 CHECK] camera in a wall: {v.id}, yaw {yaw}, eye {eye}");
                        }
                    }
                }
                Check($"cameras in walls from the {(right ? "right" : "left")} shoulder, of {seen}", bad, 0f, 0f);
            }
            rig.SetShoulder(true, bypassCooldown: true);
            yield return 0.5f;
        }

        /// <summary>The light a hero gets where they stand: a real number, and never near black.</summary>
        private static void HeroIsLit(DeadlockHeroController hero, string id)
        {
            LightProbes.GetInterpolatedProbe(hero.transform.position + Vector3.up * 0.7f, null, out SphericalHarmonicsL2 sh);
            var from = new[] { Vector3.up, Vector3.left, Vector3.right, Vector3.forward, Vector3.back };
            var light = new Color[from.Length];
            sh.Evaluate(from, light);
            float least = float.MaxValue, most = 0f;
            foreach (Color c in light)
            {
                least = float.IsNaN(c.grayscale) ? float.NaN : Mathf.Min(least, c.grayscale);
                most = Mathf.Max(most, c.grayscale);
            }
            Debug.Log($"[V10 CHECK] hero light at {id}: {least:F2} to {most:F2}");
            CheckTrue($"hero is lit at {id}", least > 0.02f && most > 0.15f && most < 20f);
        }

        /// <summary>Takes the same picture with and without the visibility table. They must match, or something visible was left out.</summary>
        private static void NothingMissing(Camera cam, string id)
        {
            var table = UnityEngine.Object.FindAnyObjectByType<BranchVisibility>();
            Small(cam, table, true, false); // the first request after a jump may still hold old data
            Color32[] all = Small(cam, table, true, false), some = Small(cam, table, false, false), full = Small(cam, table, false, true);
            table.Redraw(cam.transform.position);
            // The lighter levels of far models may shade a little differently, but no hole may open.
            Check($"percent of {id} that the detail levels change", Different(full, some), 0f, 1.5f);
            Check($"parts missing from {id}, percent of the picture", Different(all, some), 0f, 0.2f);
            Check($"largest missing chunk in {id}, percent of one block", Chunk(all, some, Wide), 0f, 50f);
            Check($"largest chunk that the detail levels lose in {id}, percent of one block", Chunk(full, some, Wide), 0f, 50f);
        }

        private const int Wide = 480, High = 270;

        /// <summary>A small picture, on request with the parts that the table hides or with every model at full detail.</summary>
        private static Color32[] Small(Camera cam, BranchVisibility table, bool everything, bool fullDetail)
        {
            table.hideNothing = everything;
            table.fullDetail = fullDetail;
            table.Redraw(cam.transform.position);
            table.hideNothing = table.fullDetail = false;
            var small = RenderTexture.GetTemporary(Wide, High, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            RenderTexture before = cam.targetTexture;
            cam.targetTexture = small;
            RenderPipeline.SubmitRenderRequest(cam, new RenderPipeline.StandardRequest { destination = small });
            RenderTexture.active = small;
            var p = new Texture2D(Wide, High, TextureFormat.RGB24, false);
            p.ReadPixels(new Rect(0, 0, Wide, High), 0, 0);
            RenderTexture.active = null;
            cam.targetTexture = before;
            RenderTexture.ReleaseTemporary(small);
            Color32[] c = p.GetPixels32();
            UnityEngine.Object.Destroy(p);
            return c;
        }

        /// <summary>
        /// Walks through the map as a player can and looks every way from the near and the far camera.
        /// The game's picture must show every face that the complete map shows. The worst places are saved: complete left, game right.
        /// </summary>
        private static IEnumerable<float> Sweep(DeadlockHeroController hero, Camera cam)
        {
            var table = UnityEngine.Object.FindAnyObjectByType<BranchVisibility>();
            int walls = hero.GetEnvironmentMask(), solid = DeadlockCameraRig.BuildCameraCollisionMask();
            var random = new System.Random(7);
            var bad = new List<(float chunk, string where, Color32[] all, Color32[] some)>();
            var cells = new HashSet<int>();
            int seen = 0, broken = 0;
            cam.fieldOfView = 56f;
            var starts = new[] { new Vector3(-29.6f, 0f, 12.6f), new Vector3(-28.9f, 0f, -14.2f), new Vector3(-14.1f, 0f, -6.8f), new Vector3(-15.75f, 3.8f, 15.4f),
                new Vector3(-1f, 0f, 22.6f), new Vector3(7f, 0f, 2f), new Vector3(21.6f, 0f, -16f), new Vector3(21.6f, 0f, 11.6f) };
            foreach (Vector3 start in starts)
            {
                Vector3 feet = start;
                for (int step = 0; step < 10; step++)
                {
                    for (int turn = 0; turn < 6; turn++)
                    {
                        Quaternion look = Quaternion.Euler(random.Next(-22, 24), turn * 60 + random.Next(60), 0f);
                        float boom = turn % 3 == 2 ? 5.4f : 2.4f;
                        Vector3 neck = feet + Vector3.up * 1.4f, behind = look * new Vector3(0.45f, 0.1f, -boom);
                        float free = Physics.SphereCast(neck, 0.15f, behind.normalized, out RaycastHit wall, behind.magnitude, solid, QueryTriggerInteraction.Ignore) ? wall.distance : behind.magnitude;
                        Vector3 eye = neck + behind.normalized * free;
                        eye.y = Mathf.Clamp(eye.y, feet.y + 0.3f, feet.y + 3.9f);
                        cam.transform.SetPositionAndRotation(eye, look);
                        if (turn == 0)
                            Small(cam, table, true, true); // the first request after a jump may still hold old data
                        Color32[] all = Small(cam, table, true, true), some = Small(cam, table, false, false);
                        cells.Add(table.Cell);
                        seen++;
                        float chunk = Chunk(all, some, Wide, false);
                        if (chunk > 50f)
                            broken++;
                        if (chunk > 25f)
                            bad.Add((chunk, $"eye {eye}, turn {look.eulerAngles}", all, some));
                        if (bad.Count > 24)
                            bad = bad.OrderByDescending(b => b.chunk).Take(12).ToList();
                    }
                    yield return 0f;
                    for (int tries = 0; tries < 12; tries++)
                    {
                        Vector3 way = Quaternion.Euler(0f, random.Next(360), 0f) * Vector3.forward, chest = feet + Vector3.up;
                        float far = Physics.SphereCast(chest, 0.3f, way, out RaycastHit hit, 6f, walls, QueryTriggerInteraction.Ignore) ? hit.distance - 0.1f : 6f;
                        if (far < 1.5f || !Physics.Raycast(chest + way * far, Vector3.down, out RaycastHit floor, 2f, walls, QueryTriggerInteraction.Ignore))
                            continue;
                        feet = floor.point;
                        break;
                    }
                }
            }
            table.Redraw(cam.transform.position);
            bad = bad.OrderByDescending(b => b.chunk).Take(12).ToList();
            for (int i = 0; i < bad.Count; i++)
            {
                var pair = new Texture2D(Wide * 2, High, TextureFormat.RGB24, false);
                pair.SetPixels32(0, 0, Wide, High, bad[i].all);
                pair.SetPixels32(Wide, 0, Wide, High, bad[i].some);
                File.WriteAllBytes($"{Out}/50_sweep_{i:00}.jpg", pair.EncodeToJPG(92));
                UnityEngine.Object.Destroy(pair);
                Debug.Log($"[V10 SWEEP] {i:00}: {bad[i].chunk:F0}% of a block, {bad[i].where}");
            }
            Debug.Log($"[V10 SWEEP] {seen} views from {cells.Count} cells, {broken} with a face missing");
            Check("views of the walk with a face missing", broken, 0f, 0f);
        }

        /// <summary>A player sees a chunk vanish, not single pixels. Returns the worst block of 8 by 8 pixels, in percent that differs.</summary>
        private static float Chunk(Color32[] a, Color32[] b, int width, bool tell = true)
        {
            const int Side = 8;
            var off = new int[(width / Side + 1) * (a.Length / width / Side + 1)];
            int worst = 0;
            Vector2Int at = default;
            for (int i = 0; i < a.Length; i++)
                if (Differs(a[i], b[i]))
                {
                    int block = i / width / Side * (width / Side + 1) + i % width / Side;
                    if (++off[block] <= worst)
                        continue;
                    worst = off[block];
                    at = new Vector2Int(i % width, i / width);
                }
            if (worst > 0 && tell)
                Debug.Log($"[V10 CHECK] worst block has {worst} pixels off near x {at.x}, y {at.y} from the bottom left");
            return worst * 100f / (Side * Side);
        }

        private static bool Differs(Color32 a, Color32 b) => Mathf.Abs(a.r - b.r) + Mathf.Abs(a.g - b.g) + Mathf.Abs(a.b - b.b) > 36;

        /// <summary>Share of the pixels that clearly differ between two pictures, in percent.</summary>
        private static float Different(Color32[] a, Color32[] b)
        {
            int off = 0;
            for (int i = 0; i < a.Length; i++)
                if (Differs(a[i], b[i]))
                    off++;
            return off * 100f / a.Length;
        }

        private static void Shoot(Camera cam, string id)
        {
            NothingMissing(cam, id);
            long count = Triangles(cam);
            if (count > s_Heaviest.count)
                s_Heaviest = (id, count);
            Check($"thousand triangles in view, {id}", count / 1000f, 0f, 250f);
            var target = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            RenderTexture before = cam.targetTexture;
            cam.targetTexture = target;
            var request = new RenderPipeline.StandardRequest { destination = target };
            if (RenderPipeline.SupportsRenderRequest(cam, request))
                RenderPipeline.SubmitRenderRequest(cam, request);
            else
                cam.Render();
            RenderTexture.active = target;
            var picture = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
            picture.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
            picture.Apply();
            RenderTexture.active = null;
            cam.targetTexture = before;
            File.WriteAllBytes($"{Out}/{id}.jpg", picture.EncodeToJPG(90));
            UnityEngine.Object.Destroy(picture);
            UnityEngine.Object.Destroy(target);
            Debug.Log($"[V10 VIEW] {id}, {count} triangles in view, {Triangles(cam, true)} at full detail");
        }

        /// <summary>Triangles of every renderer the camera can see, at the detail level that the visibility table sets. Near models count in full.</summary>
        private static long Triangles(Camera cam, bool fullDetail = false)
        {
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(cam);
            long sum = 0;
            foreach (Renderer r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (r.name.EndsWith("_LOD1") || r.name.EndsWith("_LOD2") || !r.enabled || r.forceRenderingOff || !GeometryUtility.TestPlanesAABB(planes, r.bounds))
                    continue;
                Mesh mesh = r is SkinnedMeshRenderer skin ? skin.sharedMesh : r.TryGetComponent(out MeshFilter f) ? f.sharedMesh : null;
                if (mesh == null)
                    continue;
                int level = fullDetail ? 0 : r.forceMeshLod;
                for (int i = 0; i < mesh.subMeshCount; i++)
                    sum += (mesh.lodCount > 1 ? mesh.GetLod(i, Mathf.Max(level, 0)).indexCount : mesh.GetIndexCount(i)) / 3;
            }
            return sum;
        }

        /// <summary>Overlay HUDs are not in a camera picture, so they are hung in front of the camera for one frame.</summary>
        private static void ShootWithHud(Camera cam, string id)
        {
            var moved = new List<Canvas>();
            foreach (Canvas c in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsInactive.Exclude))
            {
                if (!c.isRootCanvas || c.renderMode != RenderMode.ScreenSpaceOverlay)
                    continue;
                c.renderMode = RenderMode.ScreenSpaceCamera;
                c.worldCamera = cam;
                c.planeDistance = 0.2f;
                moved.Add(c);
            }
            Canvas.ForceUpdateCanvases();
            Shoot(cam, id);
            foreach (Canvas c in moved)
                c.renderMode = RenderMode.ScreenSpaceOverlay;
        }
    }
}

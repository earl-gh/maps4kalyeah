using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Branch.Gameplay;
using Branch.Rendering;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Branch.Editor
{
    /// <summary>
    /// Assembles the Review 2 corner: painted art, approved collision, late light and a playable hero.
    /// Materials come from SourceArt/BRANCH_V10/corner/looks.json, the same file Blender reads.
    /// </summary>
    public static class BranchV10Corner
    {
        public const string Root = "Assets/_Project/Maps/BRANCH_V10";
        public const string ScenePath = Root + "/Scenes/Test_BRANCH_V10_Corner.unity";
        private const string LooksPath = "SourceArt/BRANCH_V10/corner/looks.json";
        private const string OldTextures = "Assets/_Project/Maps/BRANCH/Textures_V3/";
        private const string Hero = "C06_Paeng";
        private static readonly Vector3 FountainCentre = new Vector3(-26.2f, 0f, 16.6f);

        private const string LampsPath = "SourceArt/BRANCH_V10/corner/lamps.json";

        [Serializable] private class Looks { public Look[] looks; }
        [Serializable] private class StreetLamps { public StreetLamp[] lamps; }
        [Serializable] private class StreetLamp { public float[] at; public string tint; public float range, power; }

        [Serializable]
        private class Look
        {
            public string name, tex, tint;
            public float tile, rough, metal, bump, vary, glow;
            public bool cut; // leaves: the picture's alpha cuts the outline
        }

        [MenuItem("BRANCH/V10/Assemble corner test scene")]
        public static void Assemble()
        {
            UseProbeGroups();
            Dictionary<string, Material> materials = MakeMaterials();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            GameObject art = Place("SM_V10_Corner", materials, 1f);
            Place("SM_V10_Around", materials, 0.3f);
            GameObject solid = Place("SM_V10_NoAutoLOD_COL", materials, 0f);
            if (solid.GetComponentInChildren<MeshCollider>() == null)
                throw new InvalidOperationException("The approved collision mesh has no collider.");
            CheckPlace(art);
            Visibility();
            Lighting();
            Probes();
            Player();

            Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("[V10] Assembled " + ScenePath);
        }

        private static Dictionary<string, Material> MakeMaterials()
        {
            var made = new Dictionary<string, Material>();
            string folder = Root + "/Materials";
            Directory.CreateDirectory(folder);
            Shader lit = Shader.Find("BRANCH/Env/StylizedLit");
            Shader glow = Shader.Find("Universal Render Pipeline/Simple Lit");
            if (lit == null || glow == null)
                throw new InvalidOperationException("Phone shader not found.");

            foreach (Look k in JsonUtility.FromJson<Looks>(File.ReadAllText(LooksPath)).looks)
            {
                ColorUtility.TryParseHtmlString("#" + k.tint, out Color tint);
                if (k.name == "rift")
                {
                    // The living crack light of the V9 bridge keeps its own shader. It is lit from within, so it is never baked dark.
                    Shader crack = Shader.Find("BRANCH/Env/BridgeRiftSealV7");
                    if (crack == null)
                        throw new InvalidOperationException("Bridge crack shader not found.");
                    var light = new Material(crack) { name = "M_rift" };
                    AssetDatabase.DeleteAsset(folder + "/M_rift.mat");
                    AssetDatabase.CreateAsset(light, folder + "/M_rift.mat");
                    made[k.name] = light;
                    continue;
                }
                if (k.name == "abyss")
                {
                    // The rift inside the cracks: a bright thick liquid. Over full brightness, so it blooms and keeps its colour.
                    Shader rift = Shader.Find("BRANCH/Env/RiftVoid");
                    if (rift == null)
                        throw new InvalidOperationException("Rift void shader not found.");
                    var deep = new Material(rift) { name = "M_abyss" };
                    deep.SetTexture("_BaseMap", Need<Texture2D>($"{Root}/Textures/T_V10_{k.tex}_BC.png"));
                    deep.SetFloat("_Glow", 1.7f);
                    AssetDatabase.DeleteAsset(folder + "/M_abyss.mat");
                    AssetDatabase.CreateAsset(deep, folder + "/M_abyss.mat");
                    made[k.name] = deep;
                    continue;
                }
                if (k.name == "aura")
                {
                    // Light that climbs out of the cracks of the bridge and fades.
                    Shader rise = Shader.Find("BRANCH/Env/RiftGlow");
                    if (rise == null)
                        throw new InvalidOperationException("Rift glow shader not found.");
                    var air = new Material(rise) { name = "M_aura" };
                    air.SetTexture("_BaseMap", Need<Texture2D>($"{Root}/Textures/T_V10_{k.tex}_BC.png"));
                    AssetDatabase.DeleteAsset(folder + "/M_aura.mat");
                    AssetDatabase.CreateAsset(air, folder + "/M_aura.mat");
                    made[k.name] = air;
                    continue;
                }
                var m = new Material(k.glow > 0f ? glow : lit) { name = "M_" + k.name };
                m.SetColor("_BaseColor", tint);
                if (!string.IsNullOrEmpty(k.tex))
                {
                    var colour = Need<Texture2D>($"{Root}/Textures/T_V10_{k.tex}_BC.png");
                    var normal = Need<Texture2D>($"{Root}/Textures/T_V10_{k.tex}_N.png");
                    m.SetTexture("_BaseMap", colour);
                    m.SetTexture("_BumpMap", normal);
                    m.SetFloat("_BumpScale", k.bump);
                    m.EnableKeyword("_NORMALMAP");
                    if (k.glow > 0f)
                    {
                        m.SetTexture("_EmissionMap", colour);
                    }
                    else
                    {
                        m.SetTexture("_ORMMap", Need<Texture2D>($"{Root}/Textures/T_V10_{k.tex}_ORM.png"));
                        m.SetFloat("_UseOrmMap", 1f);
                        m.EnableKeyword("_ORMMAP");
                    }
                }
                if (k.glow > 0f)
                {
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", tint.linear * (k.glow * Lit(k.name)));
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
                    m.SetFloat("_Smoothness", 1f - k.rough);
                }
                else
                {
                    m.SetFloat("_UseNormalMap", string.IsNullOrEmpty(k.tex) ? 0f : 1f);
                    m.SetFloat("_Smoothness", 1f - k.rough);
                    m.SetFloat("_Metallic", k.metal);
                    m.SetFloat("_DielectricMinRoughness", Mathf.Clamp(k.rough - 0.2f, 0.08f, 0.96f)); // leaves room for painted shine
                    m.SetFloat("_UseSmartPaint", 1f);
                    m.EnableKeyword("_SMART_PAINT");
                    m.SetFloat("_SpecIntensity", 0.35f);
                    m.SetFloat("_EnvSpecIntensity", 0.5f);
                    m.SetColor("_ShadowFloorColor", new Color(0.56f, 0.55f, 0.62f)); // the stock blue floor turns yellow lime wash teal
                    m.SetFloat("_ShadowFloorStrength", 0.32f);
                    if (k.cut)
                    {
                        m.SetFloat("_AlphaClip", 1f);
                        m.SetFloat("_AlphaToMask", 1f); // leaf edges blend instead of stepping
                        m.SetFloat("_Cutoff", 0.42f);
                        m.EnableKeyword("_ALPHATEST_ON");
                        m.renderQueue = (int)RenderQueue.AlphaTest;
                    }
                }
                string path = $"{folder}/{m.name.Replace('@', '_')}.mat";
                AssetDatabase.DeleteAsset(path);
                AssetDatabase.CreateAsset(m, path);
                made[k.name] = m;
            }
            return made;
        }

        /// <summary>Only real light sources pass the bloom threshold: rift seams, lanterns and tubes.</summary>
        private static float Lit(string name) => name == "spark" || name == "sparkv" ? 2.4f : name == "lampglow" ? 2.0f : name == "tubeglow" ? 1.6f : 1f;

        private static T Need<T>(string path) where T : UnityEngine.Object
        {
            T asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset == null)
                throw new FileNotFoundException("Missing asset", path);
            return asset;
        }

        /// <summary>Far scenery and pure light: outside the baked light.</summary>
        public static bool Scenery(string n) =>
            n.StartsWith("GB_far") || n.StartsWith("V10_vista") || n.EndsWith("__spark") || n.EndsWith("__sparkv") || n.EndsWith("__aura") || n.EndsWith("__abyss");

        /// <summary>
        /// Small carved faces get less than one lightmap pixel each and look chipped. The fountain and balusters read probes instead.
        /// The plaster between the arcade stones reads them too: its own lightmap came out dark beside the bright stone.
        /// </summary>
        private static bool Carved(string n) =>
            n.StartsWith("V10_fountain") || n.StartsWith("V10_azotea__stone") || n.StartsWith("V10_azotea__plaster") || n.StartsWith("V10_jeepney")
            || n.EndsWith("__foliage") || n.StartsWith("V10_tranvia") || n.StartsWith("V10_flower_stall") || n.StartsWith("V10_cart") || n.StartsWith("V10_planter") || n.StartsWith("V10_pole")
            || (n.StartsWith("V10_rift_plate") && !n.EndsWith("__silver") && !n.EndsWith("__adobe") && !n.EndsWith("__rock"));

        /// <summary>Whether a model takes its light from the light map. The import needs to know: only then must the lighter levels follow it.</summary>
        public static bool Lightmapped(string model) => !Scenery(model) && !Carved(model);

        private static GameObject Place(string model, Dictionary<string, Material> materials, float lightmapScale)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(Need<GameObject>($"{Root}/Models/{model}.fbx"));
            go.name = model;
            foreach (MeshRenderer r in go.GetComponentsInChildren<MeshRenderer>())
            {
                r.sharedMaterials = r.sharedMaterials.Select(m => Match(m, materials, r.name)).ToArray();
                bool far = Scenery(r.name);
                GameObjectUtility.SetStaticEditorFlags(r.gameObject, far
                    ? (StaticEditorFlags)0
                    : StaticEditorFlags.ContributeGI);
                // The first finished area keeps sharp baked shadows. Streets further off and the church get coarser ones, to save memory.
                Vector3 c = r.bounds.center;
                bool near = c.x < -4f && c.z > -22f && c.z < 29f;
                r.scaleInLightmap = lightmapScale * (near ? 1f : 0.4f);
                r.receiveGI = Carved(r.name) ? ReceiveGI.LightProbes : ReceiveGI.Lightmaps;
                bool lamp = r.name.StartsWith("V10_lamp") || r.name.EndsWith("__tubeglow"); // a lantern must not shade its own light
                r.shadowCastingMode = far || lamp ? ShadowCastingMode.Off : ShadowCastingMode.On;
            }
            return go;
        }

        /// <summary>Hands every renderer to the table that says what can be seen from where.</summary>
        private static void Visibility()
        {
            var v = new GameObject("Visibility").AddComponent<BranchVisibility>();
            v.table = Need<TextAsset>(Root + "/V10_Visibility.json");
            var byName = new Dictionary<string, Renderer>();
            foreach (MeshRenderer r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude))
                byName[r.name] = r;
            string[] names = JsonUtility.FromJson<BranchVisibility.Table>(v.table.text).names;
            string[] lost = names.Where(n => !byName.ContainsKey(n)).ToArray();
            if (lost.Length > 0)
                throw new InvalidOperationException($"{lost.Length} renderers of the visibility table are not in the scene, first {lost[0]}. Export again.");
            v.renderers = names.Select(n => byName[n]).ToArray();
            int light = v.renderers.Count(r => r.GetComponent<MeshFilter>().sharedMesh.lodCount > 1);
            Debug.Log($"[V10] {light} of {v.renderers.Length} models have lighter detail levels");
            if (light < v.renderers.Length / 4)
                throw new InvalidOperationException("The import lost the detail levels.");
        }

        private static Material Match(Material from, Dictionary<string, Material> materials, string owner)
        {
            string key = from != null && from.name.StartsWith("M_") ? from.name.Substring(2) : string.Empty;
            if (materials.TryGetValue(key, out Material found))
                return found;
            throw new InvalidOperationException($"{owner} uses '{key}', which looks.json does not list.");
        }

        /// <summary>Stops a mirrored or turned import: the fountain must stand where the layout spec puts it.</summary>
        private static void CheckPlace(GameObject art)
        {
            Renderer stone = art.GetComponentsInChildren<MeshRenderer>().First(r => r.name == "V10_fountain__marble");
            Vector3 miss = stone.bounds.center - FountainCentre;
            miss.y = 0f;
            if (miss.magnitude > 0.3f || stone.bounds.min.y < -0.1f || stone.bounds.size.y < 3.5f)
                throw new InvalidOperationException($"Fountain is at {stone.bounds}, not at {FountainCentre}.");
        }

        private static void Lighting()
        {
            var sunGo = new GameObject("Sun_LateAfternoon");
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1.00f, 0.88f, 0.70f);
            sun.intensity = 2.2f;
            sun.shadowAngle = 3f; // the soft edge is wider than a lightmap pixel, so no steps show
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 1f;
            sun.lightmapBakeType = LightmapBakeType.Mixed;
            sunGo.transform.rotation = Quaternion.LookRotation(new Vector3(0.402f, -0.695f, 0.596f)); // same sun as the Blender views
            RenderSettings.sun = sun;

            // Baked only, so they cost nothing on the phone: the print shop and the street lanterns.
            Lamp(new Vector3(-14.95f, 2.25f, -2.45f), 4.5f, 2.4f);
            Lamp(new Vector3(-14.75f, 2.75f, -4.0f), 4f, 1.0f);
            Lamp(new Vector3(-27.4f, 2.75f, 0.4f), 4f, 1.0f);
            Lamp(new Vector3(-30.2f, 2.75f, 6.0f), 4f, 1.0f);
            Lamp(new Vector3(-19.5f, 2.75f, 20.6f), 4f, 1.0f);
            // Where a fight or a plant is likely, the eye should find the spot: A Hell, the passage, the default plant.
            Lamp(new Vector3(-13.6f, 2.8f, 3.0f), 5f, 1.3f);
            Lamp(new Vector3(-18.0f, 2.5f, 15.4f), 5f, 1.3f);
            Lamp(new Vector3(-22.2f, 3.4f, 17.0f), 5f, 1.2f);
            foreach (StreetLamp l in JsonUtility.FromJson<StreetLamps>(File.ReadAllText(LampsPath)).lamps)
            {
                ColorUtility.TryParseHtmlString("#" + l.tint, out Color c);
                Lamp(new Vector3(l.at[0], l.at[1], l.at[2]), l.range, l.power).color = c;
            }

            var sky = new Material(Shader.Find("BRANCH/Env/DuskSkybox")) { name = "M_V10_Sky" };
            sky.SetTexture("_MainTex", Need<Texture2D>(Root + "/Textures/T_V10_Sky.png"));
            sky.EnableKeyword("_USE_PANORAMA");
            sky.SetColor("_Tint", Color.white);
            sky.SetFloat("_Exposure", 1f);
            sky.SetFloat("_CloudDriftOpacity", 0f); // the clouds are painted
            sky.SetVector("_SunDirection", -sunGo.transform.forward);
            AssetDatabase.DeleteAsset(Root + "/Materials/M_V10_Sky.mat");
            AssetDatabase.CreateAsset(sky, Root + "/Materials/M_V10_Sky.mat");
            RenderSettings.skybox = sky;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            // Bright enough that a narrow street, which sees little sky, still reads. Slightly violet above, warm below.
            RenderSettings.ambientSkyColor = new Color(0.96f, 1.02f, 1.36f);
            RenderSettings.ambientEquatorColor = new Color(1.06f, 1.00f, 1.10f);
            RenderSettings.ambientGroundColor = new Color(0.92f, 0.80f, 0.74f);
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
            RenderSettings.customReflectionTexture = Need<Cubemap>(OldTextures + "T_Cubemap_ManilaSunset_HDR.exr");

            var volume = new GameObject("Volume").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = Grade();

            var seam = new GameObject("TimeSeam_1896_2026").AddComponent<BranchTimeSeam>();
            var shiver = new GameObject("Volume_Crossing").AddComponent<Volume>();
            shiver.transform.SetParent(seam.transform, false);
            shiver.isGlobal = true;
            shiver.priority = 10f;
            shiver.weight = 0f;
            shiver.sharedProfile = Shiver();
            seam.shiver = shiver;
            var past = new GameObject("Volume_1896").AddComponent<Volume>();
            past.transform.SetParent(seam.transform, false);
            past.isGlobal = true;
            past.priority = 5f;
            past.weight = 0f;
            past.sharedProfile = Past();
            seam.past = past;
            seam.Apply();
        }

        /// <summary>1896 on the lens: a slight warm vignette, nothing else. The picture stays sharp and clear.</summary>
        private static VolumeProfile Past()
        {
            string path = Root + "/Materials/V10_Past.asset";
            AssetDatabase.DeleteAsset(path);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);
            var lens = profile.Add<Vignette>();
            lens.color.Override(new Color(0.16f, 0.07f, 0.02f));
            lens.intensity.Override(0.24f);
            lens.smoothness.Override(0.55f);
            foreach (VolumeComponent c in profile.components)
                AssetDatabase.AddObjectToAsset(c, profile);
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        /// <summary>Crossing the years: colour splits a little at the screen edges and the light lifts by a breath.</summary>
        private static VolumeProfile Shiver()
        {
            string path = Root + "/Materials/V10_Crossing.asset";
            AssetDatabase.DeleteAsset(path);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);
            profile.Add<ChromaticAberration>().intensity.Override(0.09f);
            profile.Add<ColorAdjustments>().postExposure.Override(0.06f);
            foreach (VolumeComponent c in profile.components)
                AssetDatabase.AddObjectToAsset(c, profile);
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        /// <summary>A clean, even grade: walls stay close in value, darks stay open, and only light sources bloom.</summary>
        private static VolumeProfile Grade()
        {
            string path = Root + "/Materials/V10_Grade.asset";
            AssetDatabase.DeleteAsset(path);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);
            var tone = profile.Add<Tonemapping>();
            tone.mode.Override(TonemappingMode.Neutral);
            var colour = profile.Add<ColorAdjustments>();
            colour.contrast.Override(6f);
            colour.saturation.Override(10f);
            var bloom = profile.Add<Bloom>();
            bloom.threshold.Override(1.2f);
            bloom.intensity.Override(0.30f);
            bloom.scatter.Override(0.55f);
            bloom.maxIterations.Override(2);
            foreach (VolumeComponent c in profile.components)
                AssetDatabase.AddObjectToAsset(c, profile);
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        private static Light Lamp(Vector3 at, float range, float intensity)
        {
            var lamp = new GameObject("Lamp_Baked").AddComponent<Light>();
            lamp.transform.position = at;
            lamp.type = LightType.Point;
            lamp.color = new Color(1f, 0.70f, 0.40f);
            lamp.range = range;
            lamp.intensity = intensity;
            lamp.shadows = LightShadows.Soft;
            lamp.lightmapBakeType = LightmapBakeType.Baked;
            return lamp;
        }

        /// <summary>
        /// The Medium and High tiers expect an Adaptive Probe Volume. This small scene has none, so anything
        /// without a lightmap would read empty data. Classic probe groups give the hero real light instead.
        /// </summary>
        private static void UseProbeGroups()
        {
            foreach (string tier in new[] { "High", "Med", "Low" })
            {
                var asset = new SerializedObject(Need<RenderPipelineAsset>($"Assets/_Project/Settings/URP_Android_{tier}.asset"));
                asset.FindProperty("m_LightProbeSystem").intValue = 0;
                asset.FindProperty("m_MainLightShadowsSupported").boolValue = false; // every map shadow is baked, so all phones see the same fight
                asset.ApplyModifiedPropertiesWithoutUndo();
            }
            AssetDatabase.SaveAssets();
        }

        private static void Probes()
        {
            Physics.SyncTransforms();
            var spots = new List<Vector3>();
            for (float x = -42f; x <= 42f; x += 3f)
                for (float z = -42f; z <= 48f; z += 3f)
                    foreach (float y in new[] { 0.3f, 1.6f, 4.6f, 8f })
                    {
                        var at = new Vector3(x, y, z);
                        if (!Physics.CheckSphere(at, 0.25f) && !InsideSolid(at))
                            spots.Add(at);
                    }
            new GameObject("Light Probes").AddComponent<LightProbeGroup>().probePositions = spots.ToArray();
            Debug.Log($"[V10] {spots.Count} light probes");
        }

        /// <summary>From inside a closed shape the nearest face above shows only its back.</summary>
        private static bool InsideSolid(Vector3 at)
        {
            bool before = Physics.queriesHitBackfaces;
            Physics.queriesHitBackfaces = false;
            float front = Physics.Raycast(at, Vector3.up, out RaycastHit a, 60f) ? a.distance : 100f;
            Physics.queriesHitBackfaces = true;
            float any = Physics.Raycast(at, Vector3.up, out RaycastHit b, 60f) ? b.distance : 100f;
            Physics.queriesHitBackfaces = before;
            return any < front - 0.01f;
        }

        private static void Player()
        {
            var camGo = new GameObject("Main Camera") { tag = "MainCamera" };
            var cam = camGo.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.Skybox;
            camGo.AddComponent<AudioListener>();
            camGo.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = true;
            camGo.AddComponent<CinemachineBrain>();
            var cmGo = new GameObject("CM_V10");
            var cm = cmGo.AddComponent<CinemachineCamera>();
            var follow = cmGo.AddComponent<CinemachineThirdPersonFollow>();

            int layer = LayerMask.NameToLayer("Player");
            var player = new GameObject("Player_Hero_V10") { tag = "Player" };
            if (layer >= 0)
                player.layer = layer;
            Vector3 spawn = new Vector3(-14.1f, 0.05f, -17.5f); // mouth of A Short, looking at the Imprenta sign
            player.transform.position = spawn;
            var body = player.AddComponent<CharacterController>();
            body.height = 1.30f;
            body.radius = 0.30f;
            body.center = new Vector3(0f, 0.65f, 0f);
            body.stepOffset = 0.32f;
            body.slopeLimit = 46f;
            body.skinWidth = 0.03f;
            body.minMoveDistance = 0f;

            var rig = player.AddComponent<DeadlockCameraRig>();
            rig.cinemachineCamera = cm;
            rig.thirdPersonFollow = follow;
            var hero = player.AddComponent<DeadlockHeroController>();
            hero.cameraRig = rig;
            hero.signatureAbilityEnabled = true; // skill 2 is the dash here, so its camera can be felt
            hero.signatureCooldown = 3f; // short, for testing

            var visual = new GameObject("VisualRoot").transform;
            visual.SetParent(player.transform, false);
            hero.visualRoot = visual;
            var model = (GameObject)PrefabUtility.InstantiatePrefab(Need<GameObject>($"Assets/_Project/Characters/Models/{Hero}.fbx"), visual);
            // The importer hides the bones to save time. The body script needs them, and there is only one hero here.
            PrefabUtility.UnpackPrefabInstance(model, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            Animator bones = model.GetComponentInChildren<Animator>();
            AnimatorUtility.DeoptimizeTransformHierarchy(bones.gameObject);
            foreach (string bone in new[] { "pelvis", "spine_03", "head", "thigh_l", "calf_r", "foot_l", "hand_r" })
                if (BranchHeroBody.Find(bones.transform, bone) == null)
                    throw new InvalidOperationException($"The hero has no bone {bone} to move.");
            foreach (Transform t in model.GetComponentsInChildren<Transform>(true))
                t.gameObject.layer = Mathf.Max(0, layer);
            var look = new Material(Need<Material>($"Assets/_Project/Characters/Materials/M_{Hero}_LocalFade.mat")) { name = $"M_V10_{Hero}" };
            look.EnableKeyword("_GRADIENT_LAMBERT");
            look.SetFloat("_UseGradientLambert", 1f);
            AssetDatabase.DeleteAsset($"{Root}/Materials/{look.name}.mat");
            AssetDatabase.CreateAsset(look, $"{Root}/Materials/{look.name}.mat");
            foreach (Renderer r in model.GetComponentsInChildren<Renderer>(true))
                r.sharedMaterials = r.sharedMaterials.Select(_ => look).ToArray();
            var fade = model.GetComponent<RendererUserValueAuthoring>();
            if (fade == null)
                fade = model.AddComponent<RendererUserValueAuthoring>();
            fade.SetHeroState(HeroTeamRimPreset.LocalWarm);
            var animator = model.GetComponentInChildren<Animator>();
            if (animator != null)
                animator.runtimeAnimatorController = Need<RuntimeAnimatorController>($"Assets/_Project/Characters/Animators/AOC_{Hero}.overrideController");
            hero.heroVisualInstances = new[] { model };
            var moves = player.AddComponent<BranchHeroBody>();
            moves.hero = hero;
            moves.rig = rig;
            rig.heroRsuvAuthoring = fade;
            rig.ConfigureCinemachine();

            var weapon = player.AddComponent<BranchWeaponConvergence>();
            weapon.heroController = hero;
            weapon.cameraRig = rig;
            var flash = player.AddComponent<BranchFlashEvaluator>();
            flash.heroController = hero;
            flash.cameraRig = rig;
            var touch = player.AddComponent<BranchTouchInputRouter>();
            touch.cameraRig = rig;
            touch.heroController = hero;
            touch.weaponConvergence = weapon;
            touch.flashEvaluator = flash;

            var systems = new GameObject("Branch_GameSystems");
            var air = systems.AddComponent<BranchSceneBootstrap>();
            air.fogHorizonColor = new Color(0.93f, 0.84f, 0.78f);
            air.fogZenithColor = new Color(0.62f, 0.68f, 0.85f);
            air.fogMieIntensity = 0.16f;
            air.macroWashMap = Need<Texture2D>(OldTextures + "T_BRANCH_MacroPainterlyWash_V4.png");
            var spawnPoint = new GameObject("Spawn_Test").transform;
            spawnPoint.position = spawn;
            var rounds = systems.AddComponent<BranchRoundManager>();
            rounds.attackerSpawns = new[] { spawnPoint };
            rounds.defenderSpawns = new[] { spawnPoint };
            rounds.localHero = hero;
            rounds.localWeapon = weapon;
            rounds.buyPhaseDuration = 3f; // a short freeze, then free walking
            rounds.liveRoundDuration = 600f;
            var hud = systems.AddComponent<BranchMobileHudOverlay>();
            hud.hudAtlasTexture = Need<Texture2D>("Assets/_Project/UI/Textures/T_UI_BRANCH_MobileHUD_Atlas.png");
            hud.minimapTexture = Need<Texture2D>(Root + "/UI/T_V10_Radar.png");
            hud.hudFont = Need<Font>("Assets/_Project/UI/Fonts/Inter-SemiBold.ttf");
            systems.AddComponent<BranchSettingsPanel>().font = hud.hudFont;
            var cast = systems.AddComponent<BranchSkillCast>();
            cast.hero = hero;
            cast.rig = rig;
            cast.font = hud.hudFont;
            cast.mapTexture = hud.minimapTexture;
            touch.skillCast = cast;
        }

        [MenuItem("BRANCH/V10/Bake corner light")]
        public static void Bake()
        {
            var s = new LightingSettings
            {
                name = "V10_Corner",
                lightmapper = LightingSettings.Lightmapper.ProgressiveCPU,
                bakedGI = true,
                realtimeGI = false,
                mixedBakeMode = MixedLightingMode.Shadowmask,
                directionalityMode = LightmapsMode.NonDirectional,
                lightmapResolution = 16f,
                lightmapMaxSize = 2048,
                lightmapPadding = 3,
                directSampleCount = 64,
                indirectSampleCount = 160,
                environmentSampleCount = 128,
                maxBounces = 3,
                albedoBoost = 1.4f,
                indirectScale = 1.6f,
                ao = true,
                aoMaxDistance = 1.2f,
                aoExponentIndirect = 1.4f,
                filteringMode = LightingSettings.FilterMode.Auto,
                lightmapCompression = LightmapCompression.NormalQuality
            };
            bool quick = !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("V10_QUICK"));
            if (quick) // a rougher light for trying the map sooner; the review and the final builds never use it
            {
                s.lightmapResolution = 8f;
                s.indirectSampleCount = 64;
                s.environmentSampleCount = 64;
                s.maxBounces = 2;
            }
            Lightmapping.lightingSettings = s;
            var clock = System.Diagnostics.Stopwatch.StartNew();
            if (!Lightmapping.Bake())
                throw new InvalidOperationException("The light bake failed.");
            if (LightmapSettings.lightmaps.Length == 0) // Unity calls this a success
                throw new InvalidOperationException("The light bake made no light maps.");
            CaptureReflections();
            HealProbes();
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());
            int dark = 0;
            foreach (MeshRenderer m in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude))
                if (GameObjectUtility.AreStaticEditorFlagsSet(m.gameObject, StaticEditorFlags.ContributeGI) && m.receiveGI == ReceiveGI.Lightmaps && (m.lightmapIndex < 0 || m.lightmapIndex > 65000))
                {
                    dark++;
                    Debug.Log($"[V10] no lightmap for {m.name}, {m.bounds.size.x:F0} x {m.bounds.size.z:F0} m");
                    m.receiveGI = ReceiveGI.LightProbes; // still lit like its neighbours
                }
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());
            Debug.Log($"[V10] {dark} static renderers without a lightmap, lit by probes");
            Debug.Log($"[V10] Baked {LightmapSettings.lightmaps.Length} lightmaps in {clock.Elapsed.TotalSeconds:F0} s{(quick ? ", quick light" : "")}");
        }

        /// <summary>Average light of a probe, or not a number when any part of it is broken.</summary>
        private static float Level(SphericalHarmonicsL2 p)
        {
            for (int c = 0; c < 3; c++)
                for (int k = 0; k < 9; k++)
                    if (float.IsNaN(p[c, k]) || Mathf.Abs(p[c, k]) > 100f)
                        return float.NaN;
            return p[0, 0] + p[1, 0] + p[2, 0];
        }

        /// <summary>A probe caught inside a wall is black or not a number, and turns a hero into a shadow. It takes the light of its nearest good neighbours.</summary>
        private static void HealProbes()
        {
            LightProbes probes = LightmapSettings.lightProbes;
            if (probes == null || probes.count == 0)
                throw new InvalidOperationException("No light probes were baked.");
            Vector3[] at = probes.positions;
            SphericalHarmonicsL2[] sh = probes.bakedProbes;
            float[] level = sh.Select(Level).ToArray();
            float[] real = level.Where(v => !float.IsNaN(v) && !float.IsInfinity(v)).OrderBy(v => v).ToArray();
            float floor = real[real.Length / 2] * 0.3f;
            int[] good = Enumerable.Range(0, sh.Length).Where(i => level[i] >= floor && !float.IsInfinity(level[i])).ToArray();
            int healed = 0;
            for (int i = 0; i < sh.Length; i++)
            {
                if (level[i] >= floor && !float.IsInfinity(level[i]))
                    continue;
                var sum = new SphericalHarmonicsL2();
                foreach (int k in good.OrderBy(g => (at[g] - at[i]).sqrMagnitude).Take(4))
                    sum += sh[k] * 0.25f;
                sh[i] = sum;
                healed++;
            }
            probes.bakedProbes = sh;
            EditorUtility.SetDirty(probes);
            AssetDatabase.SaveAssets();
            Debug.Log($"[V10] {healed} of {sh.Length} light probes were dark and took their neighbours' light");
        }

        /// <summary>Highlights come from a picture of this very plaza, so stone and metal reflect their own street.</summary>
        private static void CaptureReflections()
        {
            var probe = new GameObject("Reflections_Plaza").AddComponent<ReflectionProbe>();
            probe.transform.position = new Vector3(-24.5f, 2.2f, 11.0f);
            probe.mode = ReflectionProbeMode.Baked;
            probe.resolution = 128;
            probe.size = new Vector3(60f, 20f, 60f);
            string path = Root + "/Scenes/V10_Reflections.exr";
            if (Lightmapping.BakeReflectionProbe(probe, path) && AssetDatabase.LoadAssetAtPath<Cubemap>(path) is Cubemap cube)
                RenderSettings.customReflectionTexture = cube;
            else
                Debug.Log("[V10] Reflection capture failed; the painted sky is used instead.");
        }

        // Command line entry points -------------------------------------------------

        public static void AssembleAndBake()
        {
            Assemble();
            Bake();
        }

        public static void BuildAndroid() => Build(BuildTarget.Android, "Builds/Android/BRANCH_V10_Corner.apk");

        public static void BuildWeb()
        {
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
            PlayerSettings.WebGL.decompressionFallback = true; // plays from any plain file host
            PlayerSettings.WebGL.dataCaching = false;
            PlayerSettings.WebGL.initialMemorySize = 256; // MB. Growing it later copies everything and stops the game for a moment
            UseFastCodeOnWeb();
            UseMediumOnWeb();
            DrawFullSizeOnWeb();
            Build(BuildTarget.WebGL, "Builds/Web");
        }

        /// <summary>
        /// Unity keeps this setting in Library, so a fresh machine falls back to "Shorter Build Time": quick to build and slow to play.
        /// The class comes with the web module, which the other jobs do not have, so it is looked up by name.
        /// </summary>
        private static void UseFastCodeOnWeb()
        {
            Type settings = AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType("UnityEditor.WebGL.UserBuildSettings")).FirstOrDefault(t => t != null);
            var speed = settings?.GetProperty("codeOptimization");
            if (speed == null)
                throw new InvalidOperationException("The web module has no code optimization setting, so the page would be slow.");
            object before = speed.GetValue(null);
            speed.SetValue(null, Enum.Parse(speed.PropertyType, "RuntimeSpeed")); // not LTO: its last step fails on the build machine
            Debug.Log($"[V10] Web code: {before} -> {speed.GetValue(null)}");
        }

        /// <summary>A computer screen has far larger pixels than a phone, so the web page draws every one of them.</summary>
        private static void DrawFullSizeOnWeb()
        {
            var tier = new SerializedObject(Need<RenderPipelineAsset>("Assets/_Project/Settings/URP_Android_Med.asset"));
            tier.FindProperty("m_RenderScale").floatValue = 1f;
            tier.FindProperty("m_UpscalingFilter").intValue = 0;
            tier.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        /// <summary>The web page shows the same Medium tier as the phone build, so both can be judged alike.</summary>
        private static void UseMediumOnWeb()
        {
            var settings = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset")[0]);
            SerializedProperty tiers = settings.FindProperty("m_PerPlatformDefaultQuality");
            for (int i = 0; i < tiers.arraySize; i++)
            {
                SerializedProperty tier = tiers.GetArrayElementAtIndex(i);
                if (tier.FindPropertyRelative("first").stringValue == "WebGL")
                    tier.FindPropertyRelative("second").intValue = 1;
            }
            settings.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void Build(BuildTarget target, string output)
        {
            PlayerSettings.productName = "BRANCH V10 corner";
            PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Android, "com.maps4kalyeah.branchv10corner");
            UseProbeGroups();
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { ScenePath },
                target = target,
                locationPathName = output,
                options = BuildOptions.CompressWithLz4HC
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException($"{target} build failed with {report.summary.totalErrors} errors.");
            Debug.Log($"[V10] Built {target}: {report.summary.totalSize / 1e6:F1} MB");
            var sizes = report.packedAssets.SelectMany(p => p.contents).ToArray(); // shows what makes a build big
            foreach (var kind in sizes.GroupBy(a => a.type.Name).OrderByDescending(g => g.Sum(a => (long)a.packedSize)).Take(6))
                Debug.Log($"[V10] {kind.Sum(a => (long)a.packedSize) / 1e6:F1} MB of {kind.Key} before compression");
            foreach (var file in sizes.GroupBy(a => a.sourceAssetPath).OrderByDescending(g => g.Sum(a => (long)a.packedSize)).Take(12))
                Debug.Log($"[V10] {file.Sum(a => (long)a.packedSize) / 1e6:F1} MB from {file.Key}");
            foreach (BuildStep step in report.steps.OrderByDescending(t => t.duration).Take(12)) // shows what makes a build slow
                Debug.Log($"[V10] {step.duration.TotalSeconds:F0} s in {step.name}");
        }
    }
}

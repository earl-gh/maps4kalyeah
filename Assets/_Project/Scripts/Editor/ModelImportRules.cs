using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Branch.Editor
{
    /// <summary>
    /// Enforces BRANCH V2 Unity 6.5 (6000.5.8f1) Contract A model & animation import rules:
    /// - Static Maps/ & Props/: Hybrid Mesh LOD (generateMeshLods = true, maximumMeshLod = 2;
    ///   opt-out via _NoAutoLOD/_ManualLOD, Decals, Foliage leaf cards), preserve Blender UV1 lightmap or
    ///   generate if missing, strip renderers on UCX_* (convex) & *_COL (non-convex), bakeAxisConversion = true,
    ///   Read/Write OFF, and globalIlluminationMeshLod = 0 on focal kits so beveled lightmaps stay crisp!
    /// - Characters/Models/: Generic rig (CreateFromThisModel per hero), manual _LOD0..2 LODGroup,
    ///   optimizeGameObjects = true w/ 4 exact UE5 socket paths (pelvis, head, hand_l, hand_r).
    /// - Characters/Animations/: Generic rig (CreateFromThisModel) + preserveHierarchy = true, Optimal compression.
    /// </summary>
    public sealed class ModelImportRules : AssetPostprocessor
    {
        public override uint GetVersion() => 7; // raise it when the rules change, or old imports stay

        public const string SharedHeroAvatarSourcePath = "Assets/_Project/Characters/Models/C01_Narda.fbx";

        public static bool SuppressOptimizeGameObjects = false;

        private static readonly string[] RequiredHeroSockets =
        {
            "pelvis",
            "head",
            "hand_l",
            "hand_r"
        };

        private static readonly string[] DefaultUe5SocketPaths =
        {
            "Armature/root/pelvis",
            "Armature/root/pelvis/spine_01/spine_02/spine_03/spine_04/spine_05/neck_01/neck_02/head",
            "Armature/root/pelvis/spine_01/spine_02/spine_03/spine_04/spine_05/clavicle_l/upperarm_l/lowerarm_l/hand_l",
            "Armature/root/pelvis/spine_01/spine_02/spine_03/spine_04/spine_05/clavicle_r/upperarm_r/lowerarm_r/hand_r"
        };

        public override int GetPostprocessOrder() => 10;

        private void OnPreprocessModel()
        {
            string path = assetPath.Replace('\\', '/');
            if (!path.StartsWith("Assets/_Project/", StringComparison.OrdinalIgnoreCase))
                return;

            var importer = assetImporter as ModelImporter;
            if (importer == null)
                return;

            if (IsCharacterModelPath(path))
            {
                ConfigureCharacterModel(importer);
            }
            else if (IsCharacterAnimationPath(path))
            {
                ConfigureCharacterAnimation(importer);
            }
            else if (IsStaticEnvOrPropPath(path))
            {
                ConfigureStaticEnvModel(importer, path);
            }
        }

        private void OnPreprocessAnimation()
        {
            string path = assetPath.Replace('\\', '/');
            if (!IsCharacterAnimationPath(path))
                return;

            var importer = assetImporter as ModelImporter;
            if (importer == null)
                return;

            ConfigureAnimationClips(importer, path);
        }

        private void OnPostprocessModel(GameObject root)
        {
            if (root == null)
                return;

            string path = assetPath.Replace('\\', '/');
            if (!path.StartsWith("Assets/_Project/", StringComparison.OrdinalIgnoreCase))
                return;

            if (IsCharacterModelPath(path))
            {
                PostprocessCharacterHierarchy(root);
            }
            else if (IsStaticEnvOrPropPath(path))
            {
                PostprocessStaticEnvHierarchy(root, path);
            }
        }

        private static bool IsStaticEnvOrPropPath(string normalizedPath)
        {
            return normalizedPath.StartsWith("Assets/_Project/Maps/", StringComparison.OrdinalIgnoreCase)
                || normalizedPath.StartsWith("Assets/_Project/Props/", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsCharacterModelPath(string normalizedPath)
        {
            return normalizedPath.StartsWith("Assets/_Project/Characters/Models/", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsCharacterAnimationPath(string normalizedPath)
        {
            return normalizedPath.StartsWith("Assets/_Project/Characters/Animations/", StringComparison.OrdinalIgnoreCase);
        }

        private static void ConfigureStaticEnvModel(ModelImporter importer, string normalizedPath)
        {
            string fileName = Path.GetFileNameWithoutExtension(normalizedPath);
            bool skipAutoLod =
                fileName.IndexOf("_NoAutoLOD", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileName.IndexOf("_ManualLOD", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileName.IndexOf("Decal", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileName.IndexOf("Vista_Water", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileName.IndexOf("CrackFern", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileName.IndexOf("CreepingFig", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileName.IndexOf("Bougainvillea", StringComparison.OrdinalIgnoreCase) >= 0;

            importer.globalScale = 1.0f;
            importer.useFileScale = true;
            importer.bakeAxisConversion = true;
            importer.isReadable = false;

            importer.importVisibility = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = false;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;

            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;

            // Preserve Blender-authored UVMap_Lightmap (UV1); missing UV1 is auto-generated in OnPostprocessModel.
            importer.generateSecondaryUV = false;

            // Unity 6.5 Hybrid Mesh LOD (single shared vertex buffer, GRD-native).
            importer.generateMeshLods = !skipAutoLod && !OwnLevels(normalizedPath); // its levels halve panes and doors
            importer.maximumMeshLod = 2;
        }

        private static bool OwnLevels(string path) => path.IndexOf("/BRANCH_V10/", StringComparison.OrdinalIgnoreCase) >= 0 && path.IndexOf("_NoAutoLOD", StringComparison.OrdinalIgnoreCase) < 0;

        public static void ConfigureCharacterModel(ModelImporter importer)
        {
            importer.globalScale = 1.0f;
            importer.useFileScale = true;
            importer.bakeAxisConversion = false;
            importer.isReadable = false;

            importer.importVisibility = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = false;
            importer.importAnimation = false;

            importer.importNormals = ModelImporterNormals.Import;
            importer.importTangents = ModelImporterTangents.CalculateMikk;
            importer.generateSecondaryUV = false;

            // Rigged SkinnedMeshRenderers keep manual Blender _LOD0/_LOD1/_LOD2 LODGroups.
            importer.generateMeshLods = false;

            importer.animationType = ModelImporterAnimationType.Generic;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.sourceAvatar = null;

            importer.optimizeGameObjects = !SuppressOptimizeGameObjects;
            importer.extraExposedTransformPaths = ResolveSocketPaths(importer.transformPaths);
        }

        public static void ConfigureCharacterAnimation(ModelImporter importer)
        {
            importer.globalScale = 1.0f;
            importer.useFileScale = true;
            importer.bakeAxisConversion = false;
            importer.preserveHierarchy = true;
            importer.isReadable = false;

            importer.importVisibility = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = false;
            importer.importAnimation = true;
            importer.resampleCurves = true;
            importer.animationCompression = ModelImporterAnimationCompression.Optimal;
            importer.generateMeshLods = false;

            importer.animationType = ModelImporterAnimationType.Generic;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.sourceAvatar = null;
        }

        public static void ConfigureAnimationClips(ModelImporter importer, string normalizedPath)
        {
            string clipName = Path.GetFileNameWithoutExtension(normalizedPath);
            bool shouldLoop =
                clipName.IndexOf("_Loop", StringComparison.OrdinalIgnoreCase) >= 0 ||
                clipName.IndexOf("Idle", StringComparison.OrdinalIgnoreCase) >= 0 ||
                clipName.IndexOf("Run", StringComparison.OrdinalIgnoreCase) >= 0 ||
                clipName.IndexOf("Walk", StringComparison.OrdinalIgnoreCase) >= 0 ||
                clipName.IndexOf("Aim", StringComparison.OrdinalIgnoreCase) >= 0 ||
                clipName.IndexOf("Plant", StringComparison.OrdinalIgnoreCase) >= 0;

            ModelImporterClipAnimation[] clips = importer.clipAnimations;
            if (clips == null || clips.Length == 0)
                clips = importer.defaultClipAnimations;

            if (clips == null || clips.Length == 0)
                return;

            for (int i = 0; i < clips.Length; i++)
            {
                if (clips.Length == 1)
                    clips[i].name = clipName;

                clips[i].loopTime = shouldLoop;
                clips[i].loopPose = shouldLoop;

                clips[i].lockRootRotation = true;
                clips[i].lockRootHeightY = true;
                clips[i].lockRootPositionXZ = true;
                clips[i].keepOriginalOrientation = true;
                clips[i].keepOriginalPositionY = true;
                clips[i].keepOriginalPositionXZ = true;
            }

            importer.clipAnimations = clips;
        }

        public static string[] ResolveSocketPaths(string[] transformPaths)
        {
            var matched = new List<string>(RequiredHeroSockets.Length);
            if (transformPaths != null && transformPaths.Length > 0)
            {
                for (int s = 0; s < RequiredHeroSockets.Length; s++)
                {
                    string suffix = "/" + RequiredHeroSockets[s];
                    string found = null;
                    for (int i = 0; i < transformPaths.Length; i++)
                    {
                        string tp = transformPaths[i];
                        if (string.IsNullOrEmpty(tp))
                            continue;

                        if (tp.EndsWith(suffix, StringComparison.OrdinalIgnoreCase) ||
                            string.Equals(tp, RequiredHeroSockets[s], StringComparison.OrdinalIgnoreCase))
                        {
                            found = tp;
                            break;
                        }
                    }

                    if (!string.IsNullOrEmpty(found) && !matched.Contains(found))
                        matched.Add(found);
                }
            }

            if (matched.Count == RequiredHeroSockets.Length)
                return matched.ToArray();

            return (string[])DefaultUe5SocketPaths.Clone();
        }

        /// <summary>
        /// A wall whose faces point inwards lets a hero sink in and holds him there. Pieces that are joined by edges of exactly two faces
        /// and have a negative volume are turned. The shape stays as it is.
        /// </summary>
        private static void TurnOutward(Mesh mesh)
        {
            Vector3[] v = mesh.vertices;
            int[] t = mesh.triangles;
            int faces = t.Length / 3;
            var ids = new Dictionary<Vector3Int, int>();
            var id = new int[v.Length];
            for (int i = 0; i < v.Length; i++) // points at the same place are one point
            {
                Vector3Int k = Vector3Int.RoundToInt(v[i] * 10000f);
                if (!ids.TryGetValue(k, out id[i]))
                    ids[k] = id[i] = ids.Count;
            }
            var edges = new Dictionary<long, (int a, int b, int count)>();
            for (int i = 0; i < t.Length; i++)
            {
                int a = id[t[i]], b = id[t[i % 3 == 2 ? i - 2 : i + 1]];
                long k = a < b ? ((long)a << 32) | (uint)b : ((long)b << 32) | (uint)a;
                edges[k] = edges.TryGetValue(k, out var e) ? (e.a, i / 3, e.count + 1) : (i / 3, -1, 1);
            }
            var piece = new int[faces];
            for (int i = 0; i < faces; i++) piece[i] = i;
            int Top(int i) { while (piece[i] != i) i = piece[i] = piece[piece[i]]; return i; }
            foreach (var e in edges.Values)
                if (e.count == 2)
                    piece[Top(e.a)] = Top(e.b);
            var first = new Dictionary<int, Vector3>();
            var volume = new Dictionary<int, double>();
            for (int i = 0; i < faces; i++)
            {
                int p = Top(i);
                if (!first.TryGetValue(p, out Vector3 o)) { first[p] = o = v[t[i * 3]]; volume[p] = 0; }
                volume[p] += Vector3.Dot(v[t[i * 3]] - o, Vector3.Cross(v[t[i * 3 + 1]] - o, v[t[i * 3 + 2]] - o)) / 6.0;
            }
            int turned = 0;
            for (int i = 0; i < faces; i++)
            {
                if (volume[Top(i)] >= -1e-5) continue;
                (t[i * 3 + 1], t[i * 3 + 2]) = (t[i * 3 + 2], t[i * 3 + 1]);
                turned++;
            }
            mesh.triangles = t;
            Debug.Log($"[V10] {mesh.name}: {turned} of {faces} collision faces pointed inwards and were turned");
        }

        private static void PostprocessStaticEnvHierarchy(GameObject root, string normalizedPath)
        {
            bool isDistantBg =
                normalizedPath.IndexOf("Vista", StringComparison.OrdinalIgnoreCase) >= 0 ||
                normalizedPath.IndexOf("Props_V2", StringComparison.OrdinalIgnoreCase) >= 0;

            var transforms = root.GetComponentsInChildren<Transform>(true);
            var processedMeshes = new HashSet<Mesh>();

            for (int i = 0; i < transforms.Length; i++)
            {
                GameObject go = transforms[i].gameObject;
                string name = go.name;

                bool isConvexCollider = name.StartsWith("UCX_", StringComparison.OrdinalIgnoreCase);
                bool isConcaveCollider = name.EndsWith("_COL", StringComparison.OrdinalIgnoreCase);

                if (isConvexCollider || isConcaveCollider)
                {
                    var mf = go.GetComponent<MeshFilter>();
                    Mesh colMesh = mf != null ? mf.sharedMesh : null;

                    var mr = go.GetComponent<MeshRenderer>();
                    if (mr != null)
                        UnityEngine.Object.DestroyImmediate(mr);

                    if (colMesh != null)
                    {
                        var mc = go.GetComponent<MeshCollider>();
                        if (mc == null)
                            mc = go.AddComponent<MeshCollider>();

                        if (isConcaveCollider)
                            TurnOutward(colMesh);
                        mc.sharedMesh = colMesh;
                        mc.convex = isConvexCollider;
                    }

                    if (mf != null)
                        UnityEngine.Object.DestroyImmediate(mf);

                    continue;
                }

                var meshFilter = go.GetComponent<MeshFilter>();
                var meshRenderer = go.GetComponent<MeshRenderer>();
                if (meshFilter == null || meshFilter.sharedMesh == null)
                    continue;

                Mesh mesh = meshFilter.sharedMesh;
                if (processedMeshes.Add(mesh))
                {
                    if (mesh.uv2 == null || mesh.uv2.Length == 0)
                    {
                        Unwrapping.GenerateSecondaryUVSet(mesh);
                    }
                    if (OwnLevels(normalizedPath) && BranchV10Corner.Scenery(name))
                        mesh.uv2 = null; // no part in the bake
                    if (OwnLevels(normalizedPath))
                        LighterLevels.AddTo(mesh, go.transform.lossyScale.x, BranchV10Corner.Lightmapped(name));
                }

                // V2 Rule (#82): globalIlluminationMeshLod = 0 on focal kits so recessed moldings & bevels bake razor-crisp!
                if (meshRenderer != null)
                {
                    meshRenderer.globalIlluminationMeshLod = (ushort)((isDistantBg && mesh.lodCount > 1) ? 1 : 0);
                }
            }
        }

        private static void PostprocessCharacterHierarchy(GameObject root)
        {
            var skinnedRenderers = root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            for (int i = 0; i < skinnedRenderers.Length; i++)
            {
                skinnedRenderers[i].updateWhenOffscreen = false;
            }

            var lodGroup = root.GetComponent<LODGroup>();
            if (lodGroup != null)
            {
                LOD[] lods = lodGroup.GetLODs();
                if (lods != null && lods.Length == 3)
                {
                    lods[0].screenRelativeTransitionHeight = 0.28f;
                    lods[1].screenRelativeTransitionHeight = 0.10f;
                    lods[2].screenRelativeTransitionHeight = 0.02f;
                    lodGroup.SetLODs(lods);
                }
            }
        }
    }
}

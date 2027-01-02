using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Branch.Editor
{
    /// <summary>
    /// Enforces BRANCH V5 Android mobile texture import standards (synced to V5 Calibrated Scale, Soil-Dominant 1896 Ground & <=16.50 MB Budget):
    /// - T_Cubemap_* / *_HDR.exr: TextureCube (AutoCubemap), Linear, Mips ON, Trilinear, Android ASTC_HDR_6x6 (256).
    /// - T_Sky_* (Painted 2:1 Equirectangular Sky Dome): 2048 max, Repeat U / Clamp V, Mips OFF, ASTC_6x6.
    /// - /UI/ & T_UI_* / T_BRANCH_*Minimap*: ASTC_4x4, Mips OFF, ignoreMipmapLimit = true (crisp native HUD).
    /// - *Macro*Wash* (Global 23m World-Space Painterly Macro Wash): Linear (sRGB=false), 512 max, Repeat, Mips ON, ASTC_6x6.
    /// - V5 1896 Soil-Dominant Floor & Scale Locks:
    ///     * ManilaSoilDirt_V4_BC: 1024, sRGB, ASTC_6x6.
    ///     * ManilaSoilDirt_V4_N:  512, NormalMap (Linear), ASTC_6x6.
    ///     * ManilaSoilDirt_V4_ORM: 256, Linear, ASTC_8x8.
    ///     * PiedraChina_V3_BC: 512 RGBA, sRGB, alphaSource=FromInput, alphaIsTransparency=false (preserves linear stone height A=h_stone!), ASTC_6x6.
    ///     * SubwayTile_V3_N: 512 (512 px/m at 1.0m tile!), NormalMap (Linear), ASTC_5x5.
    /// - V8 Brushed Silver Bridge Steel Locks (+0.321 MB -> 16.14 MB <= 16.50 MB ASTC budget):
    ///     * *Bridge_SilverSteel* _BC:  512 sRGB, ASTC_6x6, Aniso 4.
    ///     * *Bridge_SilverSteel* _N:   512 NormalMap (Linear), ASTC_6x6, Aniso 4.
    ///     * *Bridge_SilverSteel* _ORM: 256 Linear, ASTC_8x8, Aniso 4.
    /// - V6 Small-Leaf Foliage Locks (keeps Env_V3 <= 16.50 MB alongside Bougainvillea V3):
    ///     * *SmallLeaves* / *SmallLeaf* _BC: 512 RGBA, sRGB, alphaIsTransparency = true, mipMapsPreserveCoverage = true (0.42), ASTC_6x6, Aniso 2.
    ///     * *SmallLeaves* / *SmallLeaf* _N:  512 NormalMap (Linear), ASTC_6x6, Aniso 2.
    /// - Legacy Foliage (Bougainvillea V3): ASTC_4x4, alphaIsTransparency = true, mipMapsPreserveCoverage = true, max 512, Aniso 2.
    /// - Signage & Decals: ASTC_4x4 (Signage) / ASTC_5x5 (Decals), alphaIsTransparency, Aniso 4, BoxFilter mips.
    /// - Normals (_N / _Normal / /Normals/): NormalMap, Linear, ASTC_5x5 (Soil_N 6x6), max 1024, Aniso 4 on Env/Trim/Ground.
    /// - ORM / Linear Masks (_ORM, _Mask, _Rough, _Metal, _AO): Linear, ASTC_8x8 (-44% VRAM!), max 1024, Aniso 4.
    /// - Standard Env/Trim/Prop Color (_BC): sRGB, ASTC_6x6, max 1024, Aniso 4 (kills grazing scanline aliasing!), "Env" mipmap group.
    /// - Skips Lightmaps, Shadowmasks, and LUTs cleanly.
    /// </summary>
    public sealed class TextureImportRules : AssetPostprocessor
    {
        public const string EnvMipmapLimitGroup = "Env";
        private const int DefaultAndroidMaxSize = 1024;

        public override int GetPostprocessOrder() => 10;

        private void OnPreprocessTexture()
        {
            string path = assetPath.Replace('\\', '/');
            if (!path.StartsWith("Assets/_Project/", StringComparison.OrdinalIgnoreCase))
                return;

            var importer = assetImporter as TextureImporter;
            if (importer == null)
                return;

            if (ShouldSkipTexture(importer, path))
                return;

            string fileNameNoExt = Path.GetFileNameWithoutExtension(path);
            string ext = Path.GetExtension(path);
            bool isMapEnvTexture = path.IndexOf("/Maps/", StringComparison.OrdinalIgnoreCase) >= 0;

            // 1. Painted Manila Bay Golden-Hour Specular HDR Cubemap (.exr / .hdr)
            if (IsHdrCubemap(path, fileNameNoExt, ext))
            {
                importer.textureType = TextureImporterType.Default;
                importer.textureShape = TextureImporterShape.TextureCube;
                importer.generateCubemap = TextureImporterGenerateCubemap.AutoCubemap;
                importer.sRGBTexture = false;
                importer.mipmapEnabled = true;
                importer.filterMode = FilterMode.Trilinear;
                importer.isReadable = false;
                importer.ignoreMipmapLimit = true;
                importer.maxTextureSize = 256;
                importer.anisoLevel = 1;

                ApplyAndroidOverride(importer, 256, TextureImporterFormat.ASTC_HDR_6x6);
                return;
            }

            // 2. Painted 2:1 Equirectangular Manila Skybox Panorama (T_Sky_ManilaDusk_Painted.png)
            if (fileNameNoExt.StartsWith("T_Sky_", StringComparison.OrdinalIgnoreCase) || fileNameNoExt == "T_V10_Sky")
            {
                importer.textureType = TextureImporterType.Default;
                importer.textureShape = TextureImporterShape.Texture2D;
                importer.sRGBTexture = true;
                importer.mipmapEnabled = false;
                importer.isReadable = false;
                importer.ignoreMipmapLimit = true;
                importer.wrapModeU = TextureWrapMode.Repeat;
                importer.wrapModeV = TextureWrapMode.Clamp;
                importer.maxTextureSize = 2048;
                importer.anisoLevel = 1;

                ApplyAndroidOverride(importer, 2048, TextureImporterFormat.ASTC_6x6);
                return;
            }

            // 3. VALORANT Mobile 20:9 HUD Atlas & 2D Tactical Minimap (/UI/ or T_UI_*)
            if (IsUiTexture(path, fileNameNoExt))
            {
                bool isMinimap = fileNameNoExt.IndexOf("Minimap", StringComparison.OrdinalIgnoreCase) >= 0;
                int uiMax = isMinimap ? 512 : 1024;
                importer.textureType = TextureImporterType.Default;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.sRGBTexture = true;
                importer.alphaIsTransparency = true;
                importer.mipmapEnabled = false;
                importer.isReadable = false;
                importer.ignoreMipmapLimit = true;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.filterMode = FilterMode.Bilinear;
                importer.maxTextureSize = uiMax;
                importer.anisoLevel = 1;

                ApplyAndroidOverride(importer, uiMax, TextureImporterFormat.ASTC_4x4);
                return;
            }

            // 3B. V4 Global World-Space Painterly Macro Wash Map (T_BRANCH_MacroPainterlyWash_V4.png)
            // Linear RGBA (R=Warm/Cool, G=Value, B=DualPhase/Blend, A=Roughness), 512x512 ASTC_6x6 = 0.150 MB!
            if (IsMacroWashTexture(fileNameNoExt))
            {
                importer.textureType = TextureImporterType.Default;
                importer.textureShape = TextureImporterShape.Texture2D;
                importer.sRGBTexture = false;
                importer.alphaIsTransparency = false;
                importer.mipmapEnabled = true;
                importer.mipmapFilter = TextureImporterMipFilter.BoxFilter;
                importer.filterMode = FilterMode.Bilinear;
                importer.wrapMode = TextureWrapMode.Repeat;
                importer.streamingMipmaps = false;
                importer.isReadable = false;
                importer.ignoreMipmapLimit = true;
                importer.maxTextureSize = 512;
                importer.anisoLevel = 2;

                ApplyAndroidOverride(importer, 512, TextureImporterFormat.ASTC_6x6);
                return;
            }

            // 4. Environment, Prop, Foliage, Signage, Decal & Hero Textures
            bool isNormal = IsNormalMap(importer, path, fileNameNoExt);
            bool isLinearMask = !isNormal && IsLinearDataMask(fileNameNoExt);
            bool isDecal = fileNameNoExt.IndexOf("Decal", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isSignage = fileNameNoExt.IndexOf("Signage", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isFoliage = fileNameNoExt.IndexOf("Foliage", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isHeroChar = path.IndexOf("/Characters/", StringComparison.OrdinalIgnoreCase) >= 0;

            // V5/V6/V8 Soil-Dominant 1896 Floor, Calibrated Scale, V6 Small-Leaf Foliage & V8 Bridge Silver Steel Rules
            bool isManilaSoil = fileNameNoExt.IndexOf("ManilaSoilDirt", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isBridgeSilverSteel = fileNameNoExt.IndexOf("Bridge_SilverSteel", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isPiedraHeightBC = !isNormal && !isLinearMask &&
                fileNameNoExt.IndexOf("PiedraChina", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isSubwayTileN = isNormal &&
                fileNameNoExt.IndexOf("SubwayTile", StringComparison.OrdinalIgnoreCase) >= 0;
            bool isSmallLeafFoliage = isFoliage && (
                fileNameNoExt.IndexOf("SmallLeaves", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileNameNoExt.IndexOf("SmallLeaf", StringComparison.OrdinalIgnoreCase) >= 0);

            if (isNormal)
            {
                importer.textureType = TextureImporterType.NormalMap;
                importer.sRGBTexture = false;
            }
            else
            {
                importer.textureType = TextureImporterType.Default;
                importer.sRGBTexture = !isLinearMask;
                if (isPiedraHeightBC)
                {
                    // CRITICAL V5 Lock: PiedraChina_V3_BC packs linear stone crown height h_stone in Alpha!
                    // Keep FromInput + alphaIsTransparency=false so Unity never premultiplies/dilates RGB against A.
                    importer.alphaSource = TextureImporterAlphaSource.FromInput;
                    importer.alphaIsTransparency = false;
                }
                else
                {
                    if (isFoliage || isDecal)
                        importer.alphaSource = TextureImporterAlphaSource.FromInput;
                    importer.alphaIsTransparency = isDecal || isFoliage;
                }
            }

            int targetMax = DefaultAndroidMaxSize;
            if (isSignage && fileNameNoExt.StartsWith("T_V10_Signage", StringComparison.Ordinal) && !isNormal && !isLinearMask)
                targetMax = 2048; // the V10 shop signs share two sheets, and small lettering must stay readable
            else if (path.IndexOf("/Characters/Mvp/", StringComparison.Ordinal) >= 0 && !isNormal)
                targetMax = 2048; // face, clothes and hair of a hero share one sheet
            else if (isFoliage)
                targetMax = 512;
            else if (isPiedraHeightBC)
                targetMax = 512;
            else if (isManilaSoil && isNormal)
                targetMax = 512;
            else if (isManilaSoil && isLinearMask)
                targetMax = 256;
            else if (isBridgeSilverSteel && isLinearMask)
                targetMax = 256;
            else if (isBridgeSilverSteel)
                targetMax = 512;
            else if (isSubwayTileN)
                targetMax = 512;

            TextureImporterFormat androidFormat;
            if (isLinearMask)
                androidFormat = TextureImporterFormat.ASTC_8x8; // V4/V5/V8 VRAM Lock: smooth linear ORM/masks at 2.0 bpp (-44% VRAM!)
            else if (isSmallLeafFoliage)
                androidFormat = TextureImporterFormat.ASTC_6x6; // V6 Small-Leaf BC (RGBA) & N (Linear) @ 512^2 ASTC_6x6 = 0.1505 MB each!
            else if (isBridgeSilverSteel && isNormal)
                androidFormat = TextureImporterFormat.ASTC_6x6; // V8 Bridge SilverSteel_N 512^2 linear normal @ 3.56 bpp (0.150 MB)
            else if (isManilaSoil && isNormal)
                androidFormat = TextureImporterFormat.ASTC_6x6; // V5 Soil_N 512^2 linear normal @ 3.56 bpp
            else if (isNormal || isDecal)
                androidFormat = TextureImporterFormat.ASTC_5x5;
            else if (isSignage || isFoliage)
                androidFormat = TextureImporterFormat.ASTC_4x4;
            else
                androidFormat = TextureImporterFormat.ASTC_6x6;

            importer.mipmapEnabled = true;
            importer.mipmapFilter = TextureImporterMipFilter.BoxFilter; // Zero Kaiser halo ringing on stylized edges
            importer.mipMapsPreserveCoverage = isFoliage && !isNormal && !isLinearMask;
            if (importer.mipMapsPreserveCoverage)
                importer.alphaTestReferenceValue = isSmallLeafFoliage ? 0.42f : 0.45f;
            importer.filterMode = FilterMode.Bilinear;
            importer.streamingMipmaps = false;
            importer.isReadable = false;
            importer.maxTextureSize = targetMax;
            // V3 AA Lock: Aniso 4 across ALL oblique streets, trims, shutters, roofs, decals & signage!
            // QualitySettings controls per-tier aniso enabling; heroes/foliage stay at Aniso 2 for crisp lean sampling.
            importer.anisoLevel = (isFoliage || isHeroChar) ? 2 : 4;

            if (isMapEnvTexture)
            {
                if (!AssetDatabase.IsAssetImportWorkerProcess() &&
                    !TextureMipmapLimitGroups.HasGroup(EnvMipmapLimitGroup))
                {
                    TextureMipmapLimitGroups.CreateGroup(EnvMipmapLimitGroup);
                }

                importer.ignoreMipmapLimit = false;
                importer.mipmapLimitGroupName = EnvMipmapLimitGroup;
            }

            ApplyAndroidOverride(importer, targetMax, androidFormat);
        }

        private static void ApplyAndroidOverride(TextureImporter importer, int maxSize, TextureImporterFormat format)
        {
            TextureImporterPlatformSettings android = importer.GetPlatformTextureSettings("Android");
            android.name = "Android";
            android.overridden = true;
            android.maxTextureSize = maxSize;
            android.textureCompression = TextureImporterCompression.Compressed;
            android.compressionQuality = 50;
            android.format = format;
            importer.SetPlatformTextureSettings(android);
        }

        private static bool ShouldSkipTexture(TextureImporter importer, string normalizedPath)
        {
            if (importer.textureType == TextureImporterType.Lightmap)
                return true;

            if (normalizedPath.IndexOf("/LUT/", StringComparison.OrdinalIgnoreCase) >= 0 ||
                normalizedPath.IndexOf("/LUTs/", StringComparison.OrdinalIgnoreCase) >= 0 ||
                normalizedPath.IndexOf("/Lighting/", StringComparison.OrdinalIgnoreCase) >= 0 ||
                normalizedPath.IndexOf("/Lightmaps/", StringComparison.OrdinalIgnoreCase) >= 0)
                return true;

            string fileName = Path.GetFileNameWithoutExtension(normalizedPath);
            if (fileName.StartsWith("Lightmap-", StringComparison.OrdinalIgnoreCase) ||
                fileName.StartsWith("ReflectionProbe-", StringComparison.OrdinalIgnoreCase) ||
                fileName.IndexOf("Shadowmask", StringComparison.OrdinalIgnoreCase) >= 0 ||
                fileName.EndsWith("_LUT", StringComparison.OrdinalIgnoreCase))
                return true;

            return false;
        }

        private static bool IsHdrCubemap(string normalizedPath, string fileNameNoExt, string ext)
        {
            bool isHdrExt = string.Equals(ext, ".exr", StringComparison.OrdinalIgnoreCase) ||
                            string.Equals(ext, ".hdr", StringComparison.OrdinalIgnoreCase);
            if (!isHdrExt)
                return false;

            return fileNameNoExt.IndexOf("Cubemap", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   fileNameNoExt.EndsWith("_HDR", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsUiTexture(string normalizedPath, string fileNameNoExt)
        {
            return normalizedPath.IndexOf("/UI/", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   normalizedPath.IndexOf("/Sprites/", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   fileNameNoExt.StartsWith("T_UI_", StringComparison.OrdinalIgnoreCase) ||
                   fileNameNoExt.IndexOf("Minimap", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private static bool IsMacroWashTexture(string fileNameNoExt)
        {
            return fileNameNoExt.IndexOf("Macro", StringComparison.OrdinalIgnoreCase) >= 0 &&
                   fileNameNoExt.IndexOf("Wash", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private static bool IsNormalMap(TextureImporter importer, string normalizedPath, string fileNameNoExt)
        {
            if (importer.textureType == TextureImporterType.NormalMap)
                return true;

            if (normalizedPath.IndexOf("/Normals/", StringComparison.OrdinalIgnoreCase) >= 0)
                return true;

            return fileNameNoExt.EndsWith("_N", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_Normal", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_NRM", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsLinearDataMask(string fileNameNoExt)
        {
            return fileNameNoExt.EndsWith("_ORM", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_Mask", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_Rough", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_Roughness", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_Metal", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_Metallic", StringComparison.OrdinalIgnoreCase)
                || fileNameNoExt.EndsWith("_AO", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsGroundOrTileTexture(string normalizedPath, string fileNameNoExt)
        {
            return normalizedPath.IndexOf("/Ground/", StringComparison.OrdinalIgnoreCase) >= 0
                || normalizedPath.IndexOf("/Tile/", StringComparison.OrdinalIgnoreCase) >= 0
                || normalizedPath.IndexOf("/Tileables/", StringComparison.OrdinalIgnoreCase) >= 0
                || fileNameNoExt.IndexOf("_Tile_", StringComparison.OrdinalIgnoreCase) >= 0
                || fileNameNoExt.IndexOf("Cobble", StringComparison.OrdinalIgnoreCase) >= 0
                || fileNameNoExt.IndexOf("Piedra", StringComparison.OrdinalIgnoreCase) >= 0
                || fileNameNoExt.IndexOf("Asphalt", StringComparison.OrdinalIgnoreCase) >= 0
                || fileNameNoExt.IndexOf("Road", StringComparison.OrdinalIgnoreCase) >= 0
                || fileNameNoExt.IndexOf("Floor", StringComparison.OrdinalIgnoreCase) >= 0;
        }
    }
}

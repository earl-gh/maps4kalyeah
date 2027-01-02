// The Kalyeah heroes, bent on the graphics chip: every point reads the turns of its bones from one picture that all heroes share.
// The light follows tone.js of the hero pages: three soft tones, a warm red core on skin only, a soft glow from below and a quiet rim.
Shader "Kalyeah/Hero"
{
    Properties
    {
        [MainTexture] _BaseMap("Picture", 2D) = "white" {}
        [Normal] _BumpMap("Relief", 2D) = "bump" {}
        _RimColor("Rim of the team", Color) = (1, 0.805, 0.565, 1)
        _RimStrength("Rim strength", Range(0, 1)) = 0.26
        _KeyLevel("Lit brightness", Range(0.5, 3)) = 1.45
        _AreaMin("Darkest place", Range(0.2, 1)) = 0.62
        _Row("Row in the bone picture", Float) = 0
        _Fade("How much of the hero is there", Range(0, 1)) = 1
        _Flash("Hit", Range(0, 1)) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" "IgnoreProjector" = "True" "DisableBatching" = "True" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off

            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ EVALUATE_SH_MIXED EVALUATE_SH_VERTEX
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/ProbeVolumeVariants.hlsl"
            #include "Includes/BranchCommon.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Includes/BranchCommon.hlsl" // again: the part for baked light needs the line above
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Packing.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
            TEXTURE2D_FLOAT(_HeroBones); // three points for every bone, one row for every hero

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _RimColor;
                half _RimStrength, _KeyLevel, _AreaMin;
                float _Row;
                half _Fade, _Flash;
            CBUFFER_END

            struct Attributes
            {
                float3 place : POSITION;
                half3 normal : NORMAL;
                half4 tangent : TANGENT;
                half4 colour : COLOR;      // painted shade / 1.2, skin mark / 2, light on the inner side, roughness
                float2 uv : TEXCOORD0;
                float4 bone : TEXCOORD1;
                float4 share : TEXCOORD2;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                half3 normalWS : TEXCOORD2;
                half4 tangentWS : TEXCOORD3;
                half4 colour : TEXCOORD4;
                half fogFactor : TEXCOORD5;
                DECLARE_LIGHTMAP_OR_SH(staticLightmapUV, vertexSH, 6);
            #ifdef USE_APV_PROBE_OCCLUSION
                float4 probeOcclusion : TEXCOORD7;
            #endif
            };

            float4 Row(int x) { return LOAD_TEXTURE2D_LOD(_HeroBones, int2(x, (int)(_Row + 0.5)), 0); }

            Varyings Vert(Attributes i)
            {
                Varyings o = (Varyings)0;
                int4 b = (int4)(i.bone * 255.0 + 0.5) * 3;
                float4 w = i.share;
                float4 r0 = Row(b.x) * w.x, r1 = Row(b.x + 1) * w.x, r2 = Row(b.x + 2) * w.x;
                if (w.y > 0.0) { r0 += Row(b.y) * w.y; r1 += Row(b.y + 1) * w.y; r2 += Row(b.y + 2) * w.y; }
                if (w.z > 0.0) { r0 += Row(b.z) * w.z; r1 += Row(b.z + 1) * w.z; r2 += Row(b.z + 2) * w.z; }
                if (w.w > 0.0) { r0 += Row(b.w) * w.w; r1 += Row(b.w + 1) * w.w; r2 += Row(b.w + 2) * w.w; }
                float4 p = float4(i.place, 1.0);
                float3 place = float3(dot(r0, p), dot(r1, p), dot(r2, p));
                float3 n = float3(dot(r0.xyz, i.normal), dot(r1.xyz, i.normal), dot(r2.xyz, i.normal));
                float3 t = float3(dot(r0.xyz, i.tangent.xyz), dot(r1.xyz, i.tangent.xyz), dot(r2.xyz, i.tangent.xyz));
                o.positionWS = TransformObjectToWorld(place);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = half3(TransformObjectToWorldNormal(n));
                o.tangentWS = half4(TransformObjectToWorldDir(t), i.tangent.w < 0 ? -1 : 1);
                o.uv = i.uv;
                o.colour = i.colour;
            #if !defined(_FOG_FRAGMENT)
                o.fogFactor = ComputeFogFactor(o.positionCS.z);
            #endif
                OUTPUT_SH4(o.positionWS, o.normalWS, GetWorldSpaceNormalizeViewDir(o.positionWS), o.vertexSH, o.probeOcclusion);
                return o;
            }

            half4 Frag(Varyings input, FRONT_FACE_TYPE face : FRONT_FACE_SEMANTIC) : SV_Target
            {
                if (_Fade < 0.999h)
                    clip(_Fade - BranchBayer4x4(input.positionCS.xy));
                bool front = IS_FRONT_VFACE(face, true, false);
                half3 albedo = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv).rgb * (input.colour.r * 1.2h);
                albedo *= front ? 1.0h : input.colour.b; // the inner side of cloth and hair
                half3 relief = UnpackNormal(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, input.uv));
                half3 side = input.tangentWS.w * cross(input.normalWS, input.tangentWS.xyz);
                half3 n = NormalizeNormalPerPixel(TransformTangentToWorld(relief, half3x3(input.tangentWS.xyz, side, input.normalWS)));
                n = front ? n : -n;

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.normalWS = n;
                inputData.viewDirectionWS = GetWorldSpaceNormalizeViewDir(input.positionWS);
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                inputData.fogCoord = InitializeInputDataFog(float4(input.positionWS, 1.0), input.fogFactor);
                BRANCH_SAMPLE_BAKED_GI(input, inputData);

                Light sun = GetMainLight();
                half h = dot(n, sun.direction) * 0.5h + 0.5h;
                half skin = step(0.25h, input.colour.g) * step(input.colour.g, 0.75h);
                half3 core = lerp(half3(0.17h, 0.18h, 0.21h), half3(0.30h, 0.175h, 0.145h), skin);
                half3 mid = lerp(half3(0.50h, 0.505h, 0.52h), half3(0.62h, 0.49h, 0.43h), skin);
                half3 tones = lerp(lerp(core, mid, smoothstep(0.10h, 0.52h, h)), half3(1, 1, 1), smoothstep(0.46h, 0.90h, h));
                // the soft light from all sides that the hero pages have beside the lamp
                tones = tones * 0.80h + lerp(half3(0.22h, 0.20h, 0.19h), half3(0.34h, 0.35h, 0.38h), n.y * 0.5h + 0.5h);

                // the place only makes a hero lighter or darker; a broken light probe must never turn one black
                half3 baked = all(inputData.bakedGI >= 0.0h) && all(inputData.bakedGI < 32.0h) ? inputData.bakedGI : half3(0.6h, 0.6h, 0.65h);
                half luma = max(dot(baked, half3(0.299h, 0.587h, 0.114h)), 0.001h);
                half level = clamp(luma * 1.1h, _AreaMin, 1.0h);
                half3 tint = lerp(half3(1, 1, 1), min(baked / luma, 1.6h), 0.22h);
                half3 color = albedo * tones * tint * (level * _KeyLevel);

                half edge = 1.0h - saturate(dot(n, inputData.viewDirectionWS));
                color += albedo * skin * half3(0.13h, 0.055h, 0.035h) * smoothstep(0.1h, -0.9h, n.y);
                color += albedo * (edge * edge * edge * 0.20h * smoothstep(-0.1h, 0.8h, n.y));
                half far = saturate((distance(_WorldSpaceCameraPos, input.positionWS) - 8.0h) * (1.0h / 32.0h));
                color += _RimColor.rgb * (smoothstep(0.55h, 0.92h, edge) * saturate(n.y * 0.5h + 0.6h) * _RimStrength * (1.0h + far * 0.6h));
                half3 bounce = normalize(sun.direction + inputData.viewDirectionWS);
                half shine = 1.0h - input.colour.a;
                color += sun.color * (pow(saturate(dot(n, bounce)), 24.0h) * shine * 0.22h * level);

                color = lerp(color, half3(1.15h, 1.08h, 0.95h), _Flash);
                color = BranchApplyHeightFog(color, input.positionWS);
                return half4(color, 1.0h);
            }
            ENDHLSL
        }
    }
    FallBack "Hidden/Universal Render Pipeline/FallbackError"
}

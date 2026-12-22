Shader "BRANCH/Env/RiftVoid"
{
    // The rift under the bridge panels: a thick liquid of sky blue, some bluish cyan and a little greenish cyan. The painted picture holds the
    // measured shares of the three colours. It is read once to bend itself and once for its colour, so no mix ever turns dark.
    // One texture, two reads, no lighting: cheaper on a phone than any lit surface.
    Properties
    {
        [MainTexture] _BaseMap("Marbling", 2D) = "white" {}
        _Drift("Drift, metres a second", Float) = 0.16
        _Tile("Metres per tile", Float) = 3
        _Depth("Depth of the current that bends the surface", Float) = 0.6
        _Fold("How far it bends, metres", Float) = 0.55
        _Glow("Brightness", Range(0.5, 2)) = 1.15
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }
        Pass
        {
            Name "RiftVoid"
            Tags { "LightMode" = "UniversalForward" }
            Cull Back

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);

            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                float _Drift;
                float _Tile;
                float _Depth;
                float _Fold;
                half _Glow;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 ray = input.positionWS - GetCameraPositionWS();
                float2 deeper = ray.xz / max(-ray.y, 0.5) * _Depth;
                float t = _Time.y * _Drift;
                float2 at = input.positionWS.xz;
                half3 low = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, (at + deeper - float2(t * 0.6, t)).yx / (_Tile * 2.3)).rgb;
                float2 push = (float2(low.r, low.g) - 0.45) * _Fold;
                half3 c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, (at + push + float2(t, t * 0.4)) / _Tile).rgb;
                half breath = 0.96h + 0.04h * half(sin(_Time.y * 0.9));
                return half4(c * _Glow * breath, 1);
            }
            ENDHLSL
        }
    }
}

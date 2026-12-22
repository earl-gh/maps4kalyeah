Shader "BRANCH/Env/RiftGlow"
{
    // Clear light that rises from the seams and cracks of the bridge and fades to nothing within half a metre. An even veil, not a flame.
    // One read, added to the picture. It never hides an enemy: it is weak, low, and it fades near the camera.
    Properties
    {
        [MainTexture] _BaseMap("Fade, clear at the top", 2D) = "white" {}
        [HDR] _Sky("Sky blue", Color) = (0.107, 0.509, 1, 1)
        [HDR] _Cyan("Bluish cyan", Color) = (0.02, 0.745, 0.888, 1)
        [HDR] _Green("Greenish cyan", Color) = (0.012, 0.831, 0.617, 1)
        _Glow("Brightness", Range(0, 3)) = 1.0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Name "RiftGlow"
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha   // it also covers a little, so it stays blue in front of sunlit metal
            ZWrite Off
            Cull Off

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
                half4 _Sky;
                half4 _Cyan;
                half4 _Green;
                half _Glow;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float2 uv : TEXCOORD0;
                half4 light : TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings Vert(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
                float3 p = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(p);
                output.uv = input.uv;
                float wave = 0.5 + 0.5 * sin(p.x * 0.85 + p.z * 0.55 + 0.8 * sin(p.z * 0.7) + _Time.y * 0.25);
                half cyan = half(smoothstep(0.10, 0.02, wave)), green = half(smoothstep(0.955, 0.99, wave));   // about 15 and 10 parts in 100
                half breath = half(0.88 + 0.12 * sin(_Time.y * 1.1 + p.x * 0.6 - p.z * 0.5));
                half near = half(saturate((distance(p, GetCameraPositionWS()) - 0.8) * 0.8));
                output.light = half4(lerp(lerp(_Sky.rgb, _Cyan.rgb, cyan), _Green.rgb, green) * (_Glow * breath * near), 0.85h * near);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                half a = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, input.uv).a;
                return input.light * a;
            }
            ENDHLSL
        }
    }
}

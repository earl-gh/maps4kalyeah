// The soft shadow under a hero: one patch for the body and one for each foot.
Shader "Kalyeah/Blob"
{
    Properties { _FootL("Left foot", Vector) = (0, 0, 0, 0) _FootR("Right foot", Vector) = (0, 0, 0, 0) _Body("Body", Vector) = (0, 0, 0, 0) _Strength("Strength", Range(0, 1)) = 0.55 }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent-50" "IgnoreProjector" = "True" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend DstColor Zero
            ZWrite Off
            Offset -2, -2
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _FootL, _FootR, _Body; // place on the ground and height, in metres
                half _Strength;
            CBUFFER_END
            struct Varyings { float4 positionCS : SV_POSITION; float2 at : TEXCOORD0; };
            Varyings Vert(float3 p : POSITION)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(p);
                o.at = p.xz;
                return o;
            }
            half Patch(float2 at, float4 c, half size, half most)
            {
                half2 d = half2(at - c.xy) / size;
                half r = saturate(1.0h - dot(d, d));
                return r * r * most * saturate(1.0h - half(c.z) * 2.2h);
            }
            half4 Frag(Varyings i) : SV_Target
            {
                half a = Patch(i.at, _Body, 0.48h, 0.62h);
                a = 1.0h - (1.0h - a) * (1.0h - Patch(i.at, _FootL, 0.17h, 0.75h)) * (1.0h - Patch(i.at, _FootR, 0.17h, 0.75h));
                a *= _Strength;
                return half4(lerp(half3(1, 1, 1), half3(0.16h, 0.12h, 0.20h), a), 1);
            }
            ENDHLSL
        }
    }
}

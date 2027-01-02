// Small see-through things of the five against five: dust (0) and the trail of a stone (1).
Shader "Kalyeah/Soft"
{
    Properties { _Color("Colour", Color) = (1, 1, 1, 1) _Kind("0 dust, 1 trail", Float) = 0 }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Transparent" "Queue" = "Transparent" "IgnoreProjector" = "True" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                half _Kind;
            CBUFFER_END
            struct Attributes { float3 place : POSITION; half4 colour : COLOR; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; half4 colour : COLOR; float2 uv : TEXCOORD0; };
            Varyings Vert(Attributes i)
            {
                Varyings o;
                o.positionCS = TransformObjectToHClip(i.place);
                o.colour = _Color * i.colour;
                o.uv = i.uv;
                return o;
            }
            half4 Frag(Varyings i) : SV_Target
            {
                half4 c = i.colour;
                half2 d = half2(i.uv) * 2.0h - 1.0h;
                if (_Kind < 0.5h) { half r = saturate(1.0h - dot(d, d)); c.a *= r * r; }
                else c.a *= 1.0h - d.y * d.y;
                return c;
            }
            ENDHLSL
        }
    }
}

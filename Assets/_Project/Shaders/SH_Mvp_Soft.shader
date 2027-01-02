// Small see-through things of the five against five: dust (0), the trail of a stone (1) and the wall that closes a spawn in the Buy Phase (2).
Shader "Kalyeah/Soft"
{
    Properties { _Color("Colour", Color) = (1, 1, 1, 1) _Kind("0 dust, 1 trail, 2 wall", Float) = 0 }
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
            struct Varyings { float4 positionCS : SV_POSITION; half4 colour : COLOR; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; };
            Varyings Vert(Attributes i)
            {
                Varyings o;
                o.world = TransformObjectToWorld(i.place);
                o.positionCS = TransformWorldToHClip(o.world);
                o.colour = _Kind > 1.5 ? _Color : _Color * i.colour; // a cube has no colours of its own
                o.uv = i.uv;
                return o;
            }
            half4 Frag(Varyings i) : SV_Target
            {
                half4 c = i.colour;
                half2 d = half2(i.uv) * 2.0h - 1.0h;
                if (_Kind < 0.5h) { half r = saturate(1.0h - dot(d, d)); c.a *= r * r; }
                else if (_Kind < 1.5h) c.a *= 1.0h - d.y * d.y;
                else
                {
                    // slanted stripes, strongest at the floor: plain paint, nothing here glows
                    half stripe = smoothstep(0.42h, 0.5h, abs(frac((i.world.x + i.world.z + i.world.y) * 1.1) - 0.5h) * 2.0h);
                    c.a *= lerp(0.45h, 1.0h, stripe) * saturate(1.15h - half(i.world.y) * 0.34h);
                }
                return c;
            }
            ENDHLSL
        }
    }
}

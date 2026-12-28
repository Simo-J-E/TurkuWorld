Shader "Appro/Nightclub Beam"
{
    Properties { _BaseColor("Colour", Color)=(.4,.2,1,.08) }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Blend SrcAlpha One
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct A {float4 p:POSITION; float2 uv:TEXCOORD0;};
            struct V {float4 p:SV_POSITION; float2 uv:TEXCOORD0;};
            CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            CBUFFER_END
            V vert(A a) {V o;o.p=TransformObjectToHClip(a.p.xyz);o.uv=a.uv;return o;}
            half4 frag(V i):SV_Target {return half4(_BaseColor.rgb,_BaseColor.a*pow(1-i.uv.y,1.1));}
            ENDHLSL
        }
    }
}

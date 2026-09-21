Shader "Turku/Astronomical Sky"
{
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" "RenderPipeline"="UniversalPipeline" }
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            float _TurkuNight;
            float4 _TurkuSunDirection, _TurkuMoonDirection;
            struct A { float4 positionOS:POSITION; };
            struct V { float4 positionCS:SV_POSITION; float3 direction:TEXCOORD0; };
            V Vert(A v) { V o; o.positionCS=TransformObjectToHClip(v.positionOS.xyz); o.direction=v.positionOS.xyz; return o; }
            half4 Frag(V i):SV_Target
            {
                float3 d=normalize(i.direction),sun=normalize(_TurkuSunDirection.xyz),moon=normalize(_TurkuMoonDirection.xyz);
                float h=saturate(d.y);
                half3 sky=lerp(half3(.57,.67,.73),half3(.13,.35,.59),pow(h,.4));
                sky=lerp(sky,lerp(half3(.018,.026,.047),half3(.005,.009,.023),h),_TurkuNight);
                float sundot=dot(d,sun);float sunDisc=smoothstep(.999986,.999991,sundot)*step(-.012,sun.y);
                sky+=half3(1,.86,.60)*(sunDisc*4+pow(saturate(sundot),400)*.13)*(1-_TurkuNight);
                // A sphere lit by the actual sun direction gives date-dependent lunar phase.
                float3 tangent=(d-moon*dot(d,moon))/.00452;
                float radius=dot(tangent,tangent);
                if(dot(d,moon)>.9999 && radius<1 && moon.y>-.012)
                {
                    float3 n=normalize(tangent-moon*sqrt(1-radius));
                    float illumination=saturate(dot(n,sun));
                    sky=lerp(sky,half3(.65,.70,.76)*(illumination*.8+.012),smoothstep(1,.94,radius));
                }
                return half4(sky,1);
            }
            ENDHLSL
        }
    }
}

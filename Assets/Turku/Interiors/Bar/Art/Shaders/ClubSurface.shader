Shader "Appro/Nightclub Surface"
{
    Properties
    {
        _BaseColor("Colour", Color)=(1,1,1,1)
        _Glow("Emission", Range(0,1))=0
        _Pattern("0 plain, 1 carpet, 2 zebra, 3 mirror, 4 tiles, 5 guest", Float)=0
        _Accent("Guest outfit",Color)=(.2,.4,.6,1)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct A { float4 p:POSITION; float3 n:NORMAL; float2 uv:TEXCOORD0; float4 c:COLOR; };
            struct V { float4 p:SV_POSITION; float3 world:TEXCOORD0; float3 n:TEXCOORD1; float2 uv:TEXCOORD2; float4 c:COLOR; };
            CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor, _Accent; float _Glow, _Pattern;
            CBUFFER_END
            float4 _ClubOrigin;
            V vert(A a) { V o; o.world=TransformObjectToWorld(a.p.xyz); o.p=TransformWorldToHClip(o.world); o.n=TransformObjectToWorldNormal(a.n); o.uv=a.uv; o.c=a.c; return o; }
            float3 pool(float3 p, float3 n, float3 source, float3 colour, float reach)
            { float3 d=source-p; return colour*(.18+.82*saturate(dot(n,normalize(d))))/(1+dot(d,d)/reach); }
            half4 frag(V i):SV_Target
            {
                float3 p=i.world-_ClubOrigin.xyz, n=normalize(i.n);
                float3 base=_BaseColor.rgb;
                if (_Pattern>4.5) { base*=i.c.rgb; if(base.b>base.r*1.1 && base.b>base.g*1.35) base=lerp(base,_Accent.rgb,.8);base=pow(max(base,.001),1.5); }
                else if (_Pattern>3.5) { float2 edge=abs(frac(p.xz*1.05)-.5); base*=1-.30*step(.48,max(edge.x,edge.y)); }
                else if (_Pattern>2.5) { float f=frac(sin(dot(floor(i.uv*float2(44,28)),float2(12.9898,78.233)))*43758.5453); base*=.45+f*.65; }
                else if (_Pattern>1.5) { float stripe=sin(i.uv.x*25+sin(i.uv.y*15)*2.3+sin(i.uv.y*7)*3); base*=lerp(.06,1,smoothstep(-.1,.2,stripe)); }
                else if (_Pattern>.5) { float swirl=sin(p.x*3+sin(p.z*2)*2); base*=.65+.35*smoothstep(-.2,.5,swirl); }
                float3 light=float3(.13,.12,.19)+max(0,n.y)*.11;
                light+=pool(p,n,float3(-5,3,3),float3(.38,.06,.48),38);
                light+=pool(p,n,float3(5,3,7),float3(.04,.37,.63),40);
                light+=pool(p,n,float3(-2,2,-7),float3(.8,.22,.12),30);
                light+=pool(p,n,float3(-17,3,3),float3(.9,.42,.15),28);
                light+=pool(p,n,float3(17,2,5),float3(.32,.19,.6),32);
                float3 v=normalize(_WorldSpaceCameraPos-i.world);
                float sheen=pow(saturate(dot(n,normalize(v+float3(.1,1,.2)))),24)*.12;
                float3 result=base*light+sheen*.5;
                if(_Pattern>3.5 && _Pattern<4.5)
                {
                    float2 spin=float2(p.x*cos(_Time.y*.15)-p.z*sin(_Time.y*.15),p.x*sin(_Time.y*.15)+p.z*cos(_Time.y*.15));
                    float2 dotGrid=frac(spin*.6)-.5;float dotLight=pow(saturate(1-length(dotGrid)*12),3);
                    result+=dotLight*float3(.15,.24,.36)*saturate(1-length(p.xz-float2(0,4))/12);
                }
                result=lerp(result,base*1.18,_Glow);
                if (_Pattern>2.5 && _Pattern<3.5) result+=pow(saturate(dot(n,normalize(float3(sin(_Time.y),.5,cos(_Time.y))))),32)*.7;
                return half4(result,1);
            }
            ENDHLSL
        }
    }
}

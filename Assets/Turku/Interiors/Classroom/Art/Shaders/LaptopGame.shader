Shader "ClassroomEnding/LaptopGame"
{
    Properties { _Phase("Game variation",Float)=0 }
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
            struct A {float4 positionOS:POSITION;float2 uv:TEXCOORD0;};
            struct V {float4 positionCS:SV_POSITION;float2 uv:TEXCOORD0;};
            CBUFFER_START(UnityPerMaterial)
            float _Phase;
            CBUFFER_END
            V vert(A v) {V o;o.positionCS=TransformObjectToHClip(v.positionOS.xyz);o.uv=v.uv;return o;}
            float box(float2 p,float2 halfSize)
            {
                float d=max(abs(p.x)-halfSize.x,abs(p.y)-halfSize.y);
                return 1-smoothstep(-.002,.002,d);
            }
            float dotShape(float2 p,float radius)
            {
                return 1-smoothstep(radius-.002,radius+.002,length(p));
            }
            half4 frag(V input):SV_Target
            {
                float2 uv=input.uv;float t=_Time.y+_Phase;
                half3 color=half3(.012,.025,.07)+half3(.014,.025,.045)*(1-uv.y);
                // Original abstract space-dodging display: all artwork is drawn by this shader.
                [unroll] for(int i=0;i<14;i++)
                {
                    float2 star=float2(frac(sin(i*43.17+2)*1753.7),frac(i*.173-t*(.06+i*.002)));
                    color+=dotShape((uv-star)*float2(1.64,1),.003+i%3*.001)*half3(.16,.28,.48);
                }
                float shipX=.5+.30*sin(t*1.18)+.045*sin(t*2.7);
                float2 ship=uv-float2(shipX,.22);
                float body=step(-.037,ship.y)*step(ship.y,.055)*step(abs(ship.x),(.055-ship.y)*.43);
                half3 shipColor=lerp(half3(.12,.92,.95),half3(.74,.35,1),frac(_Phase*.31));
                color=lerp(color,shipColor,body);
                color+=box(ship-float2(0,-.047),float2(.009,.012+.006*sin(t*24)))*half3(1,.42,.08);
                color=lerp(color,half3(.03,.10,.2),box(ship-float2(0,.008),float2(.009,.012)));
                [unroll] for(int shot=0;shot<3;shot++)
                {
                    float travel=frac(t*1.25+shot/3.0);
                    color+=box(uv-float2(shipX,.28+travel*.62),float2(.003,.014))*half3(.25,.8,1);
                }
                [unroll] for(int enemy=0;enemy<6;enemy++)
                {
                    float cycle=frac(t*.17+enemy*.167);
                    float2 center=float2(.15+.7*frac(sin(enemy*13.7+_Phase)*79.1),.91-cycle*.85);
                    float2 p=(uv-center)*float2(1.64,1);
                    float rock=max(abs(p.x)*.86+abs(p.y)*.5,abs(p.y));
                    float silhouette=1-smoothstep(.028,.032,rock);
                    color=lerp(color,half3(.96,.37,.21),silhouette);
                    color=lerp(color,half3(.32,.08,.09),dotShape(p-float2(.007,.004),.009));
                }
                // Small HUD bars animate as score/progress; no copied logos or game UI.
                color=lerp(color,half3(.025,.07,.13),step(.90,uv.y));
                [unroll] for(int score=0;score<10;score++)
                {
                    float lit=step(score,fmod(floor(t*.8),11));
                    color=lerp(color,lerp(half3(.08,.16,.23),half3(.18,.91,.64),lit),box(uv-float2(.08+score*.045,.95),float2(.014,.012)));
                }
                color=lerp(color,shipColor,box(uv-float2(.82,.95),float2(.09,.009)));
                return half4(color,1);
            }
            ENDHLSL
        }
    }
}

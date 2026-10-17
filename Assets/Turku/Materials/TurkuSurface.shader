Shader "Turku/Vertex Surface"
{
    Properties
    {
        _BaseColor("Tint", Color) = (1,1,1,1)
        _WindowColor("Window glass", Color) = (0.10,0.17,0.21,1)
        _WindowDistance("Facade detail distance (metres)", Float) = 220
        _DetailStrength("Surface texture strength", Range(0,1)) = 0.7
        _PlasterMap("Plaster / ambientCG", 2D) = "white" {}
        _BrickMap("Brick / ambientCG", 2D) = "white" {}
        _WoodMap("Wood siding / ambientCG", 2D) = "white" {}
        _AsphaltMap("Asphalt / ambientCG", 2D) = "white" {}
        _PavingMap("Paving / ambientCG", 2D) = "white" {}
        _GrassMap("Grass / ambientCG", 2D) = "white" {}
        _RoofMap("Roof tiles / ambientCG", 2D) = "white" {}
        _BarkMap("Bark / ambientCG", 2D) = "white" {}
        [HideInInspector] _MapMeansA("Plaster Brick Wood Asphalt means", Vector) = (0.5,0.2,0.3,0.2)
        [HideInInspector] _MapMeansB("Paving Grass Roof Bark means", Vector) = (0.4,0.2,0.2,0.2)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "TurkuSurfaceProperties.hlsl"
            TEXTURE2D(_PlasterMap); TEXTURE2D(_BrickMap); TEXTURE2D(_WoodMap); TEXTURE2D(_AsphaltMap);
            TEXTURE2D(_PavingMap); TEXTURE2D(_GrassMap); TEXTURE2D(_RoofMap); TEXTURE2D(_BarkMap);
            SAMPLER(sampler_PlasterMap);
            struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL; float4 color:COLOR; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings
            {
                float4 positionCS:SV_POSITION;
                float3 positionWS:TEXCOORD0;
                half3 normalWS:TEXCOORD1;
                half4 color:COLOR;
                float2 uv:TEXCOORD2;
                half fog:TEXCOORD3;
                float3 positionOS:TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };
            Varyings Vert(Attributes v)
            {
                Varyings o = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v,o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                VertexPositionInputs p = GetVertexPositionInputs(v.positionOS.xyz);
                o.positionCS=p.positionCS; o.positionWS=p.positionWS; o.positionOS=v.positionOS.xyz;
                o.normalWS=TransformObjectToWorldNormal(v.normalOS);
                o.color=v.color; o.uv=v.uv; o.fog=ComputeFogFactor(p.positionCS.z);
                return o;
            }
            half Detail(half3 texel, float mean, float strength)
            {
                #if defined(UNITY_COLORSPACE_GAMMA)
                    texel=SRGBToLinear(texel);
                #endif
                half luminance=dot(texel,half3(.2126,.7152,.0722));
                return lerp(1,clamp(luminance/max(mean,.005),.35,1.9),strength*_DetailStrength);
            }
            // Derivative-sized transitions prevent fine facade lines from shimmering.
            float Band(float v,float a,float b,float aa)
            { return smoothstep(a-aa,a+aa,v)*(1-smoothstep(b-aa,b+aa,v)); }
            half4 Frag(Varyings i):SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 base=i.color.rgb;
                #if !defined(UNITY_COLORSPACE_GAMMA)
                    base=SRGBToLinear(base);
                #endif
                base*=_BaseColor.rgb;
                half initialLuminance=max(dot(base,half3(.2126,.7152,.0722)),.008);
                int surface=(int)round(i.color.a*32);
                float3 normal=normalize(i.normalWS);
                float3 an=abs(normal);
                float2 projected=an.y>.5 ? i.positionOS.xz : (an.x>an.z ? i.positionOS.zy : i.positionOS.xy);
                float2 uv=i.uv;
                float dist=distance(i.positionWS,_WorldSpaceCameraPos);
                float detailFade=1-smoothstep(140,280,dist);
                bool facade=surface>=1 && surface<=7;
                half specularStrength=0;
                if(surface==1 || surface==4 || surface==5)
                {
                    base*=Detail(SAMPLE_TEXTURE2D(_PlasterMap,sampler_PlasterMap,uv/2).rgb,_MapMeansA.x,detailFade*.65);
                    if(surface==5) { base*=1-.13*Band(frac(uv.x/.6),0,.028,.01)*detailFade; specularStrength=.12; }
                }
                else if(surface==2)
                    base*=Detail(SAMPLE_TEXTURE2D(_BrickMap,sampler_PlasterMap,uv/1.25).rgb,_MapMeansA.y,detailFade);
                else if(surface==3 || surface==20)
                    base*=Detail(SAMPLE_TEXTURE2D(_WoodMap,sampler_PlasterMap,(surface==3?uv:projected)/2).rgb,_MapMeansA.z,detailFade);
                else if(surface==7 || surface==12 || surface==15)
                    base*=Detail(SAMPLE_TEXTURE2D(_PavingMap,sampler_PlasterMap,(facade?uv:projected)/2).rgb,_MapMeansB.x,detailFade*.85);
                else if(surface==8)
                {
                    float2 slope=normal.xz; slope=dot(slope,slope)>.01?normalize(slope):float2(0,1);
                    float seam=frac(dot(i.positionOS.xz,float2(slope.y,-slope.x))/.55);
                    base*=1-.24*Band(seam,.0,.04,max(fwidth(seam),.005))*detailFade;
                    base*=Detail(SAMPLE_TEXTURE2D(_PlasterMap,sampler_PlasterMap,projected/2).rgb,_MapMeansA.x,detailFade*.28);
                    specularStrength=.16;
                }
                else if(surface==9)
                    base*=Detail(SAMPLE_TEXTURE2D(_RoofMap,sampler_PlasterMap,projected/2).rgb,_MapMeansB.z,detailFade);
                else if(surface==10 || surface==11 || surface==13)
                    base*=Detail(SAMPLE_TEXTURE2D(_AsphaltMap,sampler_PlasterMap,projected/2).rgb,_MapMeansA.w,detailFade*(surface==13?.85:.7));
                else if(surface==14)
                    base*=Detail(SAMPLE_TEXTURE2D(_GrassMap,sampler_PlasterMap,projected/2).rgb,_MapMeansB.y,detailFade);
                else if(surface==17)
                    base*=Detail(SAMPLE_TEXTURE2D(_BarkMap,sampler_PlasterMap,uv/1.2).rgb,_MapMeansB.w,detailFade);
                else if(surface==18)
                {
                    base*=Detail(SAMPLE_TEXTURE2D(_GrassMap,sampler_PlasterMap,projected/.85).rgb,_MapMeansB.y,detailFade*.65);
                    // A subtle deterministic tree tint; no extra material or draw call.
                    float3 treeOrigin=TransformObjectToWorld(float3(0,0,0));
                    float variation=frac(sin(dot(treeOrigin.xz,float2(12.9898,78.233)))*43758.5453);
                    base*=lerp(half3(.89,1.02,.83),half3(1.10,.98,.90),variation);
                }
                else if(surface==16)
                {
                    float ripples=sin(i.positionWS.x*3.3+i.positionWS.z*.8+_Time.y*.65)*sin(i.positionWS.z*2.1-_Time.y*.45);
                    base*=1+ripples*.065*detailFade; specularStrength=.32;
                }
                else if(surface==19) specularStrength=.15;
                // Windows are placed meshes. Wall texture no longer invents a repeating grid.
                if(surface==21)
                {
                    base=lerp(base,half3(.14,.23,.29),smoothstep(.1,.95,uv.y)*.45);
                    specularStrength=.28;
                }
                else if(surface==24)
                {
                    float2 q=(uv-.5)*2;
                    float radius=length(q);
                    float angle=atan2(q.x,q.y);
                    float tick=1-smoothstep(.055,.085,abs(sin(angle*6)));
                    float marks=tick*Band(radius,.76,.93,.015);
                    float hands=Band(q.x,-.027,.027,.008)*Band(q.y,0,.67,.008)+Band(q.y,-.027,.027,.008)*Band(q.x,0,.52,.008);
                    base=lerp(base,half3(.60,.45,.18),saturate(marks+hands));
                }
                else if(surface==25 || surface==26)
                {
                    float2 aa=max(fwidth(uv),float2(.001,.001));
                    float panel=Band(uv.x,.06,.94,aa.x)*Band(uv.y,.045,.955,aa.y);
                    if(surface==25)
                    {
                        float bars=Band(uv.x,.48,.52,aa.x)+Band(uv.y,.65,.674,aa.y);
                        float glass=panel*(1-saturate(bars));
                        half3 pane=lerp(half3(.045,.074,.09),half3(.09,.145,.18),uv.y);
                        base=lerp(base,pane,glass);specularStrength=.24*glass;
                    }
                    else
                    {
                        base=lerp(half3(.45,.43,.37),base,panel);
                        float handle=Band(uv.x,.74,.79,aa.x)*Band(uv.y,.40,.49,aa.y);
                        base=lerp(base,half3(.45,.48,.48),handle);
                    }
                }
                else if(surface==22) specularStrength=.07;
                else if(surface==23)
                    base*=Detail(SAMPLE_TEXTURE2D(_WoodMap,sampler_PlasterMap,uv).rgb,_MapMeansA.z,detailFade*.35);
                else if(surface==6) specularStrength=.2;
                // Metre-scaled surface relief reconstructed from the existing CC0
                // colour samples. No extra textures, transparency or per-object materials.
                if(surface>=1 && surface<=18 && surface!=6 && surface!=16 && surface!=18)
                {
                    float depth=surface==14?.026:(surface==11?.006:.012);
                    float relief=log(max(dot(base,half3(.2126,.7152,.0722)),.008)/initialLuminance)*depth;
                    float3 dx=ddx(i.positionWS), dy=ddy(i.positionWS);
                    float3 rx=cross(dy,normal), ry=cross(normal,dx);
                    float det=dot(dx,rx);
                    float3 gradient=(ddx(relief)*rx+ddy(relief)*ry)*(det>=0?1:-1)/max(abs(det),.00001);
                    gradient*=min(1,.35/max(length(gradient),.0001));
                    normal=normalize(normal-gradient*detailFade);
                }
                if(surface==14 || surface==11 || surface==13)
                {
                    // Broad variation stays visible beyond the microtexture range.
                    float patch=sin(dot(i.positionWS.xz,float2(.073,.041)))*sin(dot(i.positionWS.xz,float2(-.039,.089)));
                    base*=1+patch*(surface==14?.09:.035);
                }
                Light light=GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half diffuse=saturate(dot(normal,light.direction));
                if(surface==18) diffuse=saturate((dot(normal,light.direction)+.35)/1.35);
                half3 ambient=max(_TurkuAmbient.rgb,half3(.015,.02,.03));
                half3 lit=base*(ambient+light.color*diffuse*lerp(.3,1,light.shadowAttenuation));
                half3 halfway=SafeNormalize(light.direction+GetWorldSpaceNormalizeViewDir(i.positionWS));
                lit+=light.color*pow(saturate(dot(normal,halfway)),surface==16?64:32)*specularStrength*light.shadowAttenuation;
                #if defined(_ADDITIONAL_LIGHTS)
                    uint lightCount=GetAdditionalLightsCount();
                    for (uint lightIndex=0;lightIndex<lightCount;lightIndex++)
                    {
                        Light extra=GetAdditionalLight(lightIndex,i.positionWS);
                        half ndl=saturate(dot(normal,extra.direction));
                        lit+=base*extra.color*ndl*extra.distanceAttenuation*extra.shadowAttenuation;
                    }
                #endif
                if(surface==27) lit+=half3(1,.64,.24)*_TurkuNight*2.8;
                if(surface==28) lit+=base*(.65+_TurkuNight*1.2);
                if(surface==30) lit += base * _TurkuClubNight * 3.5;
                return half4(unity_OrthoParams.w>.5 ? lit : MixFog(lit,i.fog),1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0 Cull Back
            HLSLPROGRAM
            #pragma vertex ShadowVert
            #pragma fragment ShadowFrag
            #pragma target 3.5
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            #include "TurkuSurfaceProperties.hlsl"
            float3 _LightDirection;
            float3 _LightPosition;
            struct A { float4 vertex:POSITION; float3 normal:NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
            float4 ShadowVert(A v):SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(v);
                float3 p=TransformObjectToWorld(v.vertex.xyz);
                float3 n=TransformObjectToWorldNormal(v.normal);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                    float3 direction=normalize(_LightPosition-p);
                #else
                    float3 direction=_LightDirection;
                #endif
                float4 clip=TransformWorldToHClip(ApplyShadowBias(p,n,direction));
                #if UNITY_REVERSED_Z
                    clip.z=min(clip.z,UNITY_NEAR_CLIP_VALUE*clip.w);
                #else
                    clip.z=max(clip.z,UNITY_NEAR_CLIP_VALUE*clip.w);
                #endif
                return clip;
            }
            half4 ShadowFrag():SV_Target { return 0; }
            ENDHLSL
        }
    }
}

Shader "ClassroomEnding/Surface"
{
    Properties
    {
        _BaseColor("Tint",Color)=(1,1,1,1)
        _MainTex("Image",2D)="white" {}
        _Atlas("Material atlas",2D)="white" {}
        _Tile("Atlas quadrant",Vector)=(0,.5,0,0)
        _TileWorld("Texture width in metres",Float)=.5
        _TextureMode("0 solid, 1 atlas, 2 image",Float)=0
        _Roughness("Roughness",Range(0,1))=.85
        _Emission("Emission",Range(0,1))=0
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
            struct A { float4 positionOS:POSITION; float3 normalOS:NORMAL; float2 uv:TEXCOORD0; };
            struct V { float4 positionCS:SV_POSITION; float3 positionWS:TEXCOORD0; float3 normalWS:TEXCOORD1; float2 uv:TEXCOORD2; };
            TEXTURE2D(_Atlas); SAMPLER(sampler_Atlas);
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor; float4 _Tile; float _TileWorld,_TextureMode,_Roughness,_Emission;
            CBUFFER_END
            V vert(A v)
            {
                V o; o.positionWS=TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS=TransformWorldToHClip(o.positionWS); o.normalWS=TransformObjectToWorldNormal(v.normalOS);
                o.uv=v.uv; return o;
            }
            half3 tile(float2 uv)
            {
                return SAMPLE_TEXTURE2D(_Atlas,sampler_Atlas,_Tile.xy+.005+frac(uv)*.49).rgb;
            }
            half4 frag(V i):SV_Target
            {
                float3 n=normalize(i.normalWS);
                half3 base=_BaseColor.rgb;
                if(_TextureMode>.5 && _TextureMode<1.5)
                {
                    float3 w=pow(abs(n),4); w/=max(dot(w,float3(1,1,1)),.001);
                    float3 p=i.positionWS/max(_TileWorld,.02);
                    base*=tile(p.zy)*w.x+tile(p.xz)*w.y+tile(p.xy)*w.z;
                }
                if(_TextureMode>1.5) base*=SAMPLE_TEXTURE2D(_MainTex,sampler_MainTex,i.uv).rgb;
                float diffuse=.44+.36*saturate(dot(n,normalize(float3(-.25,.85,.25))))+.14*saturate(dot(n,normalize(float3(.6,.3,-.5))));
                float3 v=normalize(_WorldSpaceCameraPos-i.positionWS);
                float spec=pow(saturate(dot(n,normalize(v+normalize(float3(-.3,.9,.4))))),32)*(.16*(1-_Roughness));
                return half4(lerp(base*diffuse+spec,base,_Emission),1);
            }
            ENDHLSL
        }
    }
}


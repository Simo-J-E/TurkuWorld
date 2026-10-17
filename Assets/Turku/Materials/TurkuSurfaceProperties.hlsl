#ifndef TURKU_SURFACE_PROPERTIES
#define TURKU_SURFACE_PROPERTIES
CBUFFER_START(UnityPerMaterial)
    half4 _BaseColor;
    half4 _WindowColor;
    float _WindowDistance;
    float _DetailStrength;
    float4 _MapMeansA;
    float4 _MapMeansB;
CBUFFER_END
float _TurkuNight;
float _TurkuClubNight;
float4 _TurkuAmbient;
#endif

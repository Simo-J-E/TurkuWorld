using UnityEngine;

namespace Appro.Nightlife
{
    // World labels obey walls and have a front face; the font atlas can rebuild at runtime.
    [ExecuteAlways, RequireComponent(typeof(TextMesh))]
    public sealed class ClubSign : MonoBehaviour
    {
        MaterialPropertyBlock properties;
        void OnEnable(){Font.textureRebuilt+=Refresh;Refresh(null);}
        void OnDisable(){Font.textureRebuilt-=Refresh;}
        void Refresh(Font changed)
        {
            var text=GetComponent<TextMesh>();if(!text || !text.font || changed && changed!=text.font)return;
            var renderer=GetComponent<Renderer>();if(!renderer)return;
            if(properties==null)properties=new MaterialPropertyBlock();
            renderer.GetPropertyBlock(properties);properties.SetTexture("_MainTex",text.font.material.mainTexture);
            renderer.SetPropertyBlock(properties);
        }
    }
}

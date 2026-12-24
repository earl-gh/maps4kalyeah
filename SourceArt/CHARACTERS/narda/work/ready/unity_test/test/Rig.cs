using System;using System.IO;using System.Linq;using System.Reflection;using UnityEngine;using Kalyeah.Characters.Narda;
// The whole component on a rig with odd bone axes, a scaled armature and a turned, moved hero, against the video code
static class Rig{
 static Vector3 U(float x,float y,float z)=>new Vector3(-x,z,-y);
 static Quaternion UR(NardaMotion.Q4 q)=>new Quaternion(q.x,-q.z,q.y,q.w);
 static object Call(object o,string m)=>o.GetType().GetMethod(m,BindingFlags.NonPublic|BindingFlags.Instance).Invoke(o,null);
 public static void Run(float[][] F,Func<float[],int,NardaMotion.Q4> rot,int[] pa){
  var N=NardaRigData.Names;var H=NardaRigData.Rest;int n=N.Length;const float K=130/149.68168f/100;var rnd=new Random(5);
  Transform root=null;Transform[] b=null;NardaLiveParts c=null;SkinnedMeshRenderer sm=null;Quaternion[] ax=Enumerable.Range(0,n).Select(_=>new Quaternion((float)rnd.NextDouble()-.5f,(float)rnd.NextDouble()-.5f,(float)rnd.NextDouble()-.5f,(float)rnd.NextDouble()).N).ToArray();
  float cloth=0,hand=0,vol=0,still=0;int k=0,at=0;Vector3 shift=new Vector3(40,2,-25);
  foreach(var a in F){
   if(a[0]==1){k=0;root=new Transform("Narda",null);root.localPosition=new Vector3(1,1,1);var arm=new Transform("Armature",root);arm.ls=.01f;arm.localRotation=new Quaternion(-.7071068f,0,0,.7071068f);b=new Transform[n];
    var order=Enumerable.Range(0,n).OrderBy(i=>{int d=0,p=i;while(pa[p]>=0){p=pa[p];d++;}return d;}).ToArray();foreach(int i in order){b[i]=new Transform(N[i],pa[i]<0?arm:b[pa[i]]);b[i].rotation=ax[i];b[i].position=U(H[i*3],H[i*3+1],H[i*3+2])*K+root.position;}
    var mt=new Transform("C01_Narda_LOD0",root){ls=100};sm=new SkinnedMeshRenderer{name="C01_Narda_LOD0",transform=mt,bones=b};sm.sharedMesh=new Mesh{shapes=new[]{"a","b","Fix_Knee_L","Fix_Knee_R","Fix_Elbow_L","Fix_Elbow_R"},bindposes=b.Select(t=>t.worldToLocalMatrix*mt.localToWorldMatrix).ToArray()};
    foreach(var t in b)t.localRotation=(t.localRotation*new Quaternion(.1f,.2f,0,1)).N; // the prefab stands in another pose
    c=new NardaLiveParts{transform=root,meshes=new[]{sm}};Call(c,"Awake");if(!c.enabled)return;var m=(NardaMotion)c.GetType().GetField("motion",BindingFlags.NonPublic|BindingFlags.Instance).GetValue(c);m.ArmBase=18;
    root.localPosition=shift;root.localRotation=new Quaternion(0,.5735764f,0,.8191520f);}
   // parents first
   var par=Enumerable.Range(0,NardaRigData.SkirtStart).OrderBy(i=>{int d=0,p=i;while(pa[p]>=0){p=pa[p];d++;}return d;});foreach(int i in par){int o=1+i*12;b[i].rotation=UR(rot(a,o+3))*ax[i];b[i].position=U(a[o],a[o+1],a[o+2])*K+shift;}
   Time.deltaTime=1/60f;Call(c,"LateUpdate");k++;at++;
   if(k>10)for(int i=NardaRigData.SkirtStart;i<n;i++){var q=UR(rot(a,1+i*12+3))*ax[i];var r=b[i].rotation;float d=MathF.Abs(q.x*r.x+q.y*r.y+q.z*r.z+q.w*r.w);cloth=MathF.Max(cloth,2*MathF.Acos(MathF.Min(d,1))*57.3f);}
   int e=1+59*12;for(int s=0;s<2;s++){var h=U(a[e+s*5],a[e+s*5+1],a[e+s*5+2])*K+shift;hand=MathF.Max(hand,(b[Array.IndexOf(N,"hand_"+"lr"[s])].position-h).magnitude/K);}
   for(int j=0;j<4;j++)vol=MathF.Max(vol,MathF.Abs(sm.w[2+j]/100-MathF.Min(a[e+10+j],1)));}
  // Animator off: the arms must not creep
  for(int i=0;i<900;i++)Call(c,"LateUpdate");var h0=b[Array.IndexOf(N,"hand_l")].position;for(int i=0;i<240;i++)Call(c,"LateUpdate");still=(b[Array.IndexOf(N,"hand_l")].position-h0).magnitude/K;
  Console.WriteLine($"component on a turned and moved hero, {F.Length} pictures: cloth, pouch and hair turn differs {cloth:F3} deg | hand {hand:F3} cm | shapes {vol:F4} | arm creep with the Animator off {still:F2} cm");}
}

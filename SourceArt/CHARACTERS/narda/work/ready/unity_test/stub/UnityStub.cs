// Just enough of the engine to run the component outside Unity. Same signatures and same math rules as the real one.
using System;using System.Collections.Generic;
namespace UnityEngine{
 public class DefaultExecutionOrder:Attribute{public DefaultExecutionOrder(int o){}} public class DisallowMultipleComponent:Attribute{} public class TooltipAttribute:Attribute{public TooltipAttribute(string s){}} public class SerializeField:Attribute{}
 public static class Time{public static float deltaTime;}
 public static class Debug{public static void LogError(object m,Object o){Console.WriteLine("ERROR "+m);}}
 public struct LayerMask{public int value;public static implicit operator int(LayerMask m)=>m.value;}
 public enum QueryTriggerInteraction{Ignore}
 public struct RaycastHit{public Vector3 point,normal;}
 public static class Physics{public static bool Raycast(Vector3 o,Vector3 d,out RaycastHit h,float m,int l,QueryTriggerInteraction q){h=default;h.point=new Vector3(o.x,0,o.z);h.normal=Vector3.up;return true;}}
 public static class Mathf{public static float Max(float a,float b)=>MathF.Max(a,b);public static float Min(float a,float b)=>MathF.Min(a,b);public static float Clamp01(float a)=>a<0?0:a>1?1:a;}
 public struct Vector3{public float x,y,z;public Vector3(float a,float b,float c){x=a;y=b;z=c;}public static Vector3 up=>new Vector3(0,1,0);public static Vector3 down=>new Vector3(0,-1,0);public static Vector3 operator+(Vector3 a,Vector3 b)=>new Vector3(a.x+b.x,a.y+b.y,a.z+b.z);public static Vector3 operator-(Vector3 a,Vector3 b)=>new Vector3(a.x-b.x,a.y-b.y,a.z-b.z);public static Vector3 operator*(Vector3 a,float k)=>new Vector3(a.x*k,a.y*k,a.z*k);public float sqrMagnitude=>x*x+y*y+z*z;public float magnitude=>MathF.Sqrt(sqrMagnitude);}
 public struct Quaternion{public float x,y,z,w;public Quaternion(float a,float b,float c,float d){x=a;y=b;z=c;w=d;}public static Quaternion identity=>new Quaternion(0,0,0,1);public static Quaternion Inverse(Quaternion q)=>new Quaternion(-q.x,-q.y,-q.z,q.w);
  public static Quaternion operator*(Quaternion a,Quaternion b)=>new Quaternion(a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z);
  public static Vector3 operator*(Quaternion q,Vector3 v){var p=q*new Quaternion(v.x,v.y,v.z,0)*Inverse(q);return new Vector3(p.x,p.y,p.z);}
  public static Quaternion Slerp(Quaternion a,Quaternion b,float t){float s=a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w<0?-1:1;return new Quaternion(a.x+(b.x*s-a.x)*t,a.y+(b.y*s-a.y)*t,a.z+(b.z*s-a.z)*t,a.w+(b.w*s-a.w)*t).N;}public Quaternion N{get{float l=MathF.Sqrt(x*x+y*y+z*z+w*w);return new Quaternion(x/l,y/l,z/l,w/l);}}}
 // place, turn and one scale are enough here
 public struct Matrix4x4{public Vector3 t;public Quaternion r;public float s;public float m03=>t.x;public float m13=>t.y;public float m23=>t.z;public Quaternion rotation=>r;public Matrix4x4 inverse{get{var q=Quaternion.Inverse(r);return new Matrix4x4{r=q,s=1/s,t=q*(t*-1)*(1/s)};}}public static Matrix4x4 operator*(Matrix4x4 a,Matrix4x4 b)=>new Matrix4x4{t=a.t+a.r*(b.t*a.s),r=a.r*b.r,s=a.s*b.s};}
 public class Object{public string name="";public static implicit operator bool(Object o)=>o!=null;}
 public class Component:Object{public Transform transform;}
 public class Transform:Component{public Transform parent;public Vector3 localPosition;public Quaternion localRotation=Quaternion.identity;public float ls=1;public List<Transform> kids=new List<Transform>();public Transform(string n,Transform p){name=n;parent=p;transform=this;if(p!=null)p.kids.Add(this);}
  public Matrix4x4 localToWorldMatrix{get{var m=new Matrix4x4{t=localPosition,r=localRotation,s=ls};return parent==null?m:parent.localToWorldMatrix*m;}}public Matrix4x4 worldToLocalMatrix=>localToWorldMatrix.inverse;
  public Vector3 lossyScale{get{float s=localToWorldMatrix.s;return new Vector3(s,s,s);}}
  public Vector3 position{get=>localToWorldMatrix.t;set{localPosition=parent==null?value:(parent.worldToLocalMatrix*new Matrix4x4{t=value,r=Quaternion.identity,s=1}).t;}}
  public Quaternion rotation{get=>localToWorldMatrix.r;set{localRotation=(parent==null?value:Quaternion.Inverse(parent.rotation)*value).N;}}}
 public class Mesh:Object{public Matrix4x4[] bindposes;public string[] shapes;public int GetBlendShapeIndex(string n)=>Array.IndexOf(shapes,n);}
 public class Renderer:Component{public bool isVisible=true;}
 public class SkinnedMeshRenderer:Renderer{public Mesh sharedMesh;public Transform[] bones;public float[] w=new float[8];public void SetBlendShapeWeight(int i,float v){w[i]=v;}}
 public class MonoBehaviour:Component{public bool enabled=true;public SkinnedMeshRenderer[] meshes;public T[] GetComponentsInChildren<T>(bool b){if(typeof(T)==typeof(SkinnedMeshRenderer))return(T[])(object)meshes;var l=new List<T>();void A(Transform t){l.Add((T)(object)t);foreach(var k in t.kids)A(k);}A(transform);return l.ToArray();}}
}
